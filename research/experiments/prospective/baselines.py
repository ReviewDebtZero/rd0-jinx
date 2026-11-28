"""Post-cutoff baselines at matched recall: contrib-guard (exact port of its TF-IDF matcher) and the link rule vs Jinx."""
import json
import sys

sys.path.insert(0, "."); sys.path.insert(0, "/home/ubuntu/repos/rd0-jinx/packages/rd0-jinx/src")
import math
import pathlib
import re
from collections import Counter

import phase_c_lib as L
from rd0_jinx.scorer import Detector

NONALNUM = re.compile(r"[^a-z0-9\s]")
def tok(t): return [w for w in re.split(r"\s+", NONALNUM.sub(" ", t.lower())) if len(w) > 2]
def phoenix(new_text, cand_texts):
    docs = [tok(t) for t in [new_text] + cand_texts]; n = len(docs); df = Counter(w for d in docs for w in set(d))
    idf = {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}; vecs = []
    for d in docs:
        tf = Counter(d); Ln = len(d) or 1; vecs.append({w: v / Ln * idf.get(w, 1) for w, v in tf.items()})
    q = vecs[0]; qn = math.sqrt(sum(v * v for v in q.values())); out = []
    for v in vecs[1:]:
        vn = math.sqrt(sum(x * x for x in v.values())); out.append(0.0 if not qn or not vn else sum(x * v.get(k, 0.0) for k, x in q.items()) / (qn * vn))
    return out
det = Detector()
def run(x, dup=None):
    qd = L.get(f"/repos/{x['repo']}/pulls/{x['query']}")
    items = L.queue_at(x["repo"], L.T(qd["created_at"]), qd["number"])
    new = L.to_pr(x["repo"], qd); queue = [L.to_pr(x["repo"], d) for d in items]
    rows = det.featurize(new, queue); js = det.score_rows(rows)
    link = [r["same_issue"] + r["mention_ref"] + 1e-3 * r["text_tfidf"] for r in rows]
    cg = phoenix(f"{new.title} {new.body}", [f"{c.title} {c.body}" for c in queue])
    nums = [c.number for c in queue]; o = {}
    for name, s in [("jinx", js), ("link", link), ("cg", cg)]:
        i = max(range(len(s)), key=lambda k: s[k]); o[name] = {"top": s[i], "hit": dup is not None and nums[i] == dup}
    return o
pos = [x for x in json.loads(pathlib.Path("pos.json").read_text()) if x.get("cross") and x.get("dup_in_queue")]
LABELLED = {(p["repo"], n) for p in json.loads(pathlib.Path("pairs_raw.json").read_text()) for n in (p["a"], p["b"])}
neg = [x for x in json.loads(pathlib.Path("neg.json").read_text()) if x.get("queue") and (x["repo"], x["query"]) not in LABELLED]
P = [run(x, x["dup"]) for x in pos]; N = [run(x) for x in neg]
out = {}
target = sum(p["jinx"]["hit"] and p["jinx"]["top"] >= det.threshold for p in P)  # Jinx's flagged count at its default threshold
for m in ["jinx", "link", "cg"]:
    out[m + "_R1"] = sum(p[m]["hit"] for p in P) / len(P)
    hits = sorted((p[m]["top"] for p in P if p[m]["hit"]), reverse=True)
    thr = hits[target - 1] if len(hits) >= target else min(hits)  # lowest threshold that flags as many duplicates as Jinx
    out[m + "_flagged"] = sum(p[m]["hit"] and p[m]["top"] >= thr for p in P) / len(P)
    out[m + "_FAR_matched"] = sum(n[m]["top"] >= thr for n in N) / len(N)
out["matched_flagged_n"] = target
pathlib.Path("baselines_matched.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
