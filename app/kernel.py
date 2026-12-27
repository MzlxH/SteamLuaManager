import hashlib
import io
import json
import re
import time
import zipfile
from pathlib import Path

from . import config, steam
from .http_util import HttpError, http_get, http_json, mirror_urls

GITHUB_LATEST = "https://api.github.com/repos/huanyuejue/OpenSteamTool/releases/latest"
TOML_RAW = "https://raw.githubusercontent.com/huanyuejue/steam-monitor/main/{channel}/{component}/{sha}.toml"
TOML_TARGETS = [("pattern", "steamclient"), ("pattern", "steamui"), ("ipc", "steamclient")]

BODY_DLLS = ["OpenSteamTool.dll", "xinput1_4.dll"]
ENTRY_DLL = "dwmapi.dll"
LEGACY_ENTRIES = ["version.dll", "version.dll.disabled", "version.dll.off", "dwmapi.dll.disabled"]
OFF = ".off"
DISABLED = ".disabled"
WHITELIST = {"dwmapi.dll", "xinput1_4.dll", "opensteamtool.dll"}
VERSION_MARKER = bytes([0xFF, 0xFF, 0xFF, 0xFF, 0x00, 0x00, 0x00, 0x00])

_remote_cache = {"ts": 0.0, "data": None}


def _sp() -> Path:
    sp = steam.steam_path()
    if not sp:
        raise RuntimeError("未检测到 Steam 目录")
    return sp


def local_version() -> str:
    try:
        sp = _sp()
    except Exception:
        return ""
    for name in ("OpenSteamTool.dll", "OpenSteamTool.dll" + OFF):
        p = sp / name
        if not p.exists():
            continue
        try:
            data = p.read_bytes()
        except Exception:
            continue
        idx = data.find(VERSION_MARKER)
        while idx != -1:
            start = idx + len(VERSION_MARKER)
            end = start
            while end < len(data) and data[end] != 0:
                end += 1
            if end > start:
                ver = data[start:end].decode("ascii", "replace")
                if re.match(r"^v?\d+\.\d+\.\d+", ver):
                    return ver
            idx = data.find(VERSION_MARKER, idx + 1)
    return ""


def remote_info(force: bool = False) -> dict:
    if not force and _remote_cache["data"] and time.time() - _remote_cache["ts"] < 600:
        return _remote_cache["data"]
    doc = http_json(GITHUB_LATEST, timeout=25, retries=1)
    tag = doc.get("tag_name") or "0.0.0"
    url = ""
    for a in doc.get("assets") or []:
        name = a.get("name") or ""
        if "-Release" in name and name.endswith(".zip"):
            url = a.get("browser_download_url") or ""
            break
    notes = ""
    body = doc.get("body") or ""
    m = re.search(r"##\s*更新内容\s*\n(.*?)(?:\n##\s|\Z)", body, re.S)
    notes = (m.group(1) if m else body).strip()[:600]
    data = {
        "version": tag,
        "downloadUrl": url,
        "releaseUrl": doc.get("html_url") or f"https://github.com/huanyuejue/OpenSteamTool/releases/tag/{tag}",
        "notes": notes,
    }
    _remote_cache["ts"] = time.time()
    _remote_cache["data"] = data
    return data


def status() -> dict:
    sp = steam.steam_path()
    if not sp:
        return {
            "installed": False, "enabled": False, "version": "", "latest": "", "downloadUrl": "",
            "releaseUrl": "", "notes": "", "files": [], "tomlReady": False, "steamCfg": False, "hasEntry": False,
        }
    body_present = [n for n in BODY_DLLS if (sp / n).exists()]
    body_off = [n for n in BODY_DLLS if (sp / (n + OFF)).exists()]
    entry = (sp / ENTRY_DLL).exists()
    installed = bool(body_present or body_off)
    enabled = bool(body_present) and entry and not body_off
    files = [n for n in ("dwmapi.dll", "OpenSteamTool.dll", "xinput1_4.dll") if (sp / n).exists()]
    files += [n for n in ("OpenSteamTool.dll.off", "xinput1_4.dll.off", "dwmapi.dll.off") if (sp / n).exists()]
    return {
        "installed": installed,
        "enabled": enabled,
        "version": local_version(),
        "latest": "",
        "downloadUrl": "",
        "releaseUrl": "",
        "notes": "",
        "files": files,
        "tomlReady": (sp / "opensteamtool.toml").exists(),
        "steamCfg": (sp / "steam.cfg").exists(),
        "hasEntry": entry,
    }


def _normalize_entry(sp: Path):
    entry = sp / ENTRY_DLL
    entry_disabled = sp / (ENTRY_DLL + DISABLED)
    if not entry.exists() and entry_disabled.exists():
        entry_disabled.replace(entry)
    for name in LEGACY_ENTRIES:
        p = sp / name
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass


def install(download_url: str = "") -> dict:
    sp = _sp()
    if not download_url:
        download_url = remote_info(force=True).get("downloadUrl") or ""
    if not download_url:
        raise RuntimeError("没有找到可下载的内核安装包")
    for dll in BODY_DLLS + [ENTRY_DLL]:
        p = sp / dll
        if p.exists():
            try:
                with open(p, "r+b"):
                    pass
            except Exception as e:  # noqa: BLE001
                raise RuntimeError(f"{dll} 正被占用，请先退出 Steam 再安装") from e
    last_err = None
    data = None
    for url in mirror_urls(download_url, config.load_settings().get("mirror") or "direct"):
        try:
            data = http_get(url, timeout=180, retries=0)
            if data[:2] == b"PK":
                break
            data = None
        except Exception as e:  # noqa: BLE001
            last_err = e
            data = None
    if not data:
        raise RuntimeError(f"内核下载失败：{last_err}")
    extracted = 0
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            name = Path(info.filename).name
            if name.lower() not in WHITELIST:
                continue
            target = sp / name
            with zf.open(info) as src, open(target, "wb") as dst:
                dst.write(src.read())
            extracted += 1
    if extracted == 0:
        raise RuntimeError("安装包里没有内核 DLL")
    for name in BODY_DLLS + [ENTRY_DLL]:
        stale = sp / (name + OFF)
        if stale.exists():
            try:
                stale.unlink()
            except Exception:
                pass
    _normalize_entry(sp)
    ver = local_version()
    config.add_activity(f"安装 OpenSteamTool 内核 {ver or ''}".strip(), "ok")
    return {"installed": True, "version": ver, "files": [n for n in ("dwmapi.dll", "OpenSteamTool.dll", "xinput1_4.dll") if (sp / n).exists()]}


def disable() -> dict:
    sp = _sp()
    done = 0
    for dll in BODY_DLLS + [ENTRY_DLL]:
        p = sp / dll
        if not p.exists():
            continue
        target = sp / (dll + OFF)
        if target.exists():
            target.unlink()
        p.replace(target)
        done += 1
    if done == 0:
        raise RuntimeError("没有可禁用的内核文件")
    config.add_activity("禁用 OpenSteamTool 内核", "warn")
    return {"disabled": done}


def enable() -> dict:
    sp = _sp()
    done = 0
    for dll in BODY_DLLS + [ENTRY_DLL]:
        p = sp / dll
        off = sp / (dll + OFF)
        if not off.exists():
            continue
        if p.exists():
            try:
                off.unlink()
            except Exception:
                pass
            continue
        off.replace(p)
        done += 1
    if done == 0:
        if not (sp / ENTRY_DLL).exists():
            raise RuntimeError("当前内核缺少 dwmapi.dll 注入入口（旧版内核），请先更新内核")
        raise RuntimeError("内核已是启用状态")
    _normalize_entry(sp)
    config.add_activity("启用 OpenSteamTool 内核", "ok")
    return {"enabled": done}


def uninstall() -> dict:
    sp = _sp()
    removed = 0
    for name in BODY_DLLS + [ENTRY_DLL, "version.dll"]:
        for suffix in ("", OFF, DISABLED):
            p = sp / (name + suffix)
            if p.exists():
                try:
                    p.unlink()
                    removed += 1
                except Exception as e:  # noqa: BLE001
                    raise RuntimeError(f"无法删除 {name + suffix}：{e}") from e
    for rel in (Path("bin") / ENTRY_DLL, Path("bin") / (ENTRY_DLL + OFF), Path("bin") / (ENTRY_DLL + DISABLED)):
        p = sp / rel
        if p.exists():
            try:
                p.unlink()
                removed += 1
            except Exception:
                pass
    config.add_activity("卸载 OpenSteamTool 内核", "warn")
    return {"removed": removed}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_toml() -> dict:
    sp = _sp()
    client = sp / "steamclient64.dll"
    ui = sp / "steamui.dll"
    if not client.exists() or not ui.exists():
        raise RuntimeError("找不到 steamclient64.dll / steamui.dll，无法计算指纹")
    client_sha = _sha256(client)
    ui_sha = _sha256(ui)
    mirror = config.load_settings().get("mirror") or "direct"
    results = []
    for channel, component in TOML_TARGETS:
        sha = ui_sha if component == "steamui" else client_sha
        url = TOML_RAW.format(channel=channel, component=component, sha=sha)
        target_dir = sp / "opensteamtool" / channel / component
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{sha}.toml"
        ok = False
        err = ""
        for u in mirror_urls(url, mirror):
            try:
                data = http_get(u, timeout=30, retries=0)
                target.write_bytes(data)
                ok = True
                break
            except HttpError as e:
                err = f"HTTP {e.status}"
            except Exception as e:  # noqa: BLE001
                err = str(e)
        results.append({"channel": channel, "component": component, "sha": sha[:12], "ok": ok, "path": str(target) if ok else "", "error": err})
    ok_count = sum(1 for r in results if r["ok"])
    config.add_activity(f"拉取签名配置 {ok_count}/{len(results)}", "ok" if ok_count else "warn")
    return {"ok": ok_count, "total": len(results), "results": results}


def set_steam_cfg(enabled: bool) -> dict:
    exists = steam.set_steam_cfg(bool(enabled))
    config.save_settings({"disableSteamUpdate": bool(enabled)})
    config.add_activity(("开启" if enabled else "关闭") + "禁止 Steam 自动更新", "info")
    return {"enabled": exists}
