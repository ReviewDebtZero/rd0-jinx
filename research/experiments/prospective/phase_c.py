"""Phase C: rebuild each post-cutoff query's open-only queue from the GitHub API, score it with the shipped
Jinx weights (lexical default, the Action's code path for PR parsing), and score sampled no-duplicate PRs."""
import json
import os
import pathlib
import random
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "packages", "rd0-jinx", "src"))
from gh import CALLS, get, pages
from rd0_jinx.agents import guess_agent
from rd0_jinx.pr import PR
from rd0_jinx.scorer import Detector, explain

OUT = os.path.dirname(os.path.abspath(__file__)) + "/"
CUT = datetime(2026, 4, 1, tzinfo=timezone.utc)
NEG_PER_REPO, NEG_MAX, CORE_BUDGET = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
PAT = re.compile(r"(duplicate of|superseded by|in favou?r of|replaced by|same as)\s*:?\s+(?:PR\s*|pull request\s*)?(?:#\d+|https://github\.com/[\w.-]+/[\w.-]+/pull/\d+)", re.IGNORECASE)
T = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
def is_agent(d): return bool(guess_agent((d.get("user") or {}).get("login", ""), d.get("body") or "")) or (d.get("user") or {}).get("login", "").lower() == "copilot"
def files_of(repo, n): return pages(f"/repos/{repo}/pulls/{n}/files", 300)
def to_pr(repo, d):
    fs = files_of(repo, d["number"])
    diff = "".join(f"diff --git a/{f['filename']} b/{f['filename']}\n{f.get('patch') or ''}\n" for f in fs)
    return PR.from_dict({**d, "diff": diff, "files": [f["filename"] for f in fs]})
REPO_PRS = {}
def repo_prs(repo, since):
    """All PRs of a repo created after `since`, newest first, from the REST list (cached per repo)."""
    if repo not in REPO_PRS:
        out, page = [], 1
        while page <= 40:
            b = get(f"/repos/{repo}/pulls?state=all&sort=created&direction=desc&per_page=100&page={page}")
            if not b: break
            out.extend(b); page += 1
            if len(b) < 100 or T(b[-1]["created_at"]) < since: break
        REPO_PRS[repo] = out
    return REPO_PRS[repo]
def queue_at(repo, t, exclude):
    """PRs open at time t (created before t, not closed by t), 200 most recent, like the Action's open-PR list."""
    got = [d for d in repo_prs(repo, CUT - timedelta(days=180)) if T(d["created_at"]) < t and (d["closed_at"] is None or T(d["closed_at"]) > t) and d["number"] != exclude]
    return sorted(got, key=lambda d: d["created_at"], reverse=True)[:200]
det = Detector(); thr = det.threshold
def score(repo, qd, dup_number=None):
    qitems = queue_at(repo, T(qd["created_at"]), qd["number"])
    if not qitems: return {"queue": 0}
    new = to_pr(repo, qd); queue = [to_pr(repo, d) for d in qitems]
    rows = det.featurize(new, queue); sc = det.score_rows(rows)
    order = sorted(range(len(queue)), key=lambda i: -sc[i])
    link = [r["same_issue"] + r["mention_ref"] + 1e-3 * r["text_tfidf"] for r in rows]
    lorder = sorted(range(len(queue)), key=lambda i: -link[i])
    top = order[0]; rec = {"queue": len(queue), "top1": queue[top].number, "top1_score": sc[top], "link_top1": queue[lorder[0]].number,
                           "link_top1_haslink": rows[lorder[0]]["same_issue"] + rows[lorder[0]]["mention_ref"] > 0,
                           "top1_feats": rows[top], "top1_reasons": explain(new, queue[top], rows[top])}
    if dup_number is not None:
        nums = [q.number for q in queue]; rec["dup_in_queue"] = dup_number in nums
        if rec["dup_in_queue"]:
            i = nums.index(dup_number); rec["rank"] = 1 + order.index(i); rec["link_rank"] = 1 + lorder.index(i); rec["dup_score"] = sc[i]
    return rec
pairs = json.loads(pathlib.Path(OUT + "pairs_raw.json").read_text()); res = []; repos = {}
LABELLED = {(p["repo"], n) for p in pairs for n in (p["a"], p["b"])}  # PRs in any labelled pair are never negatives
for k, p in enumerate(pairs):
    if CALLS["core"] > CORE_BUDGET: print("budget hit", flush=True); break
    a, b = get(f"/repos/{p['repo']}/pulls/{p['a']}"), get(f"/repos/{p['repo']}/pulls/{p['b']}")
    if not a or not b or not (is_agent(a) and is_agent(b)): continue
    q, d = (a, b) if a["created_at"] > b["created_at"] else (b, a)
    if T(q["created_at"]) < CUT: continue
    if not (d["closed_at"] is None or T(d["closed_at"]) > T(q["created_at"])): continue  # duplicate must be open when the query opens
    cross = q["user"]["login"] != d["user"]["login"]
    repos.setdefault(p["repo"], 0); repos[p["repo"]] += 1
    if not cross: res.append({**p, "query": q["number"], "dup": d["number"], "cross": False}); continue
    r = score(p["repo"], q, d["number"])
    res.append({**p, "query": q["number"], "dup": d["number"], "cross": True, "q_created": q["created_at"], **r})
    print("pair", k, p["repo"], q["number"], d["number"], {x: r.get(x) for x in ("queue", "rank", "link_rank", "dup_score")}, CALLS, flush=True)
pathlib.Path(OUT + "pos.json").write_text(json.dumps(res, default=str))
rnd = random.Random(7); neg = []
for repo in sorted(repos, key=lambda r: -repos[r]):
    if len(neg) >= NEG_MAX or CALLS["core"] > CORE_BUDGET: break
    r = {"items": [d for d in REPO_PRS.get(repo, []) if d.get("merged_at") and T(d["created_at"]) >= CUT]}
    cands = [it for it in (r or {}).get("items", []) if is_agent(it)]; rnd.shuffle(cands); took = 0
    for it in cands:
        if took >= NEG_PER_REPO or len(neg) >= NEG_MAX: break
        if (repo, it["number"]) in LABELLED: continue
        cm = get(f"/repos/{repo}/issues/{it['number']}/comments?per_page=100") or []
        if any(PAT.search(c.get("body") or "") for c in cm) or PAT.search(it.get("body") or ""): continue
        s = score(repo, it); took += 1
        neg.append({"repo": repo, "query": it["number"], "q_created": it["created_at"], **s})
        print("neg", repo, it["number"], s.get("queue"), round(s.get("top1_score", 0), 3), CALLS, flush=True)
pathlib.Path(OUT + "neg.json").write_text(json.dumps(neg, default=str))
print("done", len(res), len(neg), CALLS, flush=True)
