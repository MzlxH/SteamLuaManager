import json
import re
import threading
import time
from pathlib import Path

from . import config, steam, steamcmd
from .http_util import HttpError, http_get

PROBE_DEPOT = 401
PROBE_GID = "3169084482272098670"

UPSTREAMS = [
    {"id": "20770407", "name": "20770407", "url": "https://20770407.xyz/manifest/{depot}/{gid}", "headers": {}},
    {"id": "manifestdex", "name": "ManifestDeX", "url": "https://manifest.manifestdex.com/{gid}", "headers": {"User-Agent": "ManifestDeX/1.0"}},
    {"id": "wudrm", "name": "wudrm", "url": "http://gmrc.wudrm.com/manifest/{gid}", "headers": {}},
    {"id": "steamrun", "name": "steamrun", "url": "https://manifest.steam.run/api/manifest/{gid}", "headers": {}},
    {"id": "opensteamtool", "name": "OpenSteamTool", "url": "https://manifest.opensteamtool.com/{gid}", "headers": {}},
]

_cooldown = {}
_preferred = {"id": None}
_monitor_thread = None
_monitor_stop = threading.Event()
_monitor_state = {"running": False, "last": "", "fetched": 0}


def _extract_code(upstream_id: str, text: str):
    text = (text or "").strip()
    if upstream_id == "steamrun":
        m = re.search(r'"content"\s*:\s*"(\d+)"', text)
        return m.group(1) if m else None
    if text.isdigit():
        return text
    m = re.search(r'"content"\s*:\s*"(\d+)"', text)
    return m.group(1) if m else None


def fetch_code(depot: int, gid: str, timeout: float = 6):
    now = time.time()
    order = list(UPSTREAMS)
    pref = _preferred["id"]
    if pref:
        order.sort(key=lambda u: 0 if u["id"] == pref else 1)
    for up in order:
        if _cooldown.get(up["id"], 0) > now:
            continue
        url = up["url"].format(depot=depot, gid=gid)
        try:
            body = http_get(url, headers=up["headers"], timeout=timeout, retries=0)
            code = _extract_code(up["id"], body.decode("utf-8", "replace"))
            if code:
                _preferred["id"] = up["id"]
                return up["id"], code
            _cooldown[up["id"]] = now + 60
        except Exception:
            _cooldown[up["id"]] = now + 60
    return None, None


def test_upstreams() -> list:
    out = []
    for up in UPSTREAMS:
        url = up["url"].format(depot=PROBE_DEPOT, gid=PROBE_GID)
        t0 = time.time()
        try:
            body = http_get(url, headers=up["headers"], timeout=10, retries=0)
            code = _extract_code(up["id"], body.decode("utf-8", "replace"))
            latency = int((time.time() - t0) * 1000)
            out.append({"id": up["id"], "name": up["name"], "url": up["url"], "status": "ok" if code else "fail", "latency": latency})
            if not code:
                _cooldown[up["id"]] = time.time() + 60
        except Exception:
            out.append({"id": up["id"], "name": up["name"], "url": up["url"], "status": "fail", "latency": 0})
            _cooldown[up["id"]] = time.time() + 60
    return out


def download_manifest(depot: int, gid: str) -> dict:
    dc = steam.depotcache_dir()
    if not dc:
        raise RuntimeError("未检测到 Steam 目录")
    target = dc / f"{depot}_{gid}.manifest"
    if target.exists() and target.stat().st_size > 0:
        return {"depot": depot, "gid": gid, "path": str(target), "size": target.stat().st_size, "cached": True}
    upstream, code = fetch_code(depot, gid)
    if not code:
        raise RuntimeError(f"所有取码上游都不可用（depot {depot}）")
    url = f"https://steampipe.akamaized.net/depot/{depot}/manifest/{gid}/5/{code}"
    data = http_get(url, timeout=40, retries=1)
    if len(data) < 16:
        raise RuntimeError("CDN 返回的 manifest 为空")
    target.write_bytes(data)
    return {"depot": depot, "gid": gid, "path": str(target), "size": len(data), "cached": False, "upstream": upstream}


def download_for_app(appid: int, limit: int = 12, progress=None) -> dict:
    from concurrent.futures import ThreadPoolExecutor, as_completed

    info = steamcmd.get_app_info(appid)
    depots = {int(d): g for d, g in (info.get("depots") or {}).items() if g}
    targets = sorted(depots)[:limit]
    total = len(targets)
    results = {}
    ok = 0
    done = 0
    if total:
        with ThreadPoolExecutor(max_workers=min(4, total)) as pool:
            futs = {pool.submit(download_manifest, d, depots[d]): d for d in targets}
            for fut in as_completed(futs):
                d = futs[fut]
                done += 1
                try:
                    r = fut.result()
                    ok += 1
                    results[d] = {"depot": d, "ok": True, "size": r["size"], "cached": r.get("cached", False)}
                except Exception as e:  # noqa: BLE001
                    results[d] = {"depot": d, "ok": False, "error": str(e)}
                if progress:
                    try:
                        progress(done, total, d, results[d]["ok"])
                    except Exception:
                        pass
    ordered = [results[d] for d in targets]
    config.add_activity(f"下载 {info.get('name') or appid} 的 manifest（{ok}/{len(ordered)}）", "ok" if ok else "warn")
    return {"appid": int(appid), "total": len(ordered), "ok": ok, "results": ordered}


def save_hub_key(key: str) -> dict:
    key = (key or "").strip()
    config.save_settings({"manifestHubKeyEnc": config.protect_secret(key) if key else ""})
    return {"saved": bool(key)}


def hub_key() -> str:
    return config.unprotect_secret(config.load_settings().get("manifestHubKeyEnc") or "")


def hub_fetch(depot: int, gid: str):
    key = hub_key()
    if not key:
        return None
    url = f"https://api.manifesthub2.filegear-sg.me/manifest?depotid={depot}&manifestid={gid}"
    try:
        data = http_get(url, headers={"X-API-Key": key, "Authorization": f"Bearer {key}"}, timeout=30, retries=0)
        if len(data) > 16:
            return data
    except Exception:
        pass
    return None


def _monitor_loop():
    _monitor_state["running"] = True
    sp = steam.steam_path()
    log = (sp / "logs" / "content_log.txt") if sp else None
    pos = log.stat().st_size if log and log.exists() else 0
    while not _monitor_stop.is_set():
        try:
            if log and log.exists():
                size = log.stat().st_size
                if size < pos:
                    pos = 0
                if size > pos:
                    with log.open("r", encoding="utf-8", errors="replace") as f:
                        f.seek(pos)
                        chunk = f.read()
                        pos = f.tell()
                    for m in re.finditer(r"depot/(\d+)/manifest/(\d+)", chunk):
                        depot, gid = int(m.group(1)), m.group(2)
                        try:
                            r = download_manifest(depot, gid)
                            _monitor_state["fetched"] += 1
                            _monitor_state["last"] = f"{depot} · {r['size']} bytes"
                            config.add_activity(f"监听补齐 manifest {depot}", "ok")
                        except Exception:
                            pass
        except Exception:
            pass
        _monitor_stop.wait(3)
    _monitor_state["running"] = False


def set_monitor(enabled: bool) -> dict:
    global _monitor_thread
    config.save_settings({"manifestMonitor": bool(enabled)})
    if enabled:
        if not (_monitor_thread and _monitor_thread.is_alive()):
            _monitor_stop.clear()
            _monitor_thread = threading.Thread(target=_monitor_loop, daemon=True)
            _monitor_thread.start()
    else:
        _monitor_stop.set()
    return {"enabled": bool(enabled), "running": _monitor_state["running"], "fetched": _monitor_state["fetched"], "last": _monitor_state["last"]}


def monitor_state() -> dict:
    return {"enabled": bool(config.load_settings().get("manifestMonitor")), "running": _monitor_state["running"], "fetched": _monitor_state["fetched"], "last": _monitor_state["last"]}
