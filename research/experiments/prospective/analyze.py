"""Summarise the post-cutoff run: recall/flag rate on cross-author pairs, false alarms on no-duplicate PRs,
link-rule comparison, and a faithfulness check of the reasons shown with each warning."""
import json
import math
import os
import pathlib
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "packages", "rd0-jinx", "src"))
from rd0_jinx.scorer import Detector

D = os.path.dirname(os.path.abspath(__file__)) + "/"
pos = [p for p in json.loads(pathlib.Path(D + "pos.json").read_text()) if p.get("cross") and p.get("queue")]
neg = [n for n in json.loads(pathlib.Path(D + "neg.json").read_text()) if n.get("queue")]
det = Detector(); thr = det.threshold; w = det.w
def boot(vals, groups, nb=2000, seed=7):
    rnd = random.Random(seed); g = sorted(set(groups)); by = {k: [v for v, gg in zip(vals, groups) if gg == k] for k in g}; st = []
    for _ in range(nb):
        s = [x for k in (rnd.choice(g) for _ in g) for x in by[k]]; st.append(sum(s) / len(s))
    st.sort(); return st[int(0.025 * nb)], st[int(0.975 * nb)]
inq = [p for p in pos if p.get("dup_in_queue")]
r1 = [float(p["rank"] == 1) for p in inq]; fl = [float(p["rank"] == 1 and p["dup_score"] >= thr) for p in inq]
lr1 = [float(p["link_rank"] == 1) for p in inq]
# multi-duplicate queries: a new PR often says it replaces several open PRs, but the comment label names only one.
# Count top-1 as another duplicate if the new PR's own text names it next to a replace/supersede/consolidate word,
# or the top-1 PR was closed unmerged with a comment that points to the new PR.
sys.path.insert(0, D)
from gh import get  # noqa: E402

KW = re.compile(r"supersed|replac|consolidat|combin|into one|in favou?r|duplicate|merge[sd]? .* into|folds?|rolls? up", re.IGNORECASE)
def other_dup(x):
    if x["rank"] == 1 or not x["top1_feats"].get("mention_ref"): return False
    q = get(f"/repos/{x['repo']}/pulls/{x['query']}") or {}
    for line in re.split(r"[\n.;]", f"{q.get('title') or ''}\n{q.get('body') or ''}"):
        if re.search(rf"#{x['top1']}\b|/pull/{x['top1']}\b", line) and KW.search(line): return True
    t = get(f"/repos/{x['repo']}/pulls/{x['top1']}") or {}
    cm = get(f"/repos/{x['repo']}/issues/{x['top1']}/comments?per_page=100") or []
    return t.get("state") == "closed" and not t.get("merged_at") and any(re.search(rf"#{x['query']}\b|/pull/{x['query']}\b", c.get("body") or "") for c in cm)
od = [float(x["rank"] == 1 or other_dup(x)) for x in inq]
fa = [float(n["top1_score"] >= thr) for n in neg]
lfa = [float(bool(n["link_top1_haslink"])) for n in neg]
out = {"n_cross_noqueue": sum(1 for p in json.loads(pathlib.Path(D + "pos.json").read_text()) if p.get("cross") and not p.get("queue")), "n_cross": len(inq), "n_cross_capped": len(pos) - len(inq), "n_repos_pos": len({p["repo"] for p in inq}), "n_neg": len(neg), "n_repos_neg": len({n["repo"] for n in neg}),
       "R1": sum(r1) / len(r1), "R1_ci": boot(r1, [p["repo"] for p in inq]), "flagged": sum(fl) / len(fl), "flagged_ci": boot(fl, [p["repo"] for p in inq]),
       "R1_any": sum(od) / len(od), "R1_any_ci": boot(od, [p["repo"] for p in inq]), "n_other_dup": int(sum(od) - sum(r1)), "R5": sum(p["rank"] <= 5 for p in inq) / len(inq), "link_R1": sum(lr1) / len(lr1), "link_R1_ci": boot(lr1, [p["repo"] for p in inq]),
       "FAR": sum(fa) / len(fa), "FAR_ci": boot(fa, [n["repo"] for n in neg]), "n_fa": int(sum(fa)), "link_warn_rate_neg": sum(lfa) / len(lfa),
       "median_queue_pos": sorted(p["queue"] for p in inq)[len(inq) // 2], "median_queue_neg": sorted(n["queue"] for n in neg)[len(neg) // 2]}
# faithfulness: does each listed reason correspond to a feature that raised the score, and does the warning survive without them?
MAP = {"links to the other": ["mention_ref"], "same linked issue": ["same_issue"], "changed files": ["file_jacc", "file_contain"], "line ranges overlap": ["hunk_overlap"],
       "added lines are identical": ["line_contain"], "similar title/description": ["text_tfidf", "title_tfidf"], "same author": ["same_author"]}
names, coef, mean, scale = w["features"], w["coef"], w["mean"], w["scale"]
def contrib(f): return {n: c * (f.get(n, 0.0) - m) / s for n, c, m, s in zip(names, coef, mean, scale)}
def score(f): z = w["intercept"] + sum(contrib(f).values()); return 1 / (1 + math.exp(-max(-30, min(30, z))))
warn = [x for x in pos + neg if x.get("top1_score", 0) >= thr and x.get("top1_feats")]
listed = pos_listed = top_listed = survive = 0
for x in warn:
    f, rs = x["top1_feats"], x["top1_reasons"]; c = contrib(f); used = set()
    for r in rs:
        feats = next((v for k, v in MAP.items() if k in r), [])
        if not feats: continue
        listed += 1; used |= set(feats); pos_listed += sum(c[n] for n in feats) > 0
    top = max(c, key=c.get); top_listed += top in used
    g = dict(f); [g.__setitem__(n, mean[names.index(n)]) for n in used]
    survive += score(g) >= thr
out.update({"n_warnings": len(warn), "reasons_listed": listed, "reasons_raising_score": pos_listed, "warnings_top_feature_listed": top_listed, "warnings_surviving_without_listed": survive})
import csv

with open(D + "post_cutoff_queries.csv", "w", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["repo", "query", "labelled_duplicate", "queue", "rank", "link_rank", "top1", "top1_other_named_duplicate", "dup_score"])
    for x, o in zip(inq, od): wr.writerow([x["repo"], x["query"], x["dup"], x["queue"], x["rank"], x["link_rank"], x["top1"], int(o and x["rank"] != 1), round(x["dup_score"], 4)])
with open(D + "post_cutoff_negatives.csv", "w", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["repo", "query", "queue", "top1", "top1_score", "warned"])
    for n in neg: wr.writerow([n["repo"], n["query"], n["queue"], n["top1"], round(n["top1_score"], 4), int(n["top1_score"] >= thr)])
pathlib.Path(D + "summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
