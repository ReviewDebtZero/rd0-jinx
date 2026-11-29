"""Hot-repo benchmark, step 3: per-repo and pooled table from results_*.json (openclaw reported separately).

Writes summary.json (all rates with Wilson 95% CIs) and prints a Markdown table."""

import glob
import json
import math
import pathlib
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
    for t in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
        flag = [bool(p[s] and p[s]["top1"] == p["dup"] and p[s]["top1_score"] >= t) for p in pos]
        fa = [bool(n[s] and n[s]["top1_score"] >= t) for n in neg]
        out.append({"t": t, "flag_dup": wilson(sum(flag), len(flag)), "warn_clean": wilson(sum(fa), len(fa))})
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
