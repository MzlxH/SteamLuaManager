import os
import sys
from pathlib import Path

from . import config


def _registry_steam_path() -> str:
    if sys.platform != "win32":
        return ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            val, _ = winreg.QueryValueEx(k, "SteamPath")
            return str(val or "")
    except Exception:
        return ""


def _is_steam_dir(p: Path) -> bool:
    if not p or not p.is_dir():
        return False
    return (p / "steam.exe").exists() or (p / "config").is_dir() or (p / "steamapps").is_dir()


def detect_steam_path() -> str:
    settings = config.load_settings()
    configured = (settings.get("steamPath") or "").strip()
    if configured and _is_steam_dir(Path(configured)):
        return str(Path(configured))
    candidates = []
    reg = _registry_steam_path()
    if reg:
        candidates.append(Path(reg))
    for drive in ("C", "D", "E", "F"):
        candidates.append(Path(f"{drive}:/Steam"))
        candidates.append(Path(f"{drive}:/Program Files (x86)/Steam"))
        candidates.append(Path(f"{drive}:/Program Files/Steam"))
        candidates.append(Path(f"{drive}:/SteamLibrary"))
    for c in candidates:
        if _is_steam_dir(c):
            return str(c)
    return ""


def steam_path() -> Path | None:
    p = detect_steam_path()
    return Path(p) if p else None


def lua_dir(create: bool = True) -> Path | None:
    sp = steam_path()
    if not sp:
        return None
    d = sp / "config" / "lua"
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def disable_dir(create: bool = True) -> Path | None:
    d = lua_dir(create=False)
    if not d:
        return None
    dd = d / "Disable"
    if create:
        dd.mkdir(parents=True, exist_ok=True)
    return dd


def depotcache_dir(create: bool = True) -> Path | None:
    sp = steam_path()
    if not sp:
        return None
    d = sp / "depotcache"
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def info() -> dict:
    sp = steam_path()
    if not sp:
        return {
            "path": "",
            "detected": False,
            "exists": False,
            "luaDir": "",
            "disableDir": "",
            "depotcacheDir": "",
            "steamCfg": False,
        }
    lua = sp / "config" / "lua"
    return {
        "path": str(sp),
        "detected": True,
        "exists": sp.is_dir(),
        "luaDir": str(lua),
        "disableDir": str(lua / "Disable"),
        "depotcacheDir": str(sp / "depotcache"),
        "steamCfg": (sp / "steam.cfg").exists(),
    }


def set_steam_cfg(enabled: bool) -> bool:
    sp = steam_path()
    if not sp:
        raise RuntimeError("未检测到 Steam 目录")
    cfg = sp / "steam.cfg"
    if enabled:
        cfg.write_text("BootStrapperInhibitAll=Enable\n", encoding="utf-8")
    elif cfg.exists():
        cfg.unlink()
    return cfg.exists()
