import json
import mimetypes
import random
import re
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import bridge, config, covers, kernel, keys, lua, manifest, steam, steamcmd, trainers

UI_DIR = config.RESOURCE_DIR / "ui"
DEFAULT_PORT = 27360
_BLANK_PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000000020001e221bc330000000049454e44ae426082")


def public_settings(s: dict) -> dict:
    out = {k: v for k, v in s.items() if k != "manifestHubKeyEnc"}
    out["hubSaved"] = bool(manifest.hub_key())
    return out


def build_state() -> dict:
    s = config.load_settings()
    kst = keys.stats()
    k = kernel.status()
    try:
        remote = kernel.remote_info()
        k["latest"] = remote.get("version") or ""
        k["downloadUrl"] = remote.get("downloadUrl") or ""
        k["releaseUrl"] = remote.get("releaseUrl") or ""
        k["notes"] = remote.get("notes") or ""
    except Exception:
        pass
    installed = lua.scan_installed()
    return {
        "settings": public_settings(s),
        "steam": steam.info(),
        "kernel": k,
        "keys": kst,
        "manifest": {"hubSaved": bool(manifest.hub_key()), "monitor": manifest.monitor_state()},
        "bridge": bridge.state(),
        "counts": {
            "imported": len(installed),
            "enabled": sum(1 for g in installed if g["enabled"]),
            "disabled": sum(1 for g in installed if not g["enabled"]),
        },
        "activity": config.load_activity()[:20],
    }


def build_library() -> dict:
    from concurrent.futures import ThreadPoolExecutor

    installed = lua.scan_installed()
    missing = [g["appid"] for g in installed if not steamcmd.peek_cache(g["appid"])["name"]]
    if missing:
        def _warm(aid):
            try:
                steamcmd.get_app_info(aid)
            except Exception:
                pass
            try:
                steamcmd.store_details(aid)
            except Exception:
                pass
        with ThreadPoolExecutor(max_workers=min(6, len(missing))) as pool:
            list(pool.map(_warm, missing))
    seen = set()
    items = []
    for g in installed:
        seen.add(g["appid"])
        meta = steamcmd.peek_cache(g["appid"])
        items.append({
            "appid": g["appid"],
            "name": meta["name"] or g["name"] or f"App {g['appid']}",
            "en": meta["en"] or "",
            "depots": meta["depots"] if meta["depots"] is not None else max(0, g["addappid"] - 1),
            "dlc": meta["dlc"] if meta["dlc"] is not None else 0,
            "short": meta["short"],
            "genres": meta["genres"],
            "release": meta["release"],
            "installed": {
                "enabled": g["enabled"],
                "pinned": g["pinned"],
                "updated": g["updated"],
                "addappid": g["addappid"],
                "addtoken": g["addtoken"],
            },
        })
    recent = []
    for aid in config.load_library():
        try:
            aid = int(aid)
        except Exception:
            continue
        if aid in seen:
            continue
        meta = steamcmd.peek_cache(aid)
        if not meta["name"]:
            continue
        seen.add(aid)
        recent.append({
            "appid": aid,
            "name": meta["name"],
            "en": meta["en"],
            "depots": meta["depots"] or 0,
            "dlc": meta["dlc"] or 0,
            "short": meta["short"],
            "genres": meta["genres"],
            "release": meta["release"],
            "installed": None,
        })
    return {"installed": items, "recent": recent}


def build_game(appid: int) -> dict:
    from concurrent.futures import ThreadPoolExecutor, wait as cf_wait

    appid = int(appid)
    peek = steamcmd.peek_cache(appid)
    info = None
    info_err = ""
    details = {}
    pool = ThreadPoolExecutor(max_workers=2)
    try:
        f_info = pool.submit(steamcmd.get_app_info, appid)
        f_store = pool.submit(steamcmd.store_details, appid)
        try:
            info = f_info.result(timeout=10)
        except Exception as e:  # noqa: BLE001
            info_err = str(e)
        try:
            details = f_store.result(timeout=6) or {}
        except Exception:
            details = {}
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if not details:
        details = {"name": peek.get("name") or "", "short": peek.get("short") or "", "genres": peek.get("genres") or [], "release": peek.get("release") or ""}
    installed = next((g for g in lua.scan_installed() if g["appid"] == appid), None)
    name = details.get("name") or (info or {}).get("name") or (installed or {}).get("name") or f"App {appid}"
    en = (info or {}).get("name") or ""
    if en == name:
        en = ""
    depots = []
    if info:
        for d, gid in sorted((info.get("depots") or {}).items(), key=lambda kv: int(kv[0])):
            depots.append({"id": int(d), "gid": gid, "dlc": (info.get("depot_dlc") or {}).get(d)})
    dlc_ids = (info or {}).get("dlc") or []
    dlc_names = []
    if dlc_ids:
        pool = ThreadPoolExecutor(max_workers=min(8, len(dlc_ids)))
        try:
            futs = {d: pool.submit(steamcmd.store_details, int(d)) for d in dlc_ids[:8]}
            done, _ = cf_wait(futs.values(), timeout=5)
            for d in dlc_ids[:8]:
                fut = futs[d]
                if fut in done:
                    try:
                        dd = fut.result()
                        dlc_names.append(dd.get("name") or f"DLC {d}")
                    except Exception:
                        dlc_names.append(f"DLC {d}")
                else:
                    dlc_names.append(f"DLC {d}")
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
    return {
        "appid": appid,
        "name": name,
        "en": en,
        "short": details.get("short") or "",
        "genres": details.get("genres") or [],
        "release": details.get("release") or "",
        "developers": details.get("developers") or [],
        "publishers": details.get("publishers") or [],
        "depots": depots,
        "dlc": dlc_ids,
        "dlcNames": dlc_names,
        "installed": installed,
        "lua": lua.read_lua(appid),
        "infoError": info_err,
        "art": {
            "hero": f"/api/art/{appid}/hero",
            "poster": f"/api/art/{appid}/poster",
            "logo": f"/api/art/{appid}/logo",
            "header": f"/api/art/{appid}/header",
        },
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "SteamLuaManager/1.0"

    def log_message(self, fmt, *args):
        pass

    def _json(self, code: int, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def _bytes(self, code: int, data: bytes, mime: str, cache: str = "no-store"):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(min(length, 2 * 1024 * 1024))
        try:
            return json.loads(raw.decode("utf-8", "replace") or "{}")
        except Exception:
            return {}

    def do_GET(self):
        try:
            self._route_get()
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._json(500, {"error": str(e)})

    def do_POST(self):
        try:
            self._route_post()
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._json(500, {"error": str(e)})

    def _route_get(self):
        u = urlparse(self.path)
        path = u.path
        qs = parse_qs(u.query)
        if path == "/" or path == "/index.html":
            return self._serve_file(UI_DIR / "index.html")
        if path == "/app.js":
            return self._serve_file(UI_DIR / "dist" / "app.js")
        if path.startswith("/api/art/"):
            parts = path.strip("/").split("/")
            if len(parts) == 4 and parts[2].isdigit():
                data, mime = covers.get_art(int(parts[2]), parts[3])
                if data:
                    return self._bytes(200, data, mime or "image/jpeg", "public, max-age=86400")
                return self._bytes(200, _BLANK_PNG, "image/png", "no-store")
            return self._bytes(404, b"", "text/plain")
        if path == "/api/state":
            return self._json(200, build_state())
        if path == "/api/library":
            return self._json(200, build_library())
        if path == "/api/steam/import/status":
            job_id = (qs.get("id") or [""])[0]
            job = _import_jobs.get(job_id)
            if not job:
                return self._json(404, {"error": "任务不存在或已过期"})
            return self._json(200, _job_public(job))
        if path == "/api/recommend":
            count = int((qs.get("count") or ["10"])[0] or 10)
            pool = list(steamcmd.featured_pool())
            random.shuffle(pool)
            installed_ids = {g["appid"] for g in lua.scan_installed()}
            picks = [dict(it, installed=False) for it in pool if it["appid"] not in installed_ids][:count]
            if len(picks) < count:
                picks += [dict(it, installed=True) for it in pool if it["appid"] in installed_ids][: count - len(picks)]
            for it in picks:
                if it.get("image"):
                    covers.register_url(it["appid"], "poster", it["image"])
                    covers.register_url(it["appid"], "hero", it["image"])
            return self._json(200, {"results": picks})
        if path == "/api/activity":
            return self._json(200, {"activity": config.load_activity()[:40]})
        if path == "/api/trainers/search":
            q = (qs.get("q") or [""])[0]
            return self._json(200, trainers.search(q))
        if path == "/api/trainers/downloaded":
            return self._json(200, {"results": trainers.downloaded()})
        if path == "/api/trainers/featured":
            count = int((qs.get("count") or ["24"])[0] or 24)
            return self._json(200, {"results": trainers.featured(count), "total": len(trainers.db_items())})
        if path == "/api/search":
            q = (qs.get("q") or [""])[0]
            results = steamcmd.store_search(q)
            installed = {g["appid"] for g in lua.scan_installed()}
            for r in results:
                r["installed"] = r["appid"] in installed
            return self._json(200, {"query": q, "results": results})
        m = re.match(r"^/api/game/(\d+)$", path)
        if m:
            return self._json(200, build_game(int(m.group(1))))
        if path == "/api/kernel/status":
            return self._json(200, build_state()["kernel"])
        return self._json(404, {"error": "not found"})

    def _route_post(self):
        u = urlparse(self.path)
        path = u.path
        body = self._body()
        if path == "/api/settings":
            patch = body.get("patch") or body
            allowed = {"steamPath", "mirror", "autoRefreshKeys", "theme", "language", "disableSteamUpdate", "runInBackground"}
            clean = {k: v for k, v in patch.items() if k in allowed}
            config.save_settings(clean)
            return self._json(200, build_state())
        if path == "/api/steam/detect":
            p = steam.detect_steam_path()
            if p:
                config.save_settings({"steamPath": p})
                config.add_activity(f"检测到 Steam 目录 {p}", "ok")
            return self._json(200, {"path": p, "state": build_state()})
        if path == "/api/lua/preview":
            appid = int(body.get("appid") or 0)
            if not appid:
                return self._json(400, {"error": "缺少 appid"})
            if not keys.stats()["keysCount"]:
                try:
                    keys.refresh(force=False)
                except Exception:
                    pass
            built = lua.build_lua(appid, include_dlc=bool(body.get("includeDlc", True)), pin=bool(body.get("pin", False)), name_comment=bool(body.get("nameComment", True)))
            return self._json(200, {"appid": appid, "lua": built["lua"], "stats": built["stats"]})
        if path == "/api/lua/generate":
            appid = int(body.get("appid") or 0)
            if not appid:
                return self._json(400, {"error": "缺少 appid"})
            if not keys.stats()["keysCount"]:
                try:
                    keys.refresh(force=False)
                except Exception:
                    pass
            result = lua.generate(appid, include_dlc=bool(body.get("includeDlc", True)), pin=bool(body.get("pin", False)), name_comment=bool(body.get("nameComment", True)))
            return self._json(200, {"result": result, "state": build_state(), "library": build_library()})
        if path == "/api/lua/toggle":
            appid = int(body.get("appid") or 0)
            enabled = bool(body.get("enabled"))
            r = lua.set_enabled(appid, enabled)
            config.add_activity(("启用 " if enabled else "禁用 ") + str(appid), "ok" if enabled else "warn")
            return self._json(200, {"result": r, "state": build_state(), "library": build_library()})
        if path == "/api/lua/pin":
            appid = int(body.get("appid") or 0)
            pinned = bool(body.get("pinned"))
            result = lua.generate(appid, include_dlc=True, pin=pinned, name_comment=True)
            config.add_activity(("固定 " if pinned else "取消固定 ") + result["name"] + " 的 manifest 版本", "info")
            return self._json(200, {"result": result, "state": build_state(), "library": build_library()})
        if path == "/api/lua/delete":
            appid = int(body.get("appid") or 0)
            r = lua.delete(appid)
            config.add_activity(f"删除 {appid} 的 Lua 清单", "warn")
            return self._json(200, {"result": r, "state": build_state(), "library": build_library()})
        if path == "/api/keys/refresh":
            st = keys.refresh(force=True)
            config.add_activity(f"刷新密钥库 · {st['keysCount']:,} 条密钥", "ok")
            return self._json(200, {"keys": st, "state": build_state()})
        if path == "/api/manifest/test":
            ups = manifest.test_upstreams()
            return self._json(200, {"upstreams": ups})
        if path == "/api/manifest/download":
            appid = int(body.get("appid") or 0)
            r = manifest.download_for_app(appid)
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/manifest/hubkey":
            r = manifest.save_hub_key(str(body.get("key") or ""))
            config.add_activity("保存 ManifestHub API Key" if r["saved"] else "清除 ManifestHub API Key", "info")
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/manifest/monitor":
            r = manifest.set_monitor(bool(body.get("enabled")))
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/kernel/check":
            remote = kernel.remote_info(force=True)
            return self._json(200, {"remote": remote, "state": build_state()})
        if path == "/api/kernel/install":
            r = kernel.install(str(body.get("downloadUrl") or ""))
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/kernel/toggle":
            enabled = bool(body.get("enabled"))
            if enabled:
                st = kernel.status()
                if st["installed"] and not st["hasEntry"]:
                    remote = kernel.remote_info(force=True)
                    kernel.install(remote.get("downloadUrl") or "")
                    r = {"updated": True, "version": kernel.local_version()}
                else:
                    r = kernel.enable()
            else:
                r = kernel.disable()
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/kernel/uninstall":
            r = kernel.uninstall()
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/kernel/toml":
            r = kernel.fetch_toml()
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/kernel/steamcfg":
            r = kernel.set_steam_cfg(bool(body.get("enabled")))
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/trainers/detail":
            try:
                r = trainers.detail(str(body.get("url") or ""))
            except Exception as e:  # noqa: BLE001
                return self._json(400, {"error": str(e)})
            return self._json(200, {"result": r})
        if path == "/api/trainers/download":
            try:
                r = trainers.download(str(body.get("url") or ""), str(body.get("name") or ""), str(body.get("referer") or ""))
            except Exception as e:  # noqa: BLE001
                return self._json(400, {"error": str(e)})
            return self._json(200, {"result": r})
        if path == "/api/trainers/open":
            try:
                r = trainers.open_url(str(body.get("url") or ""))
            except Exception as e:  # noqa: BLE001
                return self._json(400, {"error": str(e)})
            return self._json(200, {"result": r})
        if path == "/api/trainers/folder":
            return self._json(200, {"result": trainers.open_folder()})
        if path == "/api/trainers/run":
            try:
                r = trainers.run_file(str(body.get("path") or ""))
            except Exception as e:  # noqa: BLE001
                return self._json(400, {"error": str(e)})
            return self._json(200, {"result": r})
        if path == "/api/trainers/delete":
            try:
                r = trainers.delete_file(str(body.get("path") or ""))
            except Exception as e:  # noqa: BLE001
                return self._json(400, {"error": str(e)})
            return self._json(200, {"result": r})
        if path == "/api/bridge/toggle":
            r = bridge.start() if body.get("enabled") else bridge.stop()
            return self._json(200, {"result": r, "state": build_state()})
        if path == "/api/window/show":
            cb = _show_callback
            if cb:
                threading.Thread(target=cb, daemon=True).start()
            return self._json(200, {"ok": bool(cb)})
        if path == "/api/steam/import":
            appid = int(body.get("appid") or 0)
            if not appid:
                return self._json(400, {"error": "缺少 appid"})
            job = start_import(appid, include_dlc=bool(body.get("includeDlc", True)), pin=bool(body.get("pin", False)), name_comment=bool(body.get("nameComment", True)))
            return self._json(200, {"job": job})
        return self._json(404, {"error": "not found"})

    def _serve_file(self, path: Path):
        if not path.exists():
            return self._bytes(404, b"not found", "text/plain")
        mime = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix == ".js":
            mime = "application/javascript; charset=utf-8"
        data = path.read_bytes()
        self._bytes(200, data, mime, "no-store")


_import_jobs = {}
_import_lock = threading.Lock()


def _job_public(job: dict) -> dict:
    return {k: v for k, v in job.items() if k != "state" and k != "library"}


def _run_import(job_id: str, appid: int, include_dlc: bool, pin: bool, name_comment: bool):
    job = _import_jobs[job_id]

    def set_step(key: str, label: str, status: str, detail: str = ""):
        for st in job["steps"]:
            if st["key"] == key:
                st["status"] = status
                st["detail"] = detail
                return
        job["steps"].append({"key": key, "label": label, "status": status, "detail": detail})

    try:
        if not keys.stats()["keysCount"]:
            try:
                keys.refresh(force=False)
            except Exception:
                pass
        set_step("lua", "写入 Lua 清单", "running", "正在生成…")
        try:
            res = lua.generate(appid, include_dlc=include_dlc, pin=pin, name_comment=name_comment)
            job["name"] = res["name"]
            set_step("lua", "写入 Lua 清单", "ok", res["path"])
        except Exception as e:  # noqa: BLE001
            set_step("lua", "写入 Lua 清单", "err", str(e))
            job["ok"] = False
            job["error"] = str(e)
            return

        set_step("manifest", "下载 manifest", "running", "正在获取 depot 列表…")
        m = None
        try:
            def on_progress(done, total, depot, ok):
                set_step("manifest", "下载 manifest", "running", f"{done}/{total} 个 depot（{depot} {'✓' if ok else '✗'}）")

            m = manifest.download_for_app(appid, progress=on_progress)
            if m["total"] == 0:
                set_step("manifest", "下载 manifest", "warn", "该游戏没有可下载的 depot")
            elif m["ok"] == m["total"]:
                set_step("manifest", "下载 manifest", "ok", f"{m['ok']}/{m['total']} 个 depot 已写入 depotcache")
            else:
                set_step("manifest", "下载 manifest", "warn", f"{m['ok']}/{m['total']} 个 depot 成功，其余上游暂无")
        except Exception as e:  # noqa: BLE001
            set_step("manifest", "下载 manifest", "warn", str(e))

        set_step("kernel", "OpenSteamTool 内核", "running", "正在检查…")
        st = kernel.status()
        if st["installed"] and st["enabled"]:
            set_step("kernel", "OpenSteamTool 内核", "ok", f"运行中（{st['version'] or '未知版本'}）")
        elif st["installed"] and st["hasEntry"]:
            try:
                kernel.enable()
                set_step("kernel", "OpenSteamTool 内核", "ok", "已自动启用")
            except Exception as e:  # noqa: BLE001
                set_step("kernel", "OpenSteamTool 内核", "warn", f"已安装但启用失败：{e}")
        elif st["installed"]:
            try:
                remote = kernel.remote_info(force=True)
                kernel.install(remote.get("downloadUrl") or "")
                set_step("kernel", "OpenSteamTool 内核", "ok", f"旧版缺少 dwmapi.dll 入口，已自动更新到 {kernel.local_version() or remote.get('version') or '最新版'} 并启用")
            except Exception as e:  # noqa: BLE001
                set_step("kernel", "OpenSteamTool 内核", "warn", f"已安装但缺少 dwmapi.dll 注入入口，自动更新失败：{e}")
        else:
            set_step("kernel", "OpenSteamTool 内核", "warn", "未安装，请到「内核」面板安装")

        set_step("restart", "重启 Steam 生效", "info", "完全退出 Steam 后重新打开，游戏会出现在库中")
        ok = all(s["status"] in ("ok", "info") for s in job["steps"])
        job["ok"] = ok
        job["state"] = build_state()
        job["library"] = build_library()
        config.add_activity(f"入库 {job['name']} 到 Steam", "ok" if ok else "warn")
    except Exception as e:  # noqa: BLE001
        job["ok"] = False
        job["error"] = str(e)
    finally:
        job["busy"] = False


def start_import(appid: int, include_dlc: bool = True, pin: bool = False, name_comment: bool = True) -> dict:
    import uuid

    job_id = uuid.uuid4().hex[:12]
    peek = steamcmd.peek_cache(appid)
    job = {
        "id": job_id,
        "appid": int(appid),
        "name": peek.get("name") or f"App {appid}",
        "busy": True,
        "ok": None,
        "error": "",
        "steps": [],
        "state": None,
        "library": None,
    }
    with _import_lock:
        _import_jobs[job_id] = job
        if len(_import_jobs) > 30:
            for k in list(_import_jobs)[:-30]:
                _import_jobs.pop(k, None)
    threading.Thread(target=_run_import, args=(job_id, int(appid), include_dlc, pin, name_comment), daemon=True).start()
    return _job_public(job)


_show_callback = None


def set_show_callback(fn):
    global _show_callback
    _show_callback = fn


def start_background():
    def warm():
        try:
            keys.ensure_fresh()
        except Exception:
            pass
        try:
            kernel.remote_info()
        except Exception:
            pass
        if config.load_settings().get("manifestMonitor"):
            try:
                manifest.set_monitor(True)
            except Exception:
                pass
        if config.load_settings().get("bridgeEnabled"):
            try:
                bridge.start()
            except Exception:
                pass

    threading.Thread(target=warm, daemon=True).start()


class _Server(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True


def serve(port: int = DEFAULT_PORT):
    config.ensure_dirs()
    start_background()
    return _Server(("127.0.0.1", port), Handler)
