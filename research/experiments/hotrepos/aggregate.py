"""Hot-repo benchmark, step 3: per-repo and pooled table from results_*.json (openclaw reported separately).

Writes summary.json (all rates with Wilson 95% CIs) and prints a Markdown table."""

import glob
import json
import math
import pathlib
import random
import statistics as st

H = pathlib.Path(__file__).parent


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return {"k": k, "n": n, "rate": p, "lo": max(0.0, c - h), "hi": min(1.0, c + h)}


# PR authors needed for the same-author split; index_*.json (not committed) is the source when present.
AUTHORS_FILE = H / "authors.json"
AUTHORS = json.loads(AUTHORS_FILE.read_text()) if AUTHORS_FILE.exists() else {}
AUTHOR = {}


def author(repo, n):
    if repo not in AUTHOR:
        f = H / f"index_{repo.replace('/', '__')}.json"
        if f.exists():
            AUTHOR[repo] = {d["number"]: d["user"]["login"].lower() for d in json.loads(f.read_text())}
        else:
            AUTHOR[repo] = {int(k): v for k, v in AUTHORS.get(repo, {}).items()}
    a = AUTHOR[repo].get(n)
    AUTHORS.setdefault(repo, {})[str(n)] = a
    return a


def sweep(pos, neg, s="full"):
    out = []
    for t in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
        flag = [bool(p[s] and p[s]["top1"] == p["dup"] and p[s]["top1_score"] >= t) for p in pos]
        fa = [bool(n[s] and n[s]["top1_score"] >= t) for n in neg]
        out.append({"t": t, "flag_dup": wilson(sum(flag), len(flag)), "warn_clean": wilson(sum(fa), len(fa))})
    return out


def paired_r1(R, B=2000):
    """Jinx minus link rule, whole-queue R@1; pairs resampled within each repository (seed 0)."""
    rnd = random.Random(0)
    hit = lambda p, key: bool(p["full"] and p["full"].get(key) == 1)
    groups = [[(hit(p, "rank"), hit(p, "link_rank")) for p in r["pos"]] for r in R]
    groups = [g for g in groups if g]
    n = sum(map(len, groups))
    d = sum(a - b for g in groups for a, b in g) / n
    boot = sorted(sum(a - b for g in groups for a, b in (rnd.choice(g) for _ in g)) / n for _ in range(B))
    return {"diff": d, "lo": boot[int(0.025 * B)], "hi": boot[int(0.975 * B) - 1], "n": n}


def xa_summary(R, thr):
    """skip-same-author on (score_xa.py): the query author's own open PRs are left out of the queue."""
    X = [
        json.loads(f.read_text()) for r in R if (f := H / f"xa_{r['repo'].replace('/', '__')}.json").exists()
    ]
    if len(X) != len(R):
        return None
    pos = [p for x in X for p in x["pos"]]
    neg = [n for x in X for n in x["neg"]]
    fr = lambda xs: wilson(sum(xs := [bool(x) for x in xs]), len(xs))
    return {
        "jinx_r1_full": fr(p["full"] and p["full"].get("rank") == 1 for p in pos),
        "jinx_r5_full": fr(p["full"] and (p["full"].get("rank") or 99) <= 5 for p in pos),
        "link_r1_full": fr(p["full"] and p["full"].get("link_rank") == 1 for p in pos),
        "jinx_warn_dup_full": fr(
            p["full"] and p["full"].get("rank") == 1 and p["full"]["top1_score"] >= thr for p in pos
        ),
        "jinx_warn_neg_full": fr(n["full"] and n["full"]["top1_score"] >= thr for n in neg),
        "link_warn_neg_full": fr(n["full"] and n["full"]["link_warn"] for n in neg),
        "sweep_full": [
            {
                "t": t,
                "flag_dup": fr(
                    p["full"] and p["full"].get("rank") == 1 and p["full"]["top1_score"] >= t for p in pos
                ),
                "warn_clean": fr(n["full"] and n["full"]["top1_score"] >= t for n in neg),
            }
            for t in (0.1, 0.2, 0.3, 0.4, 0.5)
        ],
    }


def pc_summary(R, thr):
    """`jinx precheck` modes (score_precheck.py): after coding (diff + title) and before coding (task text)."""
    X = [
        json.loads(f.read_text()) for r in R if (f := H / f"pc_{r['repo'].replace('/', '__')}.json").exists()
    ]
    if len(X) != len(R):
        return None
    pos = [p for x in X for p in x["pos"]]
    neg = [n for x in X for n in x["neg"]]
    fr = lambda xs: wilson(sum(xs := [bool(x) for x in xs]), len(xs))
    for x, r in zip(X, R):
        f = H / f"pt_{r['repo'].replace('/', '__')}.json"
        if f.exists():
            t = json.loads(f.read_text())
            for kind in ("pos", "neg"):
                for row, tr in zip(x[kind], t[kind]):
                    assert row["query"] == tr["query"]
                    row["task"] = tr["task"]
    out = {}
    modes = ("after", "before", "task") if all("task" in p for p in pos) else ("after", "before")
    for m in modes:
        out[m] = {
            "jinx_r1": fr(p[m] and p[m].get("rank") == 1 for p in pos),
            "jinx_r5": fr(p[m] and (p[m].get("rank") or 99) <= 5 for p in pos),
            "link_r1": fr(p[m] and p[m].get("link_rank") == 1 for p in pos),
            "sweep": [
                {
                    "t": t,
                    "flag_dup": fr(p[m] and p[m].get("rank") == 1 and p[m]["top1_score"] >= t for p in pos),
                    "warn_clean": fr(n[m] and n[m]["top1_score"] >= t for n in neg),
                }
                for t in (0.1, 0.2, 0.3, 0.4, 0.5)
            ],
        }
    return out


def summary(R):
    pos = [p for r in R for p in r["pos"]]
    neg = [n for r in R for n in r["neg"]]
    neg_cross = [
        bool(
            n["full"]
            and n["full"]["warn"]
            and author(r["repo"], n["full"]["top1"]) != author(r["repo"], n["query"])
        )
        for r in R
        for n in r["neg"]
    ]

    def frac(xs):
        xs = [bool(x) for x in xs]
        return wilson(sum(xs), len(xs))

    def ranked(s, k, key="rank"):
        return frac(p[s] and p[s].get(key) and p[s][key] <= k for p in pos)

    def warned(s):
        return frac(p[s] and p[s]["top1"] == p["dup"] and p[s]["warn"] for p in pos)

    q = sorted(p["queue"] for p in pos)
    return {
        "cross_author_pairs": sum(r["flow"]["cross_author"] for r in R),
        "flow": {k: sum(r["flow"][k] for r in R) for k in R[0]["flow"]},
        "pos": len(pos),
        "neg": len(neg),
        "agent_queries": sum(p["agent"] for p in pos),
        "queue_q": [q[int(f * (len(q) - 1))] for f in (0.25, 0.5, 0.75)] if q else None,
        "queue_median": st.median(q) if q else None,
        "dup_in_newest200": frac(p["newest200"] and p["newest200"]["dup_in_queue"] for p in pos),
        "jinx_r1_full": ranked("full", 1),
        "jinx_r5_full": ranked("full", 5),
        "jinx_in_shortlist_full": ranked("full", 20),
        "link_r1_full": ranked("full", 1, "link_rank"),
        "link_r5_full": ranked("full", 5, "link_rank"),
        "jinx_r1_newest200": ranked("newest200", 1),
        "jinx_r5_newest200": ranked("newest200", 5),
        "link_r1_newest200": ranked("newest200", 1, "link_rank"),
        "jinx_warn_dup_full": warned("full"),
        "jinx_warn_dup_newest200": warned("newest200"),
        "jinx_warn_neg_full": frac(n["full"] and n["full"]["warn"] for n in neg),
        "jinx_warn_neg_newest200": frac(n["newest200"] and n["newest200"]["warn"] for n in neg),
        "jinx_warn_neg_full_cross_author": wilson(sum(neg_cross), len(neg_cross)),
        "sweep_full": sweep(pos, neg),
        "link_warn_neg_full": frac(n["full"] and n["full"]["link_warn"] for n in neg),
        "jinx_minus_link_r1_full": paired_r1(R),
        "skip_same_author": xa_summary(R, R[0]["threshold"]),
        "precheck": pc_summary(R, R[0]["threshold"]),
    }


res = {
    r["repo"]: r
    for r in (json.loads(pathlib.Path(f).read_text()) for f in sorted(glob.glob(str(H / "results_*.json"))))
}
main = {k: r for k, r in res.items() if k != "openclaw/openclaw"}
out = {k: summary([r]) for k, r in res.items()}
if len(main) > 1:
    out["pooled"] = summary(list(main.values()))
(H / "summary.json").write_text(json.dumps(out, indent=1))
AUTHORS_FILE.write_text(json.dumps(AUTHORS, indent=1, sort_keys=True))

COLS = [
    ("pairs", lambda s: f"{s['pos']}/{s['cross_author_pairs']}"),
    ("median queue", lambda s: f"{s['queue_median']:,.0f}"),
    ("dup in newest 200", lambda s: s["dup_in_newest200"]),
    ("Jinx R@1 v0.1.1 (newest 200)", lambda s: s["jinx_r1_newest200"]),
    ("Jinx R@1 full queue", lambda s: s["jinx_r1_full"]),
    ("Jinx R@5 full queue", lambda s: s["jinx_r5_full"]),
    ("link R@1 full queue", lambda s: s["link_r1_full"]),
    ("Jinx warns on dup", lambda s: s["jinx_warn_dup_full"]),
    ("clean PRs", lambda s: s["neg"]),
    ("Jinx warns on clean", lambda s: s["jinx_warn_neg_full"]),
    ("... other author", lambda s: s["jinx_warn_neg_full_cross_author"]),
    ("link warns on clean", lambda s: s["link_warn_neg_full"]),
]


def fmt(v):
    return f"{v['rate']:.2f}" if isinstance(v, dict) else ("-" if v is None else str(v))


order = [k for k in out if k not in ("pooled", "openclaw/openclaw")] + [
    k for k in ("pooled", "openclaw/openclaw") if k in out
]
print("| repo | " + " | ".join(c for c, _ in COLS) + " |\n|---|" + "---:|" * len(COLS))
for k in order:
    print(f"| {k} | " + " | ".join(fmt(f(out[k])) for _, f in COLS) + " |")

print("\npooled threshold sweep (full queue): t, flagged dup, warns on clean")
for x in out.get("pooled", next(iter(out.values())))["sweep_full"]:
    print(x["t"], fmt(x["flag_dup"]), fmt(x["warn_clean"]))
