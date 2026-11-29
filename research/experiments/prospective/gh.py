"""Cached, rate-limit-aware GitHub REST reader (read-only)."""
import hashlib
import json
import os
import pathlib
import subprocess
import time
import urllib.error
import urllib.request


def _tok(fresh=False):
    env = None if fresh else os.environ.get("GH_TOKEN")
    return env or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=False).stdout.strip()
TOKEN = [_tok()]; CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"); os.makedirs(CACHE, exist_ok=True)
CALLS = {"core": 0, "search": 0}
_last_search = [0.0]
def get(path, cache=True):
    url = path if path.startswith("http") else "https://api.github.com" + path
    key = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if cache and os.path.exists(key):
        return json.loads(pathlib.Path(key).read_text())
    kind = "search" if "/search/" in url else "core"
    for attempt in range(8):
        if kind == "search":
            dt = time.time() - _last_search[0]
            if dt < 6.0: time.sleep(6.0 - dt)
            _last_search[0] = time.time()
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN[0]}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                CALLS[kind] += 1
                data = json.loads(r.read() or b"null")
                if cache: pathlib.Path(key).write_text(json.dumps(data))
                return data
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                ra = e.headers.get("retry-after"); reset = int(e.headers.get("x-ratelimit-reset", time.time() + 60)); rem = int(e.headers.get("x-ratelimit-remaining", "0") or 0); wait = int(ra) + 1 if ra else (60 if rem > 0 else max(5, reset - time.time() + 2))
                print(f"rate limited ({kind}), sleeping {wait:.0f}s", flush=True); time.sleep(min(wait, 900)); continue
            if e.code == 401:
                if attempt == 7: raise SystemExit(f"401 after token refresh: {url[:90]}") from e
                print("401, refreshing token", flush=True); TOKEN[0] = _tok(fresh=True); time.sleep(2 * (attempt + 1)); continue
            if e.code in (404, 410, 422, 451):
                if cache: pathlib.Path(key).write_text(json.dumps(None))
                return None
            print('http', e.code, url[:90], flush=True); time.sleep(5 * (attempt + 1))
        except Exception as ex:
            print('err', type(ex).__name__, str(ex)[:80], url[:90], flush=True); time.sleep(5 * (attempt + 1))
    return None
def pages(path, limit=300):
    out, page = [], 1
    while len(out) < limit:
        sep = "&" if "?" in path else "?"
        b = get(f"{path}{sep}per_page=100&page={page}")
        if not b: break
        out.extend(b); page += 1
        if len(b) < 100: break
    return out[:limit]
