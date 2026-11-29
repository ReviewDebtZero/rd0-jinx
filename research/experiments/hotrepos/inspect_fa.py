"""Hot-repo benchmark: list Jinx's warnings on clean (silver-negative) PRs with the top candidate's signals."""

import json
import pathlib
import sys

import score
from rd0_jinx.pr import PR

for repo in sys.argv[1:]:
    r = json.loads(pathlib.Path(score.D + f"results_{score.slug(repo)}.json").read_text())
    idx = score.index(repo)
    for n in r["neg"]:
        if not (n["full"] and n["full"]["warn"]):
            continue
        qd = idx[n["query"]]
        t = score.T(qd["created_at"])
        items = sorted(
            (
                d
                for k, d in idx.items()
                if k != qd["number"]
                and score.T(d["created_at"]) < t
                and (d["closed_at"] is None or score.T(d["closed_at"]) > t)
            ),
            key=lambda d: d["created_at"],
            reverse=True,
        )
        by = {d["number"]: d for d in items}
        new = score.full(repo, qd)
        order, sc, rows, q = score.det.order(
            new,
            [PR.from_dict(d) for d in items],
            load=lambda c, repo=repo, by=by: score.full(repo, by[c.number]),
            shortlist=score.SHORTLIST,
        )
        i = order[0]
        c = by[q[i].number]
        sig = {k: round(v, 2) for k, v in rows[i].items() if v}
        same = qd["user"]["login"] == c["user"]["login"]
        print(
            f"{repo}#{qd['number']} -> #{c['number']} score {sc[i]:.2f} same_author={same}\n  new: {qd['title'][:90]}\n  cand: {c['title'][:90]}\n  {sig}"
        )
