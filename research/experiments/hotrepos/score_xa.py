"""Hot-repo benchmark, step 2b: rescore every query of results_*.json with `skip-same-author` on.

Same queue reconstruction and shipped two-stage ranking as score.py, but the query author's own open PRs are
left out of the queue (the Action's `skip-same-author: "true"`). Positives are cross-author pairs, so their
duplicate stays in the queue. Checkpointed in partial_xa_<repo>.jsonl; writes xa_<repo>.json."""

import json
import pathlib
import sys

from score import CUT, D, T, index, slug, two_stage  # noqa: F401


def rescore(repo, qd, idx, dup=None):
    t, me = T(qd["created_at"]), qd["user"]["login"].lower()
    items = sorted(
        (
            d
            for n, d in idx.items()
            if n != qd["number"]
            and d["user"]["login"].lower() != me
            and T(d["created_at"]) < t
            and (d["closed_at"] is None or T(d["closed_at"]) > t)
        ),
        key=lambda d: d["created_at"],
        reverse=True,
    )
    if not items:
        return None
    r = two_stage(repo, qd, items)
    out = {"top1": r["top1"], "top1_score": r["top1_score"], "link_warn": bool(r["link_haslink"])}
    if dup is not None and dup in r["nums"]:
        i = r["nums"].index(dup)
        out["rank"] = 1 + r["order"].index(i)
        out["link_rank"] = 1 + r["lorder"].index(i)
    return out


def main():
    for repo in sys.argv[1:]:
        res = json.loads(pathlib.Path(D + f"results_{slug(repo)}.json").read_text())
        out = pathlib.Path(D + f"xa_{slug(repo)}.json")
        if out.exists():
            continue
        idx = index(repo)
        f = pathlib.Path(D + f"partial_xa_{slug(repo)}.jsonl")
        done = {r["key"]: r["rec"] for r in map(json.loads, f.read_text().splitlines())} if f.exists() else {}
        rec = {"pos": [], "neg": []}
        for kind in ("pos", "neg"):
            for q in res[kind]:
                key = f"{q['query']}:{q.get('dup')}"
                if key not in done:
                    done[key] = rescore(repo, idx[q["query"]], idx, q.get("dup"))
                    with f.open("a") as fh:
                        fh.write(json.dumps({"key": key, "rec": done[key]}) + "\n")
                    print(repo, kind, len(done), flush=True)
                rec[kind].append({"query": q["query"], "dup": q.get("dup"), "full": done[key]})
        out.write_text(json.dumps({"repo": repo, **rec}, indent=0))
        print(repo, "done", flush=True)


if __name__ == "__main__":
    main()
