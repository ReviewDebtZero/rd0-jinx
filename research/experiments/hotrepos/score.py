"""Hot-repo benchmark, step 2: rebuild each query's full open queue at its creation time and score it.

Queue: every PR of the repo open when the query was opened (from the REST list, open now + updated since the
cut-off). Scoring is two-stage so 8k-PR queues stay within the API budget: stage 1 scores the whole queue
with the shipped weights on title/body/links only; stage 2 fetches files for the query and the top-K
stage-1 candidates (plus a few linked ones) and rescores them with code features. This is the Action's own
code path (Detector.order, action.SHORTLIST). `newest200` runs the same ranking on only the 200 most recent
open PRs, the v0.1.1 Action's default queue (v0.1.1 fetched files for all 200, so this is an approximation
there; which PRs are in the queue, the dominant effect, is exact)."""

import json
import os
import pathlib
import random
import socket
import sys
from datetime import datetime, timezone

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "prospective"))
sys.path.insert(0, os.path.join(H, "..", "..", "..", "packages", "rd0-jinx", "src"))
from gh import CALLS, get, pages
from phase_c_lib import PAT, T, is_agent
from rd0_jinx.action import SHORTLIST
from rd0_jinx.pr import PR
from rd0_jinx.scorer import Detector

D = H + "/"
CUT = datetime(2026, 4, 1, tzinfo=timezone.utc)
MAXQ, NNEG = 60, 25
CODE = ("file_jacc", "file_contain", "hunk_overlap", "line_contain")
socket.setdefaulttimeout(90)
det = Detector()
THR = det.threshold


def slug(repo):
    return repo.replace("/", "__")


def bot(login):
    return login.endswith("[bot]") or login.lower() in {
        "dependabot",
        "renovate",
        "github-actions",
        "mergify",
        "pytorchmergebot",
        "pytorchbot",
        "facebook-github-bot",
    }


def index(repo):
    """Compact metadata of every PR that was open at some point since the cut-off."""
    f = pathlib.Path(D + f"index_{slug(repo)}.json")
    if f.exists():
        return {d["number"]: d for d in json.loads(f.read_text())}
    keep = lambda d: {
        "number": d["number"],
        "title": d["title"],
        "body": d["body"],
        "user": {"login": d["user"]["login"]},
        "created_at": d["created_at"],
        "closed_at": d["closed_at"],
        "merged_at": d["merged_at"],
    }
    out = {d["number"]: keep(d) for d in pages(f"/repos/{repo}/pulls?state=open", 100000)}
    page = 1
    while True:
        b = get(f"/repos/{repo}/pulls?state=all&sort=updated&direction=desc&per_page=100&page={page}")
        if b is None:
            raise SystemExit(f"{repo}: listing page {page} failed; index not written")
        if not b:
            break
        for d in b:
            out.setdefault(d["number"], keep(d))
        page += 1
        if len(b) < 100 or T(b[-1]["updated_at"]) < CUT:
            break
    n_cut = sum(T(d["created_at"]) >= CUT for d in out.values())
    if not out or n_cut == 0:
        raise SystemExit(f"{repo}: empty index; not written")
    f.write_text(json.dumps(list(out.values())))
    print(repo, "index", len(out), "PRs,", n_cut, "created since cut-off", CALLS, flush=True)
    return out


def full(repo, d):
    fs = pages(f"/repos/{repo}/pulls/{d['number']}/files", 300)
    diff = "".join(f"diff --git a/{x['filename']} b/{x['filename']}\n{x.get('patch') or ''}\n" for x in fs)
    return PR.from_dict({**d, "diff": diff, "files": [x["filename"] for x in fs]})


def two_stage(repo, qd, items):
    """The shipped Action's ranking (Detector.order with the Action's loader and shortlist)."""
    by = {d["number"]: d for d in items}
    new = full(repo, qd)
    queue = [PR.from_dict(d) for d in items]
    order, sc, rows, _ = det.order(new, queue, load=lambda c: full(repo, by[c.number]), shortlist=SHORTLIST)
    link = [r["same_issue"] + r["mention_ref"] + 1e-3 * r["text_tfidf"] for r in rows]
    lorder = sorted(range(len(queue)), key=lambda i: -link[i])
    top = order[0]
    return {
        "nums": [d["number"] for d in items],
        "order": order,
        "lorder": lorder,
        "top1": items[top]["number"],
        "top1_score": sc[top],
        "link_haslink": rows[lorder[0]]["same_issue"] + rows[lorder[0]]["mention_ref"] > 0,
    }


DONE = {}


def evaluate(repo, qd, idx, dup=None):
    """Checkpointed in partial_<repo>.jsonl so a restart only redoes unfinished queries."""
    key = f"{qd['number']}:{dup}"
    f = pathlib.Path(D + f"partial_v2_{slug(repo)}.jsonl")
    if repo not in DONE:
        DONE[repo] = (
            {r["key"]: r["rec"] for r in map(json.loads, f.read_text().splitlines())} if f.exists() else {}
        )
    if key not in DONE[repo]:
        DONE[repo][key] = _evaluate(repo, qd, idx, dup)
        with f.open("a") as fh:
            fh.write(json.dumps({"key": key, "rec": DONE[repo][key]}) + "\n")
        print(repo, len(DONE[repo]), "queries", CALLS, flush=True)
    return DONE[repo][key]


def _evaluate(repo, qd, idx, dup=None):
    t = T(qd["created_at"])
    items = sorted(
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
    rec = {"query": qd["number"], "agent": is_agent(qd), "queue": len(items)}
    for name, its in (("full", items), ("newest200", items[:200])):
        if not its:
            rec[name] = None
            continue
        r = two_stage(repo, qd, its)
        out = {
            "top1": r["top1"],
            "top1_score": r["top1_score"],
            "warn": r["top1_score"] >= THR,
            "link_warn": bool(r["link_haslink"]),
        }
        if dup is not None:
            out["dup_in_queue"] = dup in r["nums"]
            if out["dup_in_queue"]:
                i = r["nums"].index(dup)
                out["rank"] = 1 + r["order"].index(i)
                out["link_rank"] = 1 + r["lorder"].index(i)
        rec[name] = out
    return rec


def main():
    if sys.argv[1] == "--index":
        for repo in sys.argv[2:]:
            index(repo)
        return
    for repo in sys.argv[1:]:
        out = pathlib.Path(D + f"results_{slug(repo)}.json")
        if out.exists():
            continue
        pairs = json.loads(pathlib.Path(D + f"pairs_{slug(repo)}.json").read_text())
        idx = index(repo)
        cand, why = (
            [],
            {"pairs": len(pairs), "missing": 0, "pre_cutoff": 0, "not_open": 0, "same_author": 0, "bot": 0},
        )
        for p in pairs:
            a, b = idx.get(p["closed"]), idx.get(p["kept"])
            if not a or not b:
                why["missing"] += 1
                continue
            q, d = (a, b) if a["created_at"] > b["created_at"] else (b, a)
            tq = T(q["created_at"])
            if tq < CUT:
                why["pre_cutoff"] += 1
                continue
            if d["closed_at"] and T(d["closed_at"]) <= tq:
                why["not_open"] += 1
                continue
            if bot(q["user"]["login"]) or bot(d["user"]["login"]):
                why["bot"] += 1
                continue
            if q["user"]["login"].lower() == d["user"]["login"].lower():
                why["same_author"] += 1
                continue
            cand.append((q, d["number"], p))
        why["cross_author"] = len(cand)
        rnd = random.Random(0)
        rnd.shuffle(cand)
        cand = cand[:MAXQ]
        pos = [{**evaluate(repo, q, idx, dn), "dup": dn, "phrase": p["phrase"]} for q, dn, p in cand]
        print(repo, "positives", len(pos), CALLS, flush=True)
        labelled = {p["closed"] for p in pairs} | {p["kept"] for p in pairs}
        pool = [
            d
            for d in idx.values()
            if d["merged_at"]
            and T(d["created_at"]) >= CUT
            and d["number"] not in labelled
            and not bot(d["user"]["login"])
            and not PAT.search(d["body"] or "")
        ]
        pool.sort(key=lambda d: d["number"])
        rnd.shuffle(pool)
        neg = []
        for d in pool:
            if len(neg) == NNEG:
                break
            if any(
                PAT.search(c.get("body") or "")
                for c in get(f"/repos/{repo}/issues/{d['number']}/comments?per_page=100") or []
            ):
                continue
            neg.append(evaluate(repo, d, idx))
        out.write_text(
            json.dumps({"repo": repo, "threshold": THR, "flow": why, "pos": pos, "neg": neg}, indent=0)
        )
        print(repo, "done", why, CALLS, flush=True)


if __name__ == "__main__":
    main()
