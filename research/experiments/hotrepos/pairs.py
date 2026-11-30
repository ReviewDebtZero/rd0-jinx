"""Hot-repo benchmark, step 1: for each repository, find PRs closed unmerged after 2026-04-01 whose comments
name another PR of the same repository as the one they duplicate or are superseded by. Bot comments are skipped."""

import json
import os
import pathlib
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prospective"))
from gh import CALLS, get

D = os.path.dirname(os.path.abspath(__file__)) + "/"
WIN = "2026-04-01..2026-11-28"
PHRASES = ["duplicate of", "superseded by", "in favor of", "replaced by", "same as"]
PAT = re.compile(
    r"(duplicate of|superseded by|in favou?r of|replaced by|same as)\s*:?\s+(?:PR\s*|pull request\s*)?(?:#(\d+)|https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+))",
    re.IGNORECASE,
)


def bot(login):
    return login.endswith("[bot]") or login.lower() in {
        "dependabot",
        "renovate",
        "github-actions",
        "mergify",
        "pytorchmergebot",
        "pytorchbot",
        "facebook-github-bot",
        "copilot",
    }


repos = sys.argv[1:]
for repo in repos:
    out = pathlib.Path(D + f"pairs_{repo.replace('/', '__')}.json")
    if out.exists():
        continue
    cands = set()
    for p in PHRASES:
        for pg in range(1, 11):
            q = f'repo:{repo} is:pr is:closed is:unmerged "{p}" in:comments created:{WIN}'
            r = get(
                "/search/issues?"
                + urllib.parse.urlencode(
                    {"q": q, "per_page": 100, "page": pg, "sort": "created", "order": "desc"}
                )
            )
            its = (r or {}).get("items", [])
            cands |= {it["number"] for it in its}
            if len(its) < 100:
                break
    print(repo, "candidates", len(cands), CALLS, flush=True)
    pairs = {}
    for num in sorted(cands):
        for c in get(f"/repos/{repo}/issues/{num}/comments?per_page=100") or []:
            if bot(c["user"]["login"]):
                continue
            m = PAT.search(c.get("body") or "")
            if not m:
                continue
            other = int(m.group(2) or m.group(4))
            orepo = m.group(3) or repo
            if orepo.lower() != repo.lower() or other == num:
                continue
            key = (min(num, other), max(num, other))
            pairs.setdefault(
                key,
                {
                    "repo": repo,
                    "closed": num,
                    "kept": other,
                    "phrase": m.group(1).lower(),
                    "commenter": c["user"]["login"],
                    "comment_at": c["created_at"],
                },
            )
            break
    out.write_text(json.dumps(list(pairs.values()), indent=0))
    print(repo, "pairs", len(pairs), CALLS, flush=True)
