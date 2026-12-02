import json
import pathlib
import sys

H = pathlib.Path(__file__).parent
sys.path.insert(0, str(H.parent / "prospective"))
sys.path.insert(0, str(H.parent.parent.parent / "packages" / "rd0-jinx" / "src"))
from rd0_jinx.pr import PR
from rd0_jinx.scorer import Detector, code_features, load_weights
from score import T, full, index, slug

REPOS = [p.name[len("results_"):-5] for p in sorted(H.glob("results_*.json"))]
GROUPS = {
    "text": {"text_tfidf", "title_tfidf"},
    "code": {"file_jacc", "file_contain", "hunk_overlap", "line_contain"},
    "links": {"same_issue", "mention_ref"},
    "context": {"same_author", "same_agent", "log_gap_hours", "cand_open"},
}
VARIANTS = {
    "full": None, "text only": ["text"], "links only": ["links"], "code only": ["code"],
    "text+code": ["text", "code"], "text+links": ["text", "links"],
    "no text": ["code", "links", "context"], "no links": ["text", "code", "context"],
}
BASE = load_weights("weights.json")


def vdet(groups):
    w = json.loads(json.dumps(BASE))
    if groups is not None:
        keep = set().union(*(GROUPS[g] for g in groups))
        w["coef"] = [c if n in keep else 0.0 for n, c in zip(w["features"], w["coef"])]
    return Detector(weights=w)


DETS = {n: vdet(g) for n, g in VARIANTS.items()}
K = 20


def order_variant(det, new, queue, rows, load):
    """Copy of Detector.order with precomputed rows and cached load(i)->code features."""
    scores = det.score_rows(rows)
    pick = sorted(range(len(queue)), key=lambda i: -scores[i])[:K]
    chosen = set(pick)
    linked = [i for i in range(len(queue)) if i not in chosen and rows[i]["same_issue"] + rows[i]["mention_ref"]]
    pick += linked[: max(1, K // 4)]
    for i in pick:
        rows[i].update(load(i))
    for i, s in zip(pick, det.score_rows([rows[i] for i in pick])):
        scores[i] = s
    loaded = set(pick)
    return sorted(range(len(queue)), key=lambda i: (i not in loaded, -scores[i])), scores


def run(repo):
    res = json.loads((H / f"results_{slug(repo)}.json").read_text())
    idx = index(repo)
    det0 = Detector()
    out = []
    for rec in res["pos"] + res["neg"]:
        qd = idx.get(rec["query"])
        if not qd:
            continue
        t = T(qd["created_at"])
        items = sorted((d for n, d in idx.items() if n != qd["number"] and T(d["created_at"]) < t and (d["closed_at"] is None or T(d["closed_at"]) > t)), key=lambda d: d["created_at"], reverse=True)
        by = {d["number"]: d for d in items}
        new = full(repo, qd)
        queue = [PR.from_dict(d) for d in items]
        rows0 = det0.featurize(new, queue)
        loaded_cache = {}

        def load(i, _by=by, _queue=queue, _new=new, _cache=loaded_cache):
            if i not in _cache:
                loaded_pr = full(repo, _by[_queue[i].number])
                _cache[i] = code_features(_new, loaded_pr)
            return _cache[i]

        dup = rec.get("dup")
        row = {"query": rec["query"], "pos": dup is not None, "dup": dup}
        for name, d in DETS.items():
            rows = [dict(r) for r in rows0]
            order, sc = order_variant(d, new, queue, rows, load)
            r = {"top1": items[order[0]]["number"], "score": sc[order[0]], "warn": sc[order[0]] >= d.threshold}
            if dup is not None and dup in by:
                i = next(j for j, d2 in enumerate(items) if d2["number"] == dup)
                r["rank"] = 1 + order.index(i)
            row[name] = r
        out.append(row)
        print(repo, len(out), flush=True)
    return out


if __name__ == "__main__":
    out_path = H / "ablate_signals_v2.json"
    allout = json.loads(out_path.read_text()) if out_path.exists() else {}
    for s in REPOS:
        if s in allout:
            continue
        allout[s] = run(s.replace("__", "/"))
        out_path.write_text(json.dumps(allout))
    print("DONE")
