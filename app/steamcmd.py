import json
import re
import time
from pathlib import Path

from . import config
from .http_util import http_get, http_json

APPINFO_TTL = 24 * 3600
STORE_TTL = 7 * 24 * 3600


def _cache_file(kind: str, key: str) -> Path:
    d = config.CACHE_DIR / kind
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{key}.json"


def _read_cache(path: Path, ttl: float):
    if path.exists():
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            if time.time() - doc.get("_ts", 0) < ttl:
                return doc.get("data")
        except Exception:
            pass
    return None


def _write_cache(path: Path, data):
    try:
        path.write_text(json.dumps({"_ts": time.time(), "data": data}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def get_app_info(appid: int, refresh: bool = False) -> dict:
    appid = int(appid)
    path = _cache_file("appinfo", str(appid))
    if not refresh:
        cached = _read_cache(path, APPINFO_TTL)
        if cached:
            return cached
    doc = http_json(f"https://api.steamcmd.net/v1/info/{appid}", timeout=30, retries=2)
    app = (doc.get("data") or {}).get(str(appid))
    if not app:
        raise RuntimeError(f"api.steamcmd.net 没有返回 AppID {appid} 的信息")
    common = app.get("common") or {}
    depots = {}
    depot_dlc = {}
    dlc = []
    for k, v in (app.get("depots") or {}).items():
        if not str(k).isdigit() or not isinstance(v, dict):
            continue
        if "depotfromapp" in v:
            continue
        if "dlcappid" in v:
            try:
                did = int(v["dlcappid"])
                depot_dlc[int(k)] = did
                if did not in dlc:
                    dlc.append(did)
            except Exception:
                pass
        gid = ((v.get("manifests") or {}).get("public") or {}).get("gid", "")
        depots[int(k)] = str(gid or "")
    for d in str((app.get("extended") or {}).get("listofdlc", "") or "").split(","):
        d = d.strip()
        if d.isdigit() and int(d) not in dlc:
            dlc.append(int(d))
    data = {
        "appid": appid,
        "name": common.get("name") or f"App {appid}",
        "type": common.get("type") or "",
        "depots": {str(k): v for k, v in depots.items()},
        "depot_dlc": {str(k): v for k, v in depot_dlc.items()},
        "dlc": dlc,
    }
    _write_cache(path, data)
    return data


def store_details(appid: int, refresh: bool = False) -> dict:
    appid = int(appid)
    path = _cache_file("store", str(appid))
    if not refresh:
        cached = _read_cache(path, STORE_TTL)
        if cached:
            return cached
    data = {}
    try:
        doc = http_json(f"https://store.steampowered.com/api/appdetails?appids={appid}&l=schinese", timeout=25, retries=1)
        entry = (doc or {}).get(str(appid)) or {}
        if entry.get("success") and isinstance(entry.get("data"), dict):
            d = entry["data"]
            data = {
                "name": d.get("name") or "",
                "header": d.get("header_image") or "",
                "capsule": (d.get("capsule_imagev5") or d.get("capsule_image") or ""),
                "short": re.sub(r"<[^>]+>", "", d.get("short_description") or "")[:300],
                "genres": [g.get("description") for g in (d.get("genres") or []) if isinstance(g, dict)][:4],
                "release": (d.get("release_date") or {}).get("date") or "",
                "developers": (d.get("developers") or [])[:3],
                "publishers": (d.get("publishers") or [])[:3],
            }
    except Exception:
        data = {}
    _write_cache(path, data)
    return data


def store_search(query: str, limit: int = 12) -> list:
    q = (query or "").strip()
    if not q:
        return []
    results = []
    if q.isdigit():
        try:
            info = get_app_info(int(q))
            details = store_details(int(q))
            results.append({
                "appid": int(q),
                "name": details.get("name") or info.get("name") or f"App {q}",
                "en": info.get("name") or "",
                "tiny": "",
                "depots": len(info.get("depots") or {}),
                "dlc": len(info.get("dlc") or []),
            })
        except Exception:
            pass
    try:
        doc = http_json(f"https://store.steampowered.com/api/storesearch/?term={_quote(q)}&cc=cn&l=schinese", timeout=25)
        for item in (doc.get("items") or [])[:limit]:
            appid = int(item.get("id") or 0)
            if not appid or any(r["appid"] == appid for r in results):
                continue
            results.append({
                "appid": appid,
                "name": item.get("name") or f"App {appid}",
                "en": "",
                "tiny": item.get("tiny_image") or "",
                "depots": None,
                "dlc": None,
            })
    except Exception:
        pass
    return results[:limit]


def _quote(s: str) -> str:
    from urllib.parse import quote

    return quote(s, safe="")


def game_summary(appid: int, installed: dict | None = None) -> dict:
    appid = int(appid)
    info = None
    details = {}
    try:
        info = get_app_info(appid)
    except Exception:
        info = None
    try:
        details = store_details(appid)
    except Exception:
        details = {}
    name = details.get("name") or (info or {}).get("name") or f"App {appid}"
    en = (info or {}).get("name") or ""
    if en == name:
        en = ""
    return {
        "appid": appid,
        "name": name,
        "en": en,
        "depots": len((info or {}).get("depots") or {}),
        "dlc": len((info or {}).get("dlc") or []),
        "short": details.get("short") or "",
        "genres": details.get("genres") or [],
        "release": details.get("release") or "",
        "developers": details.get("developers") or [],
        "installed": installed,
    }


def peek_cache(appid: int) -> dict:
    appid = int(appid)
    info = _read_cache(_cache_file("appinfo", str(appid)), 10 ** 9) or {}
    details = _read_cache(_cache_file("store", str(appid)), 10 ** 9) or {}
    name = details.get("name") or info.get("name") or ""
    en = info.get("name") or ""
    if en == name:
        en = ""
    return {
        "name": name,
        "en": en,
        "depots": len(info.get("depots") or {}) if info else None,
        "dlc": len(info.get("dlc") or []) if info else None,
        "short": details.get("short") or "",
        "genres": details.get("genres") or [],
        "release": details.get("release") or "",
        "header": details.get("header") or "",
        "capsule": details.get("capsule") or "",
        "hasInfo": bool(info),
        "hasStore": bool(details),
    }


_FEATURED_TTL = 600
_featured = {"ts": 0.0, "items": []}


def featured_pool() -> list:
    if _featured["items"] and time.time() - _featured["ts"] < _FEATURED_TTL:
        return _featured["items"]
    items = []
    seen = set()
    try:
        doc = http_json("https://store.steampowered.com/api/featuredcategories?cc=CN&l=schinese", timeout=20, retries=1)
        for key in ("top_sellers", "new_releases", "specials", "coming_soon"):
            block = (doc or {}).get(key) or {}
            for it in block.get("items") or []:
                aid = it.get("id")
                name = it.get("name")
                if not aid or not name or aid in seen:
                    continue
                low = name.lower()
                if any(k in low for k in ("soundtrack", "dlc", "season pass", "bundle", "demo", "playtest", "artbook", "wallpaper", "expansion pass")):
                    continue
                seen.add(aid)
                final = it.get("final_price")
                items.append({
                    "appid": int(aid),
                    "name": name,
                    "discount": int(it.get("discount_percent") or 0),
                    "price": round(final / 100, 2) if isinstance(final, (int, float)) and final > 0 else 0,
                    "currency": it.get("currency") or "",
                    "image": it.get("large_capsule_image") or it.get("small_capsule_image") or "",
                })
    except Exception:
        pass
    if items:
        _featured["items"] = items
        _featured["ts"] = time.time()
    return _featured["items"]
