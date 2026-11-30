"""Hot-repo benchmark, step 2d: `jinx precheck --no-diff` with only a task name and its issue.

The `before` mode of score_precheck.py uses the PR's final title and description, which a developer does not
have before coding. Here the new PR is reduced to its title (standing in for the task name) and the issues
it closes (`Fixes #N`), with no description and no code. Offline: uses only index_<repo>.json.
Writes pt_<repo>.json with the same rows as pc_<repo>.json under the key `task`."""

import json
import pathlib
import sys

from score import D, det, index, slug
from score_precheck import queue_at


def rescore(qd, idx, dup):
    from rd0_jinx.pr import PR

    items = queue_at(idx, qd)
    if not items:
        return None
    queue = [PR.from_dict(d) for d in items]
    issues = sorted(PR.from_dict(qd).linked_issues)
    new = PR.from_dict({**qd, "body": " ".join(f"Fixes #{i}" for i in issues)})
    order, sc, rows, _ = det.order(new, queue, load=None, shortlist=0)
    link = [r["same_issue"] + r["mention_ref"] + 1e-3 * r["text_tfidf"] for r in rows]
    lorder = sorted(range(len(queue)), key=lambda i: -link[i])
    out = {"top1": items[order[0]]["number"], "top1_score": sc[order[0]]}
    nums = [d["number"] for d in items]
    if dup is not None and dup in nums:
        i = nums.index(dup)
        out["rank"] = 1 + order.index(i)
        out["link_rank"] = 1 + lorder.index(i)
    return out


def main():
    for repo in sys.argv[1:]:
        res = json.loads(pathlib.Path(D + f"results_{slug(repo)}.json").read_text())
        idx = index(repo)
        rec = {
            kind: [
                {
                    "query": q["query"],
                    "dup": q.get("dup"),
                    "task": rescore(idx[q["query"]], idx, q.get("dup")),
                }
                for q in res[kind]
            ]
            for kind in ("pos", "neg")
        }
        pathlib.Path(D + f"pt_{slug(repo)}.json").write_text(json.dumps({"repo": repo, **rec}, indent=0))
        print(repo, "done", flush=True)


if __name__ == "__main__":
    main()
