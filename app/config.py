import base64
import json
import os
import sys
import threading
import time
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
DATA_DIR = Path(os.environ.get("STEAMLUA_DATA") or (APP_DIR / "data"))
CACHE_DIR = DATA_DIR / "cache"
COVERS_DIR = DATA_DIR / "covers"
SETTINGS_FILE = DATA_DIR / "settings.json"
LIBRARY_FILE = DATA_DIR / "library.json"
ACTIVITY_FILE = DATA_DIR / "activity.json"

DEFAULT_SETTINGS = {
    "steamPath": "",
    "mirror": "direct",
    "autoRefreshKeys": True,
    "theme": "dark",
    "language": "zh",
    "bridgeEnabled": False,
    "disableSteamUpdate": False,
    "manifestHubKeyEnc": "",
    "manifestMonitor": False,
    "runInBackground": True,
    "keysUpdated": "",
    "keysCount": 0,
    "tokensCount": 0,
}

_lock = threading.RLock()


def ensure_dirs():
    for d in (DATA_DIR, CACHE_DIR, COVERS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def _dpapi(data: bytes, protect: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    in_blob = DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = DATA_BLOB()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    ok = fn(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob))
    if not ok:
        raise OSError("DPAPI call failed")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def protect_secret(text: str) -> str:
    if not text:
        return ""
    try:
        if sys.platform == "win32":
            return "dpapi:" + base64.b64encode(_dpapi(text.encode("utf-8"), True)).decode("ascii")
    except Exception:
        pass
    return "plain:" + base64.b64encode(text.encode("utf-8")).decode("ascii")


def unprotect_secret(blob: str) -> str:
    if not blob:
        return ""
    try:
        if blob.startswith("dpapi:"):
            raw = base64.b64decode(blob[6:])
            return _dpapi(raw, False).decode("utf-8", "replace")
        if blob.startswith("plain:"):
            return base64.b64decode(blob[6:]).decode("utf-8", "replace")
    except Exception:
        return ""
    return ""


def load_settings() -> dict:
    with _lock:
        ensure_dirs()
        data = dict(DEFAULT_SETTINGS)
        if SETTINGS_FILE.exists():
            try:
                data.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
            except Exception:
                pass
        return data


def save_settings(patch: dict) -> dict:
    with _lock:
        data = load_settings()
        data.update(patch or {})
        ensure_dirs()
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return data


def load_library() -> list:
    with _lock:
        if LIBRARY_FILE.exists():
            try:
                return json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return []


def save_library(ids: list):
    with _lock:
        ensure_dirs()
        LIBRARY_FILE.write_text(json.dumps(ids, ensure_ascii=False), encoding="utf-8")


def remember_app(appid: int):
    with _lock:
        ids = [int(x) for x in load_library() if str(x).isdigit()]
        ids = [x for x in ids if x != int(appid)]
        ids.insert(0, int(appid))
        save_library(ids[:40])


def load_activity() -> list:
    with _lock:
        if ACTIVITY_FILE.exists():
            try:
                return json.loads(ACTIVITY_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return []


def add_activity(text: str, kind: str = "info"):
    with _lock:
        items = load_activity()
        items.insert(0, {"id": int(time.time() * 1000), "time": time.strftime("%H:%M"), "text": text, "kind": kind})
        ensure_dirs()
        ACTIVITY_FILE.write_text(json.dumps(items[:80], ensure_ascii=False, indent=1), encoding="utf-8")
        return items[:80]
