import json
import threading
import time
from pathlib import Path

from . import config
from .http_util import http_get

KEYS_URL = "https://api.993499094.xyz/depotkeys.json"
TOKENS_URL = "https://api.993499094.xyz/appaccesstokens.json"
TTL = 24 * 3600

_lock = threading.RLock()
_mem = {"keys": None, "tokens": None, "mtime": 0.0}


def _v1() -> Path:
    d = config.CACHE_DIR / "v1"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _last_update_file() -> Path:
    return _v1() / ".lastupdate"


def _fmt_ago(ts: float) -> str:
    if not ts:
        return "从未更新"
    delta = max(0, time.time() - ts)
    if delta < 60:
        return "刚刚"
    if delta < 3600:
        return f"{int(delta // 60)} 分钟前"
    if delta < 86400:
        return f"{int(delta // 3600)} 小时前"
    return f"{int(delta // 86400)} 天前"


def _load_mem():
    with _lock:
        if _mem["keys"] is not None:
            return
        kp = _v1() / "depotkeys.json"
        tp = _v1() / "appaccesstokens.json"
        try:
            _mem["keys"] = json.loads(kp.read_text(encoding="utf-8")) if kp.exists() else {}
        except Exception:
            _mem["keys"] = {}
        try:
            _mem["tokens"] = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else {}
        except Exception:
            _mem["tokens"] = {}
        try:
            _mem["mtime"] = _last_update_file().stat().st_mtime if _last_update_file().exists() else 0.0
        except Exception:
            _mem["mtime"] = 0.0


def keys() -> dict:
    _load_mem()
    return _mem["keys"] or {}


def tokens() -> dict:
    _load_mem()
    return _mem["tokens"] or {}


def stats() -> dict:
    _load_mem()
    return {
        "keysCount": len(_mem["keys"] or {}),
        "tokensCount": len(_mem["tokens"] or {}),
        "updated": _fmt_ago(_mem["mtime"]),
        "updatedTs": _mem["mtime"],
        "stale": (time.time() - _mem["mtime"]) > TTL if _mem["mtime"] else True,
    }


def refresh(force: bool = False) -> dict:
    with _lock:
        ensure = _v1()
        kp = ensure / "depotkeys.json"
        tp = ensure / "appaccesstokens.json"
        fresh = kp.exists() and tp.exists() and (time.time() - _last_update_file().stat().st_mtime < TTL if _last_update_file().exists() else False)
        if fresh and not force:
            return stats()
        kdata = http_get(KEYS_URL, timeout=180, retries=1)
        tdata = http_get(TOKENS_URL, timeout=90, retries=1)
        kp.write_bytes(kdata)
        tp.write_bytes(tdata)
        _last_update_file().write_text(str(int(time.time())), encoding="utf-8")
        _mem["keys"] = json.loads(kdata.decode("utf-8", "replace"))
        _mem["tokens"] = json.loads(tdata.decode("utf-8", "replace"))
        _mem["mtime"] = time.time()
        st = stats()
        config.save_settings({"keysUpdated": st["updated"], "keysCount": st["keysCount"], "tokensCount": st["tokensCount"]})
        return st


def ensure_fresh():
    try:
        if not config.load_settings().get("autoRefreshKeys", True):
            return
        st = stats()
        if st["stale"]:
            refresh(force=False)
    except Exception:
        pass
