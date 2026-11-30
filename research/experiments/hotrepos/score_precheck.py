"""Hot-repo benchmark, step 2c: `jinx precheck` modes on every query of results_*.json.

Same queue (every PR open when the query was created) and shipped weights as score.py, but the new PR is
reduced to what exists before it is opened:
  after  - after coding: the branch diff and a one-line title (the commit subject); no PR description, so
           no links unless the title has them. Two-stage ranking with the Action's shortlist.
  before - before coding: the task text (title and description, with its issue links) and no code; no
           files are fetched for anyone (shortlist 0).
Checkpointed in partial_pc_<repo>.jsonl; writes pc_<repo>.json."""

import json
import pathlib
import sys

from score import SHORTLIST, D, T, det, full, index, slug


def queue_at(idx, qd):
    t = T(qd["created_at"])
    return sorted(
        (
            d
            for n, d in idx.items()
            if n != qd["number"]
            and T(d["created_at"]) < t
            and (d["closed_at"] is None or T(d["closed_at"]) > t)
        ),
        key=lambda d: d["created_at"],
        reverse=True,
    )


def rescore(repo, qd, idx, dup, mode):
    from rd0_jinx.pr import PR

    items = queue_at(idx, qd)
    if not items:
        return None
    by = {d["number"]: d for d in items}
    queue = [PR.from_dict(d) for d in items]
    if mode == "after":
        new = full(repo, qd)
        new.body = ""
        new.linked_issues = PR.from_dict({"number": qd["number"], "title": qd["title"]}).linked_issues
        order, sc, rows, _ = det.order(
            new, queue, load=lambda c: full(repo, by[c.number]), shortlist=SHORTLIST
        )
    else:
        new = PR.from_dict(qd)
        order, sc, rows, _ = det.order(new, queue, load=None, shortlist=0)
    link = [r["same_issue"] + r["mention_ref"] + 1e-3 * r["text_tfidf"] for r in rows]
    lorder = sorted(range(len(queue)), key=lambda i: -link[i])
    out = {"top1": items[order[0]]["number"], "top1_score": sc[order[0]]}
    if dup is not None and dup in by:
        i = [d["number"] for d in items].index(dup)
        out["rank"] = 1 + order.index(i)
        out["link_rank"] = 1 + lorder.index(i)
    return out


def main():
    for repo in sys.argv[1:]:
        res = json.loads(pathlib.Path(D + f"results_{slug(repo)}.json").read_text())
        out = pathlib.Path(D + f"pc_{slug(repo)}.json")
        if out.exists():
            continue
        idx = index(repo)
        f = pathlib.Path(D + f"partial_pc_{slug(repo)}.jsonl")
        done = {r["key"]: r["rec"] for r in map(json.loads, f.read_text().splitlines())} if f.exists() else {}
        rec = {"pos": [], "neg": []}
        for kind in ("pos", "neg"):
            for q in res[kind]:
                row = {"query": q["query"], "dup": q.get("dup")}
                for mode in ("after", "before"):
                    key = f"{mode}:{q['query']}:{q.get('dup')}"
                    if key not in done:
                        done[key] = rescore(repo, idx[q["query"]], idx, q.get("dup"), mode)
                        with f.open("a") as fh:
                            fh.write(json.dumps({"key": key, "rec": done[key]}) + "\n")
                    row[mode] = done[key]
                print(repo, kind, len(done), flush=True)
                rec[kind].append(row)
        out.write_text(json.dumps({"repo": repo, **rec}, indent=0))
        print(repo, "done", flush=True)


if __name__ == "__main__":
    main()
