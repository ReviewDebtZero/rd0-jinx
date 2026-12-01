"""Figures for the tool paper: threshold trade-off on the benchmark and the post-cutoff run (experiments/prospective)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(H, "..", "..", "experiments")
RES, PROS, OUT = os.path.join(EXP, "results"), os.path.join(EXP, "prospective"), os.path.join(H, "..", "generated")
OK = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "red": "#D55E00", "purple": "#CC79A7", "sky": "#56B4E9", "grey": "#7F7F7F"}
plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"], "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
W = 3.3
LEX, LINKS = "Jinx lexical, LR", "Links only (same issue / #ref)"

# 1. Choosing a threshold: duplicates flagged vs false alarms on the benchmark, default threshold starred
oc, fa = pd.read_csv(os.path.join(RES, "operating_curve.csv")), pd.read_csv(os.path.join(RES, "false_alarms.csv")).set_index("method")
fig, ax = plt.subplots(figsize=(W, 1.9))
for m, lab, c, mk, lw in [(LEX, "Jinx (default)", OK["blue"], "o", 2.0), (LINKS, "Link rule", OK["green"], "x", 1.2),
                          ("contrib-guard/phoenix (bot, exact port)", "contrib-guard", OK["red"], "v", 1.0),
                          ("Simili-bot (bot, re-impl)", "Simili-bot", OK["orange"], "s", 1.0), ("PRSense (bot, re-impl)", "PRSense", OK["purple"], "D", 1.0)]:
    d = oc[oc.method == m].sort_values("FAR target")
    ax.plot(100 * d["FAR target"], 100 * d.iloc[:, 2], color=c, marker=mk, ms=3, lw=lw, label=lab)
ax.scatter(100 * fa.loc[LEX, "FAR"], 100 * fa.loc[LEX, "cross-author correct alerts"], marker="*", s=90, color=OK["blue"], edgecolor="black", lw=0.5, zorder=5,
           label="default threshold 0.5")
ax.set_xscale("log"); ax.set_xticks([1, 2, 5, 10, 20], ["1%", "2%", "5%", "10%", "20%"])
ax.set_xlabel("false alarms on PRs with no known duplicate"); ax.set_ylabel("cross-author duplicates\nflagged (%)")
ax.set_ylim(0, 92); ax.grid(alpha=0.3, lw=0.4)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3, columnspacing=0.8, handletextpad=0.3)
fig.savefig(os.path.join(OUT, "fig_tool_threshold.pdf")); plt.close(fig)

# 2. Post-cutoff run: where the labelled duplicate lands, benchmark vs. PRs opened after the training data
qf = os.path.join(PROS, "post_cutoff_queries.csv")
if os.path.exists(qf):
    q = pd.read_csv(qf)
    s = pd.read_csv(os.path.join(RES, "strategies_by_group.csv")); b = s[(s.group == "cross-author") & (s.method == LEX)].iloc[0]
    rows = [("AIDev benchmark\n(to Mar 2026, $n$=%d)" % b.n, [b["R@1"], 0.0, b["R@5"] - b["R@1"], 1 - b["R@5"]]),
            ("After training data\n(Apr-Oct 2026, $n$=%d)" % len(q),
             [(q["rank"] == 1).mean(), q.top1_other_named_duplicate.mean(), ((q["rank"] > 1) & (q["rank"] <= 5) & (q.top1_other_named_duplicate == 0)).mean(),
              ((q["rank"] > 5) & (q.top1_other_named_duplicate == 0)).mean()])]
    labs = ["labelled duplicate first", "first: another PR the new PR says it replaces", "labelled duplicate in top 2-5", "below top 5"]
    cols = [OK["blue"], OK["sky"], OK["orange"], OK["grey"]]
    fig, ax = plt.subplots(figsize=(W, 1.25))
    for i, (_name, v) in enumerate(rows):
        left = 0
        for x, c in zip(v, cols):
            ax.barh(i, 100 * x, left=left, color=c, height=0.6); left += 100 * x
    ax.set_yticks([0, 1], [r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("cross-author pairs (%)")
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in cols], labs, frameon=False, loc="upper center", bbox_to_anchor=(0.42, -0.45), ncol=2,
              columnspacing=0.8, handletextpad=0.3)
    fig.savefig(os.path.join(OUT, "fig_tool_postcutoff.pdf")); plt.close(fig)
print("tool figures written")
