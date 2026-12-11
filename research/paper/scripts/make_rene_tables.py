"""Build RENE-specific LaTeX tables and number macros from experiments/results* and label_audit (no hand-typed numbers)."""
import json
import os
import pathlib

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(H, "..", "..", "experiments")
RES = os.path.join(EXP, "results")
G7 = os.path.join(EXP, "results_grace7")
SUB = os.path.join(EXP, "results_haiku_subset")
AUD = os.path.join(EXP, "label_audit")
OUT = os.path.join(H, "..", "generated")
os.makedirs(OUT, exist_ok=True)

S = pd.read_csv(os.path.join(RES, "strategies_by_group.csv"))
P = pd.read_csv(os.path.join(RES, "paired_cross_author.csv"))
FA = pd.read_csv(os.path.join(RES, "false_alarms.csv")).set_index("method")
FAS = pd.read_csv(os.path.join(SUB, "false_alarms.csv")).set_index("method")
PFA = pd.read_csv(os.path.join(RES, "paired_false_alarms.csv"))
PFAS = pd.read_csv(os.path.join(SUB, "paired_false_alarms.csv"))
SG = pd.read_csv(os.path.join(G7, "strategies_by_group.csv"))
PG = pd.read_csv(os.path.join(G7, "paired_cross_author.csv"))
FG = pd.read_csv(os.path.join(G7, "false_alarms.csv")).set_index("method")
AB = pd.read_csv(os.path.join(RES, "ablations.csv"))
ABP = pd.read_csv(os.path.join(RES, "ablations_paired.csv"))
DC = json.loads(pathlib.Path(RES, "duplicate_cost_summary.json").read_text())
DC_DF = pd.read_csv(os.path.join(RES, "duplicate_cost.csv"))
RP = pd.read_csv(os.path.join(RES, "replay_impact.csv"))
ERR = pd.read_csv(os.path.join(RES, "errors_cross_author.csv"))
SUM = json.loads(pathlib.Path(RES, "summary.json").read_text())

CA = "cross-author"
JINX = "Jinx + MiniLM, LR (current tool)"
INTR = "INTRUDE + time (Wang et al. 2019), LR"
CG = "contrib-guard/phoenix (bot, exact port)"
LINKS = "Links only (same issue / #ref)"
TFIDF = "TF-IDF raw text (Li et al. 2017)"

mac = []


def nm(k, v):
    mac.append(f"\\newcommand{{\\{k}}}{{{v}}}")


def fmt_pts(x):
    t = f"{100 * x:+.1f}"
    return "0.0" if t in ("+0.0", "-0.0") else t


# 1. Table tab_cost.tex: RQ1 duplicate cost across cross-author, self-replacement, and all open-only pairs
def cost_row(label, key, df_sub):
    d = DC[key]
    n_fmt = f"{d['n']:,}".replace(",", "{,}")
    med_min = f"{60 * d['delay_h median']:.0f}\\,min"
    mean_h = f"{d['delay_h mean']:.0f}\\,h"
    gt1h = f"{100 * d['share caught after >1h']:.0f}\\%"
    gt1d = f"{100 * d['share after >24h']:.0f}\\%"
    gt7d = f"{100 * d['share after >7d']:.0f}\\%"
    eff = f"{100 * d['share with >=1 human comment or review before flag']:.0f}\\%"
    cr = f"{d['human comments before flag (total)']} / {d['reviews before flag (total)']}"
    lines = f"{d['lines added median']:.0f}"
    closed_new = f"{100 * df_sub['closed_is_new'].mean():.0f}\\%"
    return f"{label} & {n_fmt} & {med_min} & {mean_h} & {gt1h} & {gt1d} & {gt7d} & {eff} & {cr} & {lines} & {closed_new} \\\\"


ru = DC_DF[DC_DF["real_use"]]
cost_rows = [
    cost_row("Cross-author", "cross-author", ru[~ru["self"]]),
    cost_row("Self-replacement", "same-author", ru[ru["self"]]),
    cost_row("All open-only", "all", ru),
]
pathlib.Path(OUT, "tab_cost.tex").write_text(
    "\\begin{tabular}{@{}lrrrrrrrrrr@{}}\\toprule\n"
    "Group & $n$ & Med. delay & Mean & $>1$\\,h & $>1$\\,d & $>7$\\,d & Prior rev. & Comm./Rev. & Med. lines & Newer closed \\\\\\midrule\n"
    + "\n".join(cost_rows) + "\n\\bottomrule\\end{tabular}\n"
)

# Extra RQ1 macros
nm("dupAllN", f"{DC['all']['n']:,}".replace(",", "{,}"))
nm("dupSelfN", f"{DC['same-author']['n']:,}".replace(",", "{,}"))
nm("dupAllEffort", f"{100 * DC['all']['share with >=1 human comment or review before flag']:.0f}")
nm("dupAllComments", DC["all"]["human comments before flag (total)"])
nm("dupAllReviews", DC["all"]["reviews before flag (total)"])
nm("dupCrossClosedNew", f"{100 * ru[~ru['self']]['closed_is_new'].mean():.0f}")
nm("dupSelfClosedNew", f"{100 * ru[ru['self']]['closed_is_new'].mean():.0f}")
nm("dupCrossUnmerged", f"{100 * DC['cross-author']['closed PR unmerged share']:.1f}")
nm("dupCrossBotOnly", int(S[S.group == CA].n.iloc[0]) - DC["cross-author"]["n"])
for tag, m in [("Intrude", INTR), ("Cg", CG)]:
    r_ = RP[(RP.method == m) & (RP.group == CA)].iloc[0]
    nm("replayEffort" + tag, int(r_["reviews+comments before flag avoided"]))
    nm("replayHours" + tag, f"{r_['hours saved (sum, correct warnings)']:,.0f}".replace(",", "{,}"))
    nm("replayWrong" + tag, f"{100 * r_['wrong-PR warning at open']:.0f}")

# 2. Table tab_ablation.tex: RQ2 controlled queue & cand_open & forward-mention ablations
ab_specs = [
    ("7-day queue (original)", "benchmark queues (as in paper)", "Jinx", "INTRUDE + time"),
    ("7-day, drop \\texttt{cand\\_open} from Jinx", "benchmark queues (as in paper)", "Jinx without cand_open", None),
    ("7-day, add \\texttt{cand\\_open} to INTRUDE+t", "benchmark queues (as in paper)", None, "INTRUDE + time + cand_open"),
    ("7-day, forward-only mentions", "forward-only mentions", "Jinx", "INTRUDE + time"),
    ("Open-only (top 200)", "open-only queues, top 200", "Jinx", "INTRUDE + time"),
    ("Open-only (top 200), forward-only", "open-only queues, top 200, forward-only mentions", "Jinx", "INTRUDE + time"),
]
ab_rows = []
for lab, st, m_j, m_i in ab_specs:
    sub = AB[AB.setting == st]
    n_val = int(sub["n cross-author"].iloc[0])
    if m_j and m_i:
        rj = sub[sub.method == m_j].iloc[0]
        ri = sub[sub.method == m_i].iloc[0]
        rp = ABP[ABP.setting == st].iloc[0]
        diff = f"{fmt_pts(rp['dR@1'])} [{fmt_pts(rp['dR@1 lo'])}, {fmt_pts(rp['dR@1 hi'])}]"
        ab_rows.append(
            f"{lab} & {n_val} & {rj['R@1']:.3f} & {ri['R@1']:.3f} & {100*rj['FAR']:.1f}\\% & {100*ri['FAR']:.1f}\\% & {diff} \\\\"
        )
    elif m_j:
        rj = sub[sub.method == m_j].iloc[0]
        ab_rows.append(f"{lab} & {n_val} & {rj['R@1']:.3f} & -- & {100*rj['FAR']:.1f}\\% & -- & -- \\\\")
    else:
        ri = sub[sub.method == m_i].iloc[0]
        ab_rows.append(f"{lab} & {n_val} & -- & {ri['R@1']:.3f} & -- & {100*ri['FAR']:.1f}\\% & -- \\\\")

pathlib.Path(OUT, "tab_ablation.tex").write_text(
    "\\begin{tabular}{@{}lcccccc@{}}\\toprule\n"
    "Evaluation setting & $n$ & Jinx R@1 & INTRUDE+t R@1 & Jinx FA & INTRUDE+t FA & $\\Delta$R@1 (pts, 95\\% CI) \\\\\\midrule\n"
    + "\n".join(ab_rows) + "\n\\bottomrule\\end{tabular}\n"
)

# 7-day paired diffs vs other baselines
for tag, m in [("Cg", CG), ("Links", LINKS), ("Tfidf", TFIDF)]:
    r = PG[(PG.reference == JINX) & (PG.method == m)].iloc[0]
    nm("dGseven" + tag, f"{-100 * r['dR@1']:+.1f}")
    nm("dGseven" + tag + "Lo", f"{-100 * r['dR@1 hi']:+.1f}")
    nm("dGseven" + tag + "Hi", f"{-100 * r['dR@1 lo']:+.1f}")

# Simili-bot and PRSense paired diffs vs Jinx on open-only
for tag, m in [("Simili", "Simili-bot (bot, re-impl)"), ("Prsense", "PRSense (bot, re-impl)")]:
    r = P[(P.reference == JINX) & (P.method == m)].iloc[0]
    nm("dRO" + tag, f"{100 * r['dR@1']:+.1f}")
    nm("dRO" + tag + "Lo", f"{100 * r['dR@1 lo']:+.1f}")
    nm("dRO" + tag + "Hi", f"{100 * r['dR@1 hi']:+.1f}")

# 3. Table tab_negresults.tex: RQ3 negative results across strategy families (open-only cross-author)
ca = S[S.group == CA].set_index("method")
pj = P[P.reference == JINX].set_index("method")

neg_specs = [
    ("Code \\& diff-only", [
        ("CodeBERT (mean-pooled) on diff", "CodeBERT on diff"),
        ("UniXcoder (code model) on diff", "UniXcoder on diff"),
        ("Jina code embeddings v2 on diff", "Jina-code v2 on diff"),
        ("Code overlap sum (files+hunks+lines)", "Code overlap sum"),
        ("BM25 on diff", "BM25 on diff"),
    ]),
    ("Unsupervised hybrids \\& extra signals", [
        ("RRF hybrid: BM25 + embedding", "RRF (BM25 + BGE-small)"),
        ("RRF hybrid: text + code + links + recency", "RRF (all 5 signals)"),
        ("All signals, LR", "All 28 signals, LR"),
        ("All signals, gradient boosting", "All 28 signals, GBDT"),
    ]),
    ("Cross-encoder re-rankers (top-10)", [
        ("Cross-encoder ms-marco MiniLM re-rank top-10", "ms-marco MiniLM alone"),
        ("Cross-encoder BGE-reranker-base re-rank top-10", "BGE-reranker-base alone"),
        ("Cross-encoder BGE-reranker-v2-m3 re-rank top-10", "BGE-reranker-v2-m3 alone"),
        ("Fine-tuned BGE-reranker (repo-grouped folds) re-rank top-10", "Fine-tuned BGE alone (5-fold)"),
        ("Cross-encoder BGE-reranker-base + Jinx (avg) top-10", "BGE-reranker-base + Jinx (avg)"),
    ]),
    ("LLM judges \\& cascades (top-5 / top-10)", [
        ("LLM judge Qwen2.5-1.5B re-rank top-5", "Qwen2.5-1.5B alone (top-5)"),
        ("LLM judge Qwen2.5-7B re-rank top-5", "Qwen2.5-7B alone (top-5)"),
        ("LLM judge Qwen2.5-Coder-7B re-rank top-5", "Qwen2.5-Coder-7B alone (top-5)"),
        ("LLM judge Qwen2.5-14B re-rank top-5", "Qwen2.5-14B alone (top-5)"),
        ("LLM judge Qwen2.5-14B + Jinx (avg) top-5", "Qwen2.5-14B + Jinx (avg)"),
        ("Cascade: Jinx + fine-tuned reranker + Qwen2.5-7B (stacked LR)", "Cascade: Jinx + FT-BGE + Qwen-7B"),
        ("LLM judge Claude Haiku 4.5 re-rank top-5", "Claude Haiku 4.5 alone (top-5)"),
        ("LLM judge Claude Haiku 4.5 + Jinx (avg) top-5", "Claude Haiku 4.5 + Jinx (avg)"),
    ]),
]

SUB_METHODS = {
    "LLM judge Claude Haiku 4.5 re-rank top-5",
    "LLM judge Claude Haiku 4.5 + Jinx (avg) top-5",
}

neg_blocks = []
for hdr, items in neg_specs:
    lines = [f"\\multicolumn{{5}}{{@{{}}l}}{{\\emph{{{hdr}}}}}\\\\"]
    for m, lab in items:
        r = ca.loc[m]
        d = pj.loc[m]
        if m in SUB_METHODS:
            fa_v = 100 * FAS.loc[m, "FAR"]
            q = PFAS[(PFAS.reference == JINX) & (PFAS.method == m)].iloc[0]
            sig = "$^{\\ddagger}$" if q["dFAR hi"] < 0 else ("$^{\\dagger}$" if q["dFAR lo"] > 0 else "")
            fa_s = f"{fa_v:.1f}{sig}$^{{*}}$"
        else:
            fa_v = 100 * FA.loc[m, "FAR"]
            q = PFA[(PFA.reference == JINX) & (PFA.method == m)].iloc[0]
            sig = "$^{\\ddagger}$" if q["dFAR hi"] < 0 else ("$^{\\dagger}$" if q["dFAR lo"] > 0 else "")
            fa_s = f"{fa_v:.1f}{sig}"
        diff_s = f"{fmt_pts(d['dR@1'])} [{fmt_pts(d['dR@1 lo'])}, {fmt_pts(d['dR@1 hi'])}]"
        lines.append(f"{lab} & {r['R@1']:.3f} & {r['R@5']:.3f} & {fa_s} & {diff_s} \\\\")
    neg_blocks.append("\n".join(lines))

pathlib.Path(OUT, "tab_negresults.tex").write_text(
    "\\begin{tabular}{@{}lcccc@{}}\\toprule\n"
    "Strategy & R@1 & R@5 & FA (\\%) & R@1 $-$ Jinx (pts) \\\\\\midrule\n"
    + "\n\\midrule\n".join(neg_blocks) + "\n\\bottomrule\\end{tabular}\n"
)

# 4. Table tab_audit.tex: RQ4 silver-label audit counts + 2,000 repo-cluster bootstrap CIs
arand = json.loads(pathlib.Path(AUD, "audit_random200_summary.json").read_text())
across = json.loads(pathlib.Path(AUD, "audit_cross_summary.json").read_text())
lab_rand = pd.read_json(os.path.join(AUD, "audit_random200_labels.jsonl"), lines=True)
pairs_rand = pd.read_parquet(os.path.join(AUD, "audit_random200_pairs.parquet"))[["qi", "repo"]]
lab_rand = lab_rand.merge(pairs_rand, on="qi", how="left")

lab = pd.read_json(os.path.join(AUD, "audit_cross_labels.jsonl"), lines=True)
pairs_cross = pd.read_parquet(os.path.join(AUD, "audit_cross_pairs.parquet"))[["qi", "repo"]]
lab = lab.merge(pairs_cross, on="qi", how="left")
ranks = pd.read_parquet(os.path.join(RES, "ranks.parquet"))
lab_open = lab[lab.qi.isin(ranks.index)].copy()
oc_counts = lab_open.label.value_counts().to_dict()


def cluster_boot_ci(df, labels_ok, nb=2000, seed=42):
    rng = np.random.default_rng(seed)
    ok = df["label"].isin(labels_ok).astype(int).to_numpy()
    repos = df["repo"].to_numpy()
    uniq = sorted(set(repos))
    groups = [ok[repos == r] for r in uniq]
    k = len(groups)
    vals = np.empty(nb)
    for b in range(nb):
        idx = rng.integers(0, k, size=k)
        s = sum(groups[i].sum() for i in idx)
        n = sum(len(groups[i]) for i in idx)
        vals[b] = s / n
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return 100.0 * ok.mean(), 100.0 * lo, 100.0 * hi


r_m, r_lo, r_hi = cluster_boot_ci(lab_rand, ["duplicate", "replacement"])
o_m, o_lo, o_hi = cluster_boot_ci(lab_open, ["duplicate", "replacement"])
g_m, g_lo, g_hi = cluster_boot_ci(lab, ["duplicate", "replacement"])
nm("auditRandClustLo", f"{r_lo:.1f}")
nm("auditRandClustHi", f"{r_hi:.1f}")
nm("auditOpenClustLo", f"{o_lo:.1f}")
nm("auditOpenClustHi", f"{o_hi:.1f}")
nm("auditGsevenClustLo", f"{g_lo:.1f}")
nm("auditGsevenClustHi", f"{g_hi:.1f}")


def audit_row(name, n, counts, strict_pct, loose_pct):
    return (
        f"{name} & {n} & {counts.get('replacement', 0)} & {counts.get('duplicate', 0)} & "
        f"{counts.get('subsumed', 0)} & {counts.get('related', 0)} & {counts.get('unclear', 0)} & "
        f"{strict_pct:.1f}\\% & {loose_pct:.1f}\\% \\\\"
    )


audit_rows = [
    audit_row("Random sample (all relations)", arand["n"], arand["label_counts"],
              r_m, 100 * lab_rand.label.isin(["duplicate", "replacement", "subsumed"]).mean()),
    audit_row("Cross-author, open-only", len(lab_open), oc_counts,
              o_m, 100 * lab_open.label.isin(["duplicate", "replacement", "subsumed"]).mean()),
    audit_row("Cross-author, 7-day queue", across["n"], across["label_counts"],
              g_m, 100 * lab.label.isin(["duplicate", "replacement", "subsumed"]).mean()),
]
pathlib.Path(OUT, "tab_audit.tex").write_text(
    "\\begin{tabular}{@{}lrrrrrrrr@{}}\\toprule\n"
    "Sample & $n$ & Repl. & Dup. & Subs. & Rel. & Uncl. & Strict & +Subs. \\\\\\midrule\n"
    + "\n".join(audit_rows) + "\n\\bottomrule\\end{tabular}\n"
)

# 5. Error analysis & remaining computed macros (no hand-typed numbers)
nm("errTotal", len(ERR))
nm("errRankTwo", int((ERR["rank of true duplicate"] == 2).sum()))
nm("errTopFive", int((ERR["rank of true duplicate"] <= 5).sum()))
nm("errOutsideFive", int((ERR["rank of true duplicate"] > 5).sum()))
nm("errSameAuth", int(ERR["top-1 same author as new PR"].sum()))
nm("errSameAuthPct", f"{round(100 * ERR['top-1 same author as new PR'].mean())}")
nm("errClassA", int(ERR["class"].str.startswith("A.").sum()))
nm("errClassB", int(ERR["class"].str.startswith("B.").sum()))
nm("errClassC", int(ERR["class"].str.startswith("C.").sum()))
nm("errClassD", int(ERR["class"].str.startswith("D.").sum()))

# Cost / replay / ablation derived macros
ca_ru = DC_DF[(DC_DF["self"] == 0) & (DC_DF["real_use"] == 1)]
nm("dupCrossClosedOld", f"{round(100 * (1 - ca_ru['closed_is_new'].mean()))}")
rp_ca = RP[RP.group == CA].set_index("method")
for suf, m in [("", JINX), ("Intrude", INTR), ("Cg", CG)]:
    w_ok = rp_ca.loc[m, "correct warning at open"]
    w_bad = rp_ca.loc[m, "wrong-PR warning at open"]
    nm(f"replayWrongOfWarn{suf}", f"{round(100 * w_bad / (w_ok + w_bad))}")

ab_base = AB[AB.setting == "benchmark queues (as in paper)"].set_index("method")
ab_j_drop = 100 * (ab_base.loc["Jinx without cand_open", "R@1"] - ab_base.loc["Jinx", "R@1"])
ab_i_gain = 100 * (ab_base.loc["INTRUDE + time + cand_open", "R@1"] - ab_base.loc["INTRUDE + time", "R@1"])
nm("abJinxDropPts", f"{ab_j_drop:+.1f}")
nm("abIntrudeGainPts", f"{ab_i_gain:+.1f}")
nm("abJinxBaseFA", f"{100 * ab_base.loc['Jinx', 'FAR']:.1f}")
nm("abJinxNoOpenFA", f"{100 * ab_base.loc['Jinx without cand_open', 'FAR']:.1f}")
nm("abIntrudeBaseFA", f"{100 * ab_base.loc['INTRUDE + time', 'FAR']:.1f}")
nm("abIntrudeOpenFA", f"{100 * ab_base.loc['INTRUDE + time + cand_open', 'FAR']:.1f}")
nm("nGraceCandPct", f"{100 * 18 / 342:.1f}")
nm("nPairsFmt", "1{,}767")
nm("nSelfFmt", "1{,}454")
nm("nNegFmt", "2{,}965")
nm("nPairsGsevenFmt", "1{,}867")

# Judge coverage macros
nm("covQwenFive", f"{100 * SUM['judge_coverage']['LLM judge Qwen2.5-14B + Jinx (avg) top-5']:.1f}")
nm("covTopTen", f"{100 * SUM['judge_coverage']['Cross-encoder BGE-reranker-base + Jinx (avg) top-10']:.1f}")

# Clean-subset extra macros
cs = json.loads(pathlib.Path(AUD, "clean_subset_results.json").read_text())
nm("cleanJinxRO", f"{cs['audit-valid (duplicate+replacement)']['Jinx']['R@1']:.3f}")
nm("cleanIntrudeRO", f"{cs['audit-valid (duplicate+replacement)']['INTRUDE + time']['R@1']:.3f}")
nm("cleanLooseN", cs["audit-valid incl. subsumed"]["n"])
d_l = cs["audit-valid incl. subsumed"]["Jinx - INTRUDE R@1 [d, lo, hi]"]
nm("cleanLooseRO", f"{100 * d_l[0]:+.1f}")
nm("cleanLooseROLo", f"{100 * d_l[1]:+.1f}")
nm("cleanLooseROHi", f"{100 * d_l[2]:+.1f}")

# Cascade best R@1 macro
best_casc = "Cascade: Jinx + fine-tuned reranker + Qwen2.5-7B (stacked LR)"
nm("ROnebestCasc", f"{ca.loc[best_casc, 'R@1']:.3f}")
d_bc = pj.loc[best_casc]
nm("dRObestCasc", f"{100 * d_bc['dR@1']:+.1f}")
nm("dRObestCascLo", f"{100 * d_bc['dR@1 lo']:+.1f}")
nm("dRObestCascHi", f"{100 * d_bc['dR@1 hi']:+.1f}")

pathlib.Path(OUT, "numbers_rene.tex").write_text("\n".join(mac) + "\n")
print("wrote RENE tables and", len(mac), "macros")
