import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import config, lua

PORT = 27361
_server = None
_thread = None
_state = {"running": False, "last": ""}


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(200, {"ok": True})

    def do_GET(self):
        if self.path.startswith("/api/health"):
            self._send(200, {"ok": True, "service": "steamlua-bridge"})
        else:
            self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/api/import"):
            self._send(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(length, 65536)) if length else b"{}"
            payload = json.loads(raw.decode("utf-8", "replace") or "{}")
            appid = payload.get("appid")
            if not appid:
                url = str(payload.get("url") or "")
                m = re.search(r"/app/(\d+)", url)
                appid = m.group(1) if m else None
            if not appid or not str(appid).isdigit():
                self._send(400, {"ok": False, "error": "缺少 appid 或无法从链接解析"})
                return
            result = lua.generate(int(appid))
            _state["last"] = f"{result['name']} ({appid})"
            self._send(200, {"ok": True, "appid": int(appid), "path": result["path"], "name": result["name"]})
        except Exception as e:  # noqa: BLE001
            self._send(500, {"ok": False, "error": str(e)})


def start() -> dict:
    global _server, _thread
    if _server:
        return state()
    _server = ThreadingHTTPServer(("127.0.0.1", PORT), _Handler)
    _thread = threading.Thread(target=_server.serve_forever, daemon=True)
    _thread.start()
    _state["running"] = True
    config.save_settings({"bridgeEnabled": True})
    config.add_activity("启动商店页桥接 127.0.0.1:27361", "ok")
    return state()


def stop() -> dict:
    global _server
    if _server:
        try:
            _server.shutdown()
            _server.server_close()
        except Exception:
            pass
        _server = None
    _state["running"] = False
    config.save_settings({"bridgeEnabled": False})
    return state()


def state() -> dict:
    return {"enabled": bool(config.load_settings().get("bridgeEnabled")), "running": _state["running"], "port": PORT, "last": _state["last"]}
