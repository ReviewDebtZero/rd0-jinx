"""Phase A: search post-cutoff agent PRs with duplicate-like comments. Phase B: confirm pairs from comments."""
import json
import os
import pathlib
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "packages", "rd0-jinx", "src"))
from gh import CALLS, get

WIN = "2026-04-01..2026-10-31"
AGENTS = ["author:app/copilot-swe-agent", "author:app/devin-ai-integration", "author:app/google-labs-jules", "author:app/cursor", "author:app/claude", '"chatgpt.com/codex" in:body', '"Generated with Claude Code" in:body']
PHRASES = ["duplicate of", "superseded by", "in favor of", "replaced by", "same as"]
PAGES = int(sys.argv[1]) if len(sys.argv) > 1 else 3
items = {}
import glob

if len(sys.argv) > 2 and sys.argv[2] == "cached":
    for f in glob.glob("./cache/*.json"):
        r = json.loads(pathlib.Path(f).read_text())
        if isinstance(r, dict) and "items" in r:
            for it in r["items"]:
                if "pull_request" in it and it.get("state") == "closed":
                    repo = it["repository_url"].split("/repos/")[1]
                    items[(repo, it["number"])] = {"repo": repo, "number": it["number"], "comments": it["comments"]}
else:
    for a in AGENTS:
        for p in PHRASES:
            for pg in range(1, PAGES + 1):
                q = f'is:pr is:closed "{p}" in:comments {a} created:{WIN}'
                r = get("/search/issues?" + urllib.parse.urlencode({"q": q, "per_page": 100, "page": pg, "sort": "created", "order": "desc"}))
                its = (r or {}).get("items", [])
                for it in its:
                    repo = it["repository_url"].split("/repos/")[1]
                    items[(repo, it["number"])] = {"repo": repo, "number": it["number"], "comments": it["comments"]}
                if len(its) < 100: break
print("phase A candidates", len(items), CALLS, flush=True)
PAT = re.compile(r"(duplicate of|superseded by|in favou?r of|replaced by|same as)\s*:?\s+(?:PR\s*|pull request\s*)?(?:#(\d+)|https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+))", re.IGNORECASE)
pairs = {}
import random

keys = sorted(items); random.Random(7).shuffle(keys); keys = keys[:int(sys.argv[3]) if len(sys.argv) > 3 else len(keys)]
for n, (repo, num) in enumerate(keys):
    cm = get(f"/repos/{repo}/issues/{num}/comments?per_page=100") or []
    for c in cm:
        for m in PAT.finditer(c.get("body") or ""):
            other = int(m.group(2) or m.group(4)); orepo = m.group(3) or repo
            if orepo.lower() != repo.lower() or other == num: continue
            key = (repo, min(num, other), max(num, other))
            if key not in pairs:
                pairs[key] = {"repo": repo, "a": num, "b": other, "phrase": m.group(1).lower(), "commenter": c["user"]["login"], "comment_at": c["created_at"]}
            break
    if n % 200 == 0:
        print(n, len(pairs), CALLS, flush=True); pathlib.Path("./pairs_raw.json").write_text(json.dumps(list(pairs.values())))
pathlib.Path("./pairs_raw.json").write_text(json.dumps(list(pairs.values())))
print("phase B pairs", len(pairs), CALLS, flush=True)
