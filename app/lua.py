import re
import time
from pathlib import Path

from . import config, keys, steam, steamcmd


def _fmt_ago(ts: float) -> str:
    if not ts:
        return "—"
    delta = max(0, time.time() - ts)
    if delta < 60:
        return "刚刚"
    if delta < 3600:
        return f"{int(delta // 60)} 分钟前"
    if delta < 86400:
        return f"{int(delta // 3600)} 小时前"
    return f"{int(delta // 86400)} 天前"


def build_lua(appid: int, include_dlc: bool = True, pin: bool = False, name_comment: bool = True) -> dict:
    appid = int(appid)
    info = steamcmd.get_app_info(appid)
    k = keys.keys()
    t = keys.tokens()
    depots = {int(d): g for d, g in (info.get("depots") or {}).items()}
    depot_dlc = {int(d): int(x) for d, x in (info.get("depot_dlc") or {}).items()}
    dlc_ids = [int(x) for x in (info.get("dlc") or [])]

    lines = ["-- lua by SteamLuaManager (route B)", ""]
    matched = 0
    app_key = k.get(str(appid))
    if app_key:
        lines.append(f'addappid({appid}, 1, "{app_key}")')
        matched += 1
    else:
        lines.append(f"addappid({appid})")

    depot_count = 0
    for depot in sorted(depots):
        if not include_dlc and depot in depot_dlc:
            continue
        depot_count += 1
        dk = k.get(str(depot))
        if dk:
            lines.append(f'addappid({depot}, 1, "{dk}")')
            matched += 1
        else:
            lines.append(f"addappid({depot})")
        if pin and depots[depot]:
            lines.append(f'setManifestid({depot},"{depots[depot]}",0)')

    if str(appid) in t:
        lines.append(f'addtoken({appid}, "{t[str(appid)]}")')
        matched += 1

    dlc_written = 0
    if include_dlc:
        for d in dlc_ids:
            dk = k.get(str(d))
            if dk:
                lines.append(f'addappid({d}, 1, "{dk}")')
                matched += 1
                dlc_written += 1
            if str(d) in t:
                lines.append(f'addtoken({d}, "{t[str(d)]}")')
                matched += 1

    if name_comment:
        lines.append(f"-- {info.get('name') or appid}")
    text = "\n".join(lines) + "\n"
    return {
        "appid": appid,
        "lua": text,
        "stats": {
            "depots": depot_count,
            "matched": matched,
            "dlc": len(dlc_ids) if include_dlc else 0,
            "dlcWritten": dlc_written,
            "tokens": 1 if str(appid) in t else 0,
            "lines": len(lines),
        },
        "info": info,
    }


def lua_path(appid: int) -> Path | None:
    d = steam.lua_dir()
    return (d / f"{int(appid)}.lua") if d else None


def disabled_path(appid: int) -> Path | None:
    d = steam.disable_dir()
    return (d / f"{int(appid)}.lua") if d else None


def write_lua(appid: int, content: str) -> str:
    p = lua_path(appid)
    if not p:
        raise RuntimeError("未检测到 Steam 目录，无法写入 config/lua")
    p.write_text(content, encoding="utf-8")
    dp = disabled_path(appid)
    if dp and dp.exists():
        try:
            dp.unlink()
        except Exception:
            pass
    return str(p)


def read_lua(appid: int) -> str:
    for p in (lua_path(appid), disabled_path(appid)):
        if p and p.exists():
            try:
                return p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass
    return ""


def parse_lua(text: str) -> dict:
    addappid = len(re.findall(r"^\s*addappid\s*\(", text, re.M))
    addtoken = len(re.findall(r"^\s*addtoken\s*\(", text, re.M))
    pinned = bool(re.search(r"^\s*setManifestid\s*\(", text, re.M))
    name = ""
    for line in reversed(text.splitlines()):
        m = re.match(r"^\s*--\s*(.+?)\s*$", line)
        if not m:
            continue
        cand = m.group(1).strip()
        low = cand.lower()
        if "lua by" in low or "(" in cand or low in ("dlcs", "dlc", "steamlua"):
            continue
        name = cand
        break
    return {"addappid": addappid, "addtoken": addtoken, "pinned": pinned, "name": name}


def scan_installed() -> list:
    out = []
    ld = steam.lua_dir(create=False)
    dd = steam.disable_dir(create=False)
    seen = set()
    for base, enabled in ((ld, True), (dd, False)):
        if not base or not base.is_dir():
            continue
        for p in sorted(base.glob("*.lua")):
            if not p.stem.isdigit():
                continue
            appid = int(p.stem)
            if appid in seen:
                continue
            seen.add(appid)
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
                st = p.stat()
            except Exception:
                continue
            parsed = parse_lua(text)
            out.append({
                "appid": appid,
                "enabled": enabled,
                "pinned": parsed["pinned"],
                "addappid": parsed["addappid"],
                "addtoken": parsed["addtoken"],
                "name": parsed["name"],
                "updated": _fmt_ago(st.st_mtime),
                "mtime": st.st_mtime,
                "size": st.st_size,
            })
    out.sort(key=lambda x: -x["mtime"])
    return out


def set_enabled(appid: int, enabled: bool) -> dict:
    appid = int(appid)
    src = disabled_path(appid) if enabled else lua_path(appid)
    dst = lua_path(appid) if enabled else disabled_path(appid)
    if not src or not dst:
        raise RuntimeError("未检测到 Steam 目录")
    if not src.exists():
        if dst.exists():
            return {"appid": appid, "enabled": enabled}
        raise RuntimeError("找不到该游戏的 Lua 文件")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    src.replace(dst)
    return {"appid": appid, "enabled": enabled}


def delete(appid: int) -> dict:
    appid = int(appid)
    removed = []
    for p in (lua_path(appid), disabled_path(appid)):
        if p and p.exists():
            try:
                p.unlink()
                removed.append(str(p))
            except Exception:
                pass
    return {"appid": appid, "removed": removed}


def generate(appid: int, include_dlc: bool = True, pin: bool = False, name_comment: bool = True) -> dict:
    built = build_lua(appid, include_dlc=include_dlc, pin=pin, name_comment=name_comment)
    path = write_lua(appid, built["lua"])
    config.remember_app(appid)
    name = (built["info"] or {}).get("name") or str(appid)
    config.add_activity(f"生成 {name} 的 Lua 清单", "ok")
    return {"appid": int(appid), "path": path, "lua": built["lua"], "stats": built["stats"], "name": name}
