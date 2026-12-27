import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import config, server  # noqa: E402

APP_TITLE = "SteamLuaManager"


def _fix_streams():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _icon_path() -> str:
    for p in (config.RESOURCE_DIR / "app.ico", config.APP_DIR / "app.ico"):
        if p.exists():
            return str(p)
    return ""


def find_browser() -> str:
    candidates = [
        os.environ.get("STEAMLUA_BROWSER", ""),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    for name in ("msedge", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    return ""


def open_window(url: str, app_mode: bool = True):
    browser = find_browser()
    if app_mode and browser:
        profile = config.DATA_DIR / "webview"
        profile.mkdir(parents=True, exist_ok=True)
        args = [
            browser,
            f"--app={url}",
            "--window-size=1320,880",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=Translate",
        ]
        try:
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass
    webbrowser.open(url)


def run_desktop(url: str) -> bool:
    try:
        import webview
    except Exception:
        return False
    try:
        window = webview.create_window(
            APP_TITLE,
            url,
            width=1320,
            height=880,
            min_size=(1024, 700),
            background_color="#0d0b14",
        )
    except Exception:
        return False

    state = {"tray": None, "quitting": False}

    def show_window(*_args):
        try:
            window.show()
            window.restore()
        except Exception:
            pass

    def quit_app(*_args):
        state["quitting"] = True
        try:
            if state["tray"]:
                state["tray"].stop()
        except Exception:
            pass
        try:
            window.destroy()
        except Exception:
            pass

    def on_closing():
        if state["quitting"]:
            return True
        if not config.load_settings().get("runInBackground", True):
            return True
        try:
            window.hide()
        except Exception:
            return True
        return False

    window.events.closing += on_closing
    server.set_show_callback(show_window)

    def start_tray():
        try:
            import pystray
            from PIL import Image

            icon_file = _icon_path()
            if not icon_file:
                return
            image = Image.open(icon_file)
            menu = pystray.Menu(
                pystray.MenuItem("打开主界面", show_window, default=True),
                pystray.MenuItem("退出", quit_app),
            )
            tray = pystray.Icon("SteamLuaManager", image, APP_TITLE, menu)
            state["tray"] = tray
            tray.run()
        except Exception as e:  # noqa: BLE001
            try:
                (config.DATA_DIR / "tray.log").write_text(repr(e), encoding="utf-8")
            except Exception:
                pass

    threading.Thread(target=start_tray, daemon=True).start()
    try:
        webview.start(icon=_icon_path() or None)
    except Exception:
        return False
    state["quitting"] = True
    try:
        if state["tray"]:
            state["tray"].stop()
    except Exception:
        pass
    return True


def _already_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=1.5) as resp:
            return resp.status == 200 and "SteamLuaManager" in (resp.headers.get("Server") or "")
    except Exception:
        return False


def _signal_show(port: int) -> bool:
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/window/show", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8")).get("ok", False)
    except Exception:
        return False


def _open_ui(url: str, args, port: int):
    if args.browser:
        webbrowser.open(url)
        return False
    if not args.app_window and run_desktop(url):
        return True
    open_window(url, app_mode=True)
    return False


def main():
    _fix_streams()
    ap = argparse.ArgumentParser(description="SteamLuaManager (route B)")
    ap.add_argument("--port", type=int, default=server.DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true", help="只起服务，不打开窗口")
    ap.add_argument("--browser", action="store_true", help="用默认浏览器标签页打开")
    ap.add_argument("--app-window", action="store_true", help="用 Edge/Chrome 独立窗口打开（不使用原生窗口）")
    args = ap.parse_args()

    config.ensure_dirs()
    url = f"http://127.0.0.1:{args.port}/"
    if _already_running(args.port):
        print(f"SteamLuaManager 已在运行：{url}")
        if not args.no_browser:
            if not _signal_show(args.port):
                _open_ui(url, args, args.port)
        return

    httpd = server.serve(args.port)
    print(f"SteamLuaManager 已启动：{url}")
    print(f"数据目录：{config.DATA_DIR}")
    print("关闭窗口或按 Ctrl+C 退出")

    if args.no_browser:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n正在退出…")
        finally:
            httpd.server_close()
        return

    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        if args.browser:
            webbrowser.open(url)
            while True:
                time.sleep(1)
        elif not args.app_window and run_desktop(url):
            pass
        else:
            open_window(url, app_mode=True)
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在退出…")
    finally:
        try:
            httpd.shutdown()
        except Exception:
            pass
        httpd.server_close()


if __name__ == "__main__":
    main()
