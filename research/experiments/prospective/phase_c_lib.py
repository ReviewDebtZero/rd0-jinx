"""Phase C: rebuild each post-cutoff query's open-only queue from the GitHub API, score it with the shipped
Jinx weights (lexical default, the Action's code path for PR parsing), and score sampled no-duplicate PRs."""
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/home/ubuntu/panel/prospective"); sys.path.insert(0, "/home/ubuntu/repos/rd0-jinx/packages/rd0-jinx/src")
from gh import get, pages
from rd0_jinx.agents import guess_agent
from rd0_jinx.pr import PR
from rd0_jinx.scorer import Detector, explain

OUT = "/home/ubuntu/panel/prospective/"
CUT = datetime(2026, 4, 1, tzinfo=timezone.utc)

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
