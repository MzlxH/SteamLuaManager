import html as html_mod
import json
import os
import random
import re
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from . import config, steamcmd
from .http_util import http_get

BASE = "https://flingtrainer.com"
REPO = "https://github.com/dyang886/Game-Cheats-Manager"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
TTL = 1800
_cache = {}
_lock = threading.Lock()
_db = {"ts": 0.0, "items": None, "by_id": {}}

DB_FILES = (
    ("fling_main.json", "fling_main"),
    ("fling_archive.json", "fling_archive"),
    ("xiaoxing.json", "xiaoxing"),
    ("cheat_table.json", "the_cheat_script"),
    ("gcm_trainers.json", None),
)

ORIGIN_LABEL = {
    "fling_main": "风灵月影",
    "fling_archive": "风灵月影·归档",
    "xiaoxing": "小幸姐",
    "the_cheat_script": "CT 脚本",
    "gcm": "GCM 专属",
    "other": "社区上传",
    "ct_other": "CE 脚本",
}

SOURCE_RANK = {
    "fling_main": 0,
    "xiaoxing": 1,
    "the_cheat_script": 2,
    "gcm": 3,
    "other": 4,
    "ct_other": 5,
    "fling_archive": 6,
}

NOTE_BY_ORIGIN = {
    "fling_main": "风灵月影（FLiNG Trainer）修改器，点「查看详情」可读取功能列表并直接下载。",
    "fling_archive": "风灵月影旧版归档条目，本站不直接提供文件下载，可点「作者主页」前往下载。",
    "xiaoxing": "小幸姐修改器，本站不直接提供文件下载，可点「作者主页」前往下载。",
    "the_cheat_script": "CT 脚本（thecheatscript.com），本站不直接提供文件下载，可点「作者主页」前往下载。",
    "gcm": "Game Cheats Manager 专属修改器，文件由 GCM 自己的服务器分发，本软件不直接下载，可在 GCM 客户端里获取。",
    "other": "社区上传的修改器，本站不直接提供文件下载，可点「作者主页」前往下载。",
    "ct_other": "社区上传的 CE 脚本，本站不直接提供文件下载，可点「作者主页」前往下载。",
}


def _strip(s: str) -> str:
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _has_cjk(s: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in s)


def _first(pattern: str, text: str, default: str = "") -> str:
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else default


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


# ---------------- GCM 完整修改器数据库（dyang886/Game-Cheats-Manager） ----------------

DB_NAMES = ("fling_main.json", "fling_archive.json", "xiaoxing.json", "cheat_table.json", "gcm_trainers.json", "translations.json")


def _gcm_settings_dir() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    p = Path(appdata) / "GCM Settings" / "db"
    return p if (p / "gcm_trainers.json").exists() else None


def _sync_from_gcm() -> None:
    src = _gcm_settings_dir()
    if not src:
        return
    dst = config.DATA_DIR / "trainers_db"
    try:
        dst.mkdir(parents=True, exist_ok=True)
        changed = False
        for name in DB_NAMES:
            s = src / name
            if not s.exists():
                continue
            d = dst / name
            if not d.exists() or s.stat().st_mtime > d.stat().st_mtime + 1:
                d.write_bytes(s.read_bytes())
                changed = True
        if changed:
            with _lock:
                _db["items"] = None
                _db["ts"] = 0.0
    except Exception:
        pass


def _db_dir() -> Path | None:
    _sync_from_gcm()
    for p in (
        config.DATA_DIR / "trainers_db",
        config.RESOURCE_DIR / "trainers_db",
        config.APP_DIR / "trainers_db",
    ):
        if (p / "gcm_trainers.json").exists():
            return p
    return None


def _load_translations(d: Path) -> dict:
    out = {}
    p = d / "translations.json"
    if not p.exists():
        return out
    try:
        rows = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return out
    for t in rows:
        if not isinstance(t, dict):
            continue
        en = (t.get("en_US") or "").strip()
        zh = (t.get("zh_CN") or "").strip()
        if not en or not zh:
            continue
        out.setdefault(en.lower(), zh)
        base = re.split(r"\s*[:：(\[–—]\s*|\s+-\s+", en)[0].strip()
        if base and len(base) > 3:
            out.setdefault(base.lower(), zh)
    return out


def _build_db() -> tuple:
    d = _db_dir()
    items, by_id = [], {}
    if not d:
        return items, by_id
    tr = _load_translations(d)
    for fname, fixed_origin in DB_FILES:
        p = d / fname
        if not p.exists():
            continue
        try:
            rows = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for x in rows:
            if not isinstance(x, dict) or not x.get("game_name"):
                continue
            origin = x.get("origin") or fixed_origin or "gcm"
            en = (x.get("game_name") or "").strip()
            custom = (x.get("custom_name_zh") or x.get("custom_name_en") or x.get("custom_name") or "").strip()
            zh = (x.get("custom_name_zh") or "").strip() or tr.get(en.lower(), "")
            author = (x.get("author") or "").strip()
            version = (x.get("version") or "").strip()
            idx = x.get("index")
            ident = f"{fname}:{idx}" if idx is not None else f"{fname}:{en}"
            title = f"《{zh}》修改器" if zh else f"{en} Trainer"
            if custom and custom.lower() not in title.lower():
                title += f" · {custom}"
            if author and author.lower() not in title.lower():
                title += f" · {author}"
            it = {
                "id": ident,
                "url": "gcm://" + urllib.parse.quote(ident, safe=""),
                "game_name": en,
                "name_zh": zh,
                "title": title,
                "origin": origin,
                "source": ORIGIN_LABEL.get(origin, origin),
                "author": author,
                "version": version,
                "date": version,
                "official_url": (x.get("official_url") or "").strip(),
                "gcm_url": (x.get("gcm_url") or "").strip(),
                "custom_name": custom,
                "rank": SOURCE_RANK.get(origin, 9),
                "thumb": "",
            }
            items.append(it)
            by_id[ident] = it
    return items, by_id


def db_items() -> list:
    now = time.time()
    with _lock:
        if _db["items"] is not None and now - _db["ts"] < 60:
            return _db["items"]
    items, by_id = _build_db()
    with _lock:
        _db["items"] = items
        _db["by_id"] = by_id
        _db["ts"] = now
    return items


def _db_by_id() -> dict:
    db_items()
    with _lock:
        return _db["by_id"]


def _search_local(q: str, limit: int = 60) -> list:
    ql = _norm(q)
    if not ql:
        return []
    tokens = ql.split()
    cjk = _has_cjk(ql)
    scored = []
    for it in db_items():
        zh = it["name_zh"].lower()
        en = it["game_name"].lower()
        custom = it["custom_name"].lower()
        author = it["author"].lower()
        hay = f"{zh} {en} {custom} {author}"
        if cjk:
            if ql in zh or ql in custom:
                score = 0 if (zh.startswith(ql) or custom.startswith(ql)) else 1
            elif all(t in hay for t in tokens):
                score = 2
            else:
                continue
        else:
            if ql in en or ql in zh:
                score = 0 if en.startswith(ql) else 1
            elif all(t in hay for t in tokens):
                score = 2
            else:
                continue
        scored.append((score, it["rank"], en, it))
    scored.sort(key=lambda x: (x[0], x[1], x[2]))
    return [dict(it) for _, _, _, it in scored[:limit]]


def featured(count: int = 24) -> list:
    items = db_items()
    if not items:
        return []
    picks = random.sample(items, min(count, len(items)))
    return [dict(it) for it in picks]


# ---------------- 风灵月影（FLiNG Trainer）在线搜索 ----------------

def _search_site(query: str) -> list:
    url = f"{BASE}/?s={urllib.parse.quote(query)}"
    try:
        raw = http_get(url, headers=HEADERS, timeout=20, retries=1).decode("utf-8", "replace")
    except Exception:
        return []
    out = []
    for art in re.findall(r"<article[^>]*>.*?</article>", raw, re.S):
        m = re.search(r'<h2 class="post-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', art, re.S)
        if not m:
            continue
        link, title = m.group(1), _strip(m.group(2))
        day = _first(r'post-details-day">(\d+)<', art)
        mon = _first(r'post-details-month">([^<]+)<', art)
        year = _first(r'post-details-year">(\d+)<', art)
        date = f"{year}-{mon}-{day}" if day and mon and year else ""
        thumb = _first(r'<img[^>]+src="([^"]+)"', art)
        out.append({"title": title, "url": link, "date": date, "thumb": thumb, "source": "风灵月影", "origin": "fling_main"})
    return out


def _search_fling(q: str) -> tuple:
    queries = [q]
    translated = []
    if _has_cjk(q):
        try:
            games = steamcmd.store_search(q, limit=2)
        except Exception:
            games = []
        for g in games[:1]:
            try:
                info = steamcmd.get_app_info(g["appid"])
                en = (info or {}).get("name") or ""
            except Exception:
                en = ""
            if en and en.lower() not in [x.lower() for x in queries]:
                queries.append(en)
                translated.append({"appid": g["appid"], "name": g["name"], "en": en})
                base = en.split(":")[0].strip()
                if base and base.lower() not in [x.lower() for x in queries]:
                    queries.append(base)
    results = []
    seen = set()
    for qq in queries:
        for r in _search_site(qq):
            if r["url"] in seen:
                continue
            seen.add(r["url"])
            results.append(r)
    return results, translated


def search(query: str) -> dict:
    q = (query or "").strip()
    if not q:
        return {"query": q, "results": [], "translated": [], "gcm": 0, "fling": 0, "total": 0}
    key = q.lower()
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit["ts"] < TTL:
            return hit["data"]
    local = _search_local(q, limit=60)
    online, translated = ([], [])
    if not local:
        online, translated = _search_fling(q)
    results = local + online[:20]
    data = {"query": q, "results": results, "translated": translated, "gcm": len(local), "fling": len(online), "total": len(local)}
    with _lock:
        _cache[key] = {"ts": now, "data": data}
    return data


def _fling_detail(url: str) -> dict:
    raw = http_get(url, headers=HEADERS, timeout=25, retries=1).decode("utf-8", "replace")
    title = html_mod.unescape(_first(r'<meta property="og:title" content="([^"]+)"', raw))
    title = re.sub(r"\s*-\s*FLiNG Trainer.*$", "", title).strip()
    image = _first(r'<meta property="og:image" content="([^"]+)"', raw)
    updated = _first(r"Updated:\s*([0-9]{4}[.\-/][0-9]{1,2}[.\-/][0-9]{1,2})", raw)
    if not updated:
        updated = _first(r'article:modified_time" content="([^"]+)"', raw)[:10]
    version = _strip(_first(r"Game Version:\s*([^<]+)", raw))
    options = []
    m = re.search(r"<h6>\s*Options\s*</h6>\s*<p[^>]*>(.*?)</p>", raw, re.S)
    if m:
        for part in re.split(r"<br\s*/?>", m.group(1)):
            txt = _strip(part)
            if txt:
                options.append(txt)
    if not options:
        desc = html_mod.unescape(_first(r'<meta property="og:description" content="([^"]+)"', raw))
        desc = re.sub(r"^Options\s*", "", desc)
        options = [x.strip() for x in re.split(r"\s*Num\s+\d+\s*[–-]\s*", desc) if x.strip()]
    files = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", raw, re.S):
        link = _first(r'class="attachment-link" href="([^"]+)"', row)
        if not link:
            continue
        name = html_mod.unescape(_first(r'class="attachment-link"[^>]*title="([^"]+)"', row)) or _strip(_first(r'class="attachment-link"[^>]*>(.*?)</a>', row))
        files.append({
            "name": name,
            "url": link,
            "date": _strip(_first(r'class="attachment-date">([^<]+)<', row)),
            "size": _strip(_first(r'class="attachment-size">([^<]+)<', row)),
            "downloads": _strip(_first(r'class="attachment-downloads">([^<]+)<', row)),
        })
    return {"url": url, "referer": url, "title": title, "image": image, "updated": updated, "version": version, "options": options, "files": files, "source": "风灵月影", "origin": "fling_main"}


def detail(url: str) -> dict:
    if url.startswith("gcm://"):
        ident = urllib.parse.unquote(url[len("gcm://"):])
        item = _db_by_id().get(ident)
        if not item:
            raise RuntimeError("条目不存在")
        off = item["official_url"]
        if off.startswith(BASE + "/trainer/"):
            d = _fling_detail(off)
            d["url"] = url
            d["referer"] = off
            d["title"] = item["title"] or d["title"]
            d["source"] = item["source"]
            d["origin"] = item["origin"]
            d["author"] = item["author"]
            d["official_url"] = off
            d["repo"] = REPO
            d["updated"] = d.get("updated") or item["version"]
            return d
        return {
            "url": url,
            "title": item["title"],
            "image": "",
            "updated": item["version"],
            "version": "",
            "options": [],
            "files": [],
            "origin": item["origin"],
            "source": item["source"],
            "author": item["author"],
            "official_url": off,
            "repo": REPO,
            "note": NOTE_BY_ORIGIN.get(item["origin"], "该来源的修改器不在本站直接下载，可点「作者主页」前往下载。"),
        }
    if not url.startswith(BASE + "/trainer/"):
        raise RuntimeError("不支持的链接")
    return _fling_detail(url)


def _trainers_dir() -> Path:
    d = config.DATA_DIR / "trainers"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe_name(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "_", (name or "").strip()) or "trainer"
    return name[:120]


def download(url: str, name: str = "", referer: str = "") -> dict:
    if not (url.startswith(BASE + "/downloads/") or url.startswith(BASE + "/download-trainer.php")):
        raise RuntimeError("不支持的下载链接")
    headers = dict(HEADERS)
    if referer.startswith(BASE + "/"):
        headers["Referer"] = referer
    else:
        headers["Referer"] = BASE + "/"
    data = http_get(url, headers=headers, timeout=90, retries=1)
    if len(data) < 1024:
        raise RuntimeError("下载内容为空或被站点拦截，请点「打开网页」在浏览器里下载")
    ext = ".exe"
    if data[:2] == b"PK":
        ext = ".zip"
    elif data[:4] == b"Rar!":
        ext = ".rar"
    elif data[:6] == b"7z\xbc\xaf\x27\x1c":
        ext = ".7z"
    base = _safe_name(name)
    if not base.lower().endswith(ext):
        base += ext
    target = _trainers_dir() / base
    target.write_bytes(data)
    config.add_activity(f"下载修改器 {base}", "ok")
    return {"path": str(target), "name": base, "size": len(data)}


def _allowed_hosts() -> set:
    hosts = {"flingtrainer.com", "www.flingtrainer.com", "github.com", "www.github.com"}
    for it in db_items():
        off = it.get("official_url") or ""
        for part in re.split(r"[,\s]+", off):
            if part.startswith("http"):
                try:
                    hosts.add(urllib.parse.urlparse(part).hostname or "")
                except Exception:
                    pass
    hosts.discard("")
    return hosts


def open_url(url: str) -> dict:
    if not url.startswith("https://"):
        raise RuntimeError("不支持的链接")
    host = urllib.parse.urlparse(url).hostname or ""
    if host not in _allowed_hosts():
        raise RuntimeError("不支持的链接")
    webbrowser.open(url)
    return {"opened": url}


def _inside_trainers(path: str) -> Path:
    d = _trainers_dir().resolve()
    p = Path(path).resolve()
    if p.parent != d:
        raise RuntimeError("只能操作已下载的修改器文件")
    return p


def downloaded() -> list:
    d = _trainers_dir()
    out = []
    for p in d.iterdir():
        if not p.is_file():
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        out.append({
            "name": p.name,
            "path": str(p),
            "size": st.st_size,
            "mtime": int(st.st_mtime),
            "ext": p.suffix.lower().lstrip("."),
        })
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def run_file(path: str) -> dict:
    p = _inside_trainers(path)
    if not p.exists():
        raise RuntimeError("文件不存在")
    os.startfile(str(p))
    return {"opened": str(p)}


def delete_file(path: str) -> dict:
    p = _inside_trainers(path)
    if p.exists():
        p.unlink()
    return {"deleted": str(p)}


def open_folder() -> dict:
    d = _trainers_dir()
    try:
        os.startfile(str(d))
    except Exception:
        pass
    return {"path": str(d)}
