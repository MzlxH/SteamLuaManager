import threading
from pathlib import Path

from . import config
from .http_util import http_get

_lock = threading.Lock()
_extra = {}


def register_url(appid: int, kind: str, url: str):
    if url:
        _extra[(int(appid), kind)] = url

SOURCES = {
    "hero": [
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg",
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero_2x.jpg",
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/library_hero.jpg",
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
    ],
    "poster": [
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg",
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg",
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/capsule_616x353.jpg",
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
    ],
    "logo": [
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/logo.png",
    ],
    "header": [
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
    ],
    "capsule": [
        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/capsule_616x353.jpg",
        "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/capsule_616x353.jpg",
    ],
}

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def _cache_path(appid: int, kind: str) -> Path:
    return config.COVERS_DIR / f"{appid}_{kind}.img"


def get_art(appid: int, kind: str):
    if kind not in SOURCES:
        return None, None
    appid = int(appid)
    path = _cache_path(appid, kind)
    with _lock:
        if path.exists() and path.stat().st_size > 0:
            return path.read_bytes(), _sniff_mime(path.read_bytes()[:16])
    urls = []
    extra = _extra.get((appid, kind))
    if extra:
        urls.append(extra)
    urls.extend(tpl.format(appid=appid) for tpl in SOURCES[kind])
    urls.extend(_store_urls(appid, kind))
    for url in urls:
        try:
            data = http_get(url, timeout=25, retries=0)
            if len(data) < 64:
                continue
            with _lock:
                path.write_bytes(data)
            return data, _sniff_mime(data[:16])
        except Exception:
            continue
    return None, None


def _store_urls(appid: int, kind: str) -> list:
    try:
        from . import steamcmd

        meta = steamcmd.peek_cache(appid)
    except Exception:
        return []
    header = meta.get("header") or ""
    capsule = meta.get("capsule") or ""
    if kind == "hero":
        return [u for u in (header,) if u]
    if kind == "poster":
        return [u for u in (header, capsule) if u]
    if kind == "header":
        return [u for u in (header,) if u]
    if kind == "capsule":
        return [u for u in (capsule,) if u]
    return []


def _sniff_mime(head: bytes) -> str:
    if head[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"
