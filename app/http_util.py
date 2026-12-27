import json
import time
import urllib.error
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


class HttpError(Exception):
    def __init__(self, status: int, url: str, body: bytes = b""):
        super().__init__(f"HTTP {status} for {url}")
        self.status = status
        self.url = url
        self.body = body


def http_get(url: str, headers: dict | None = None, timeout: float = 30, retries: int = 1) -> bytes:
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = HttpError(e.code, url, e.read() if e.fp else b"")
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:  # noqa: BLE001
            last = e
        if attempt < retries:
            time.sleep(0.8 + attempt * 0.6)
    raise last if isinstance(last, Exception) else HttpError(0, url)


def http_json(url: str, headers: dict | None = None, timeout: float = 30, retries: int = 1):
    raw = http_get(url, headers=headers, timeout=timeout, retries=retries)
    return json.loads(raw.decode("utf-8", "replace"))


def mirror_urls(url: str, mirror: str = "direct") -> list:
    mirrors = []
    if mirror and mirror != "direct":
        mirrors.append(f"https://{mirror}/{url}")
    mirrors.append(url)
    if mirror != "gh-proxy.com":
        mirrors.append(f"https://gh-proxy.com/{url}")
    if mirror != "gh-proxy.org":
        mirrors.append(f"https://gh-proxy.org/{url}")
    seen, out = set(), []
    for m in mirrors:
        if m not in seen:
            seen.add(m)
            out.append(m)
    return out
