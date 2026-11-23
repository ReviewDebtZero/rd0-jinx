"""Dry-run the shipped Action code path (rd0_jinx.action.run) on a repo's newest open PR: count API calls, time it, post nothing."""
import json
import os
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "packages", "rd0-jinx", "src"))
from rd0_jinx import action


class DryGitHub(action.GitHub):
    def __init__(self, *a):
        super().__init__(*a); self.n = 0; self.writes = 0
    def call(self, method, path, body=None):
        if method != "GET":
            self.writes += 1; return {}
        self.n += 1; return super().call(method, path, body)
tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=False).stdout.strip()
out = []
for repo in sys.argv[1:]:
    gh = DryGitHub(tok, repo)
    newest = gh.call("GET", "/pulls?state=open&sort=created&direction=desc&per_page=1")[0]
    gh.n = 0; t0 = time.perf_counter()
    body = action.run({"pull_request": newest}, gh, None, 200, 3)
    dt = time.perf_counter() - t0
    out.append({"repo": repo, "pr": newest["number"], "api_get_calls": gh.n, "would_comment": body is not None, "seconds": round(dt, 1)})
    print(out[-1], flush=True)
pathlib.Path(os.path.dirname(os.path.abspath(__file__)), "action_runtime_main.json").write_text(json.dumps(out, indent=1))
