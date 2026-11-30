"""Extra number macros and figures for the papers (from experiments/results and experiments/label_audit)."""
import json
import os
import pathlib

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(H, "..", "..", "experiments")
RES = os.path.join(EXP, "results")
OUT = os.path.join(H, "..", "generated")
S = pd.read_csv(os.path.join(RES, "strategies_by_group.csv"))
SUM = json.loads(pathlib.Path(os.path.join(RES, "summary.json")).read_text())
CA = "cross-author"
JINX, INTR = "Jinx + MiniLM, LR (current tool)", "INTRUDE + time (Wang et al. 2019), LR"
mac = []


def nm(k, v):
    mac.append(f"\\newcommand{{\\{k}}}{{{v}}}")


def r1(group, method, col="R@1"):
    r = S[(S.group == group) & (S.method == method)]
    assert len(r) == 1, (group, method)
    return f"{float(r[col].iloc[0]):.3f}"


def find(sub):
    m = [x for x in S.method.unique() if sub in x]
    assert len(m) == 1, (sub, m)
    return m[0]


nm("kendallTau", f"{SUM['kendall_tau random-pair AUC vs live-queue cross-author R@1'][0]:.2f}")
PL = json.loads(pathlib.Path(os.path.join(RES, "package_latency.json")).read_text())  # end-to-end, installed package, 4 CPU threads
nm("latJinx", f"{PL['lexical']['median_ms']:.0f}"); nm("latJinxPninety", f"{PL['lexical']['p90_ms']:.0f}")
nm("latMini", f"{PL['minilm']['median_ms'] / 1000:.1f}"); nm("latMiniPninety", f"{PL['minilm']['p90_ms'] / 1000:.1f}")
nm("latQueries", PL["queries"])
for k, sub in [("ROneqwenSevenAvg", "LLM judge Qwen2.5-7B + Jinx (avg) top-5"), ("ROneqwenFourteenAvg", "LLM judge Qwen2.5-14B + Jinx (avg) top-5"),
               ("ROnehaikuOnly", "LLM judge Claude Haiku 4.5 re-rank top-5"), ("ROnecascade", "Cascade: Jinx + BGE-reranker + Qwen2.5-7B (stacked LR)"),
               ("ROneminilm", "MiniLM template-stripped"), ("ROnebgeSmall", "BGE-small template-stripped"), ("ROnebgeDiff", "BGE-small on diff"),
               ("ROnetfidfStripped", "TF-IDF template-stripped"), ("ROnetfidfRaw", "TF-IDF raw text (Li et al. 2017)"),
               ("ROnecodesum", "Code overlap sum (files+hunks+lines)"), ("ROnejinxLex", "Jinx lexical, LR")]:
    nm(k, r1(CA, find(sub)))
for tag, g in [("ClassD", "cross-author, class D. no shared files (intent-level)"), ("ClassC", "cross-author, class C. same files, different code"),
               ("NoLink", "cross-author, no link at all (no #ref, no shared issue)"), ("SameCode", "cross-author, same code, different description"),
               ("CrossAgent", "cross-author, cross-agent")]:
    nm("ROnejinx" + tag, r1(g, JINX)); nm("ROneintrude" + tag, r1(g, INTR))
    if tag != "CrossAgent":
        nm("n" + tag, int(S[S.group == g].n.iloc[0]))
g_sc = "same code, different description (code twin, text TF-IDF < 0.3)"
nm("ROnejinxSameCodeAll", r1(g_sc, JINX)); nm("ROneintrudeSameCodeAll", r1(g_sc, INTR)); nm("nSameCodeAll", int(S[S.group == g_sc].n.iloc[0]))
nm("ROnehaikuClassD", r1("cross-author, class D. no shared files (intent-level)", find("LLM judge Claude Haiku 4.5 + Jinx (avg) top-5")))
for tag, f in [("Rand", "audit_random200_summary.json"), ("Cross", "audit_cross_summary.json")]:
    a = json.loads(pathlib.Path(os.path.join(EXP, "label_audit", f)).read_text())
    s, lo = a["precision_strict (duplicate+replacement) [mean, lo, hi]"], a["precision_loose (+subsumed) [mean, lo, hi]"]
    nm("audit" + tag + "Strict", f"{100 * s[0]:.1f}"); nm("audit" + tag + "StrictLo", f"{100 * s[1]:.1f}"); nm("audit" + tag + "StrictHi", f"{100 * s[2]:.1f}")
    nm("audit" + tag + "Loose", f"{100 * lo[0]:.1f}"); nm("audit" + tag + "N", a["n"])
# audit precision on the cross-author pairs that remain on open-only queues
_lab = pd.read_json(os.path.join(EXP, "label_audit", "audit_cross_labels.jsonl"), lines=True)
_lab = _lab[_lab.qi.isin(pd.read_parquet(os.path.join(RES, "ranks.parquet")).index)]
_v = _lab.label.isin(["duplicate", "replacement"]).values.astype(float)
_b = np.random.default_rng(0).choice(_v, (2000, len(_v))).mean(1)
nm("auditOpenN", len(_v)); nm("auditOpenStrict", f"{100 * _v.mean():.1f}")
nm("auditOpenStrictLo", f"{100 * np.quantile(_b, .025):.1f}"); nm("auditOpenStrictHi", f"{100 * np.quantile(_b, .975):.1f}")
nm("auditOpenLoose", f"{100 * _lab.label.isin(['duplicate', 'replacement', 'subsumed']).mean():.1f}")
c = json.loads(pathlib.Path(os.path.join(EXP, "label_audit", "clean_subset_results.json")).read_text())["audit-valid (duplicate+replacement)"]
nm("cleanN", c["n"])
for m, t in [("R@1", "RO"), ("R@5", "RF")]:
    d = c[f"Jinx - INTRUDE {m} [d, lo, hi]"]
    nm(f"clean{t}", f"{100 * d[0]:+.1f}"); nm(f"clean{t}Lo", f"{100 * d[1]:+.1f}"); nm(f"clean{t}Hi", f"{100 * d[2]:+.1f}")
nm("costHaiku", "7.25")  # data/llm_haiku45_cost.json
nm("costAudit", "0.82")  # experiments/label_audit/audit_*_summary.json (cost_usd sum)
rl0 = pd.read_csv(os.path.join(RES, "random_pair_vs_live_queue.csv"))
comb = rl0[rl0.method.str.contains("LR|Cascade|avg|boosting", regex=True)]
hi = comb[comb["random-pair AUC"] > 0.98]
nm("nComb", len(comb)); nm("nCombHiAUC", len(hi))
nm("combHiMin", f"{hi.iloc[:, 2].min():.3f}"); nm("combHiMax", f"{hi.iloc[:, 2].max():.3f}")
ca = S[S.group.str.startswith("cross-author, class A") & S.method.str.contains("LR|avg")]
nm("classAMin", f"{ca['R@1'].min():.2f}")
# Queue construction: original queues (open + closed in the previous 7 days) vs real-use queues (open only, 200 most recent)
SG = pd.read_csv(os.path.join(EXP, "results_grace7", "strategies_by_group.csv"))
PG = pd.read_csv(os.path.join(EXP, "results_grace7", "paired_cross_author.csv"))
FG = pd.read_csv(os.path.join(EXP, "results_grace7", "false_alarms.csv"))
CG = "contrib-guard/phoenix (bot, exact port)"
for tag, m in [("jinx", JINX), ("intrude", INTR), ("cg", CG), ("links", "Links only (same issue / #ref)"),
               ("tfidf", "TF-IDF raw text (Li et al. 2017)"), ("all", "All signals, LR"), ("haiku", "LLM judge Claude Haiku 4.5 + Jinx (avg) top-5")]:
    r = SG[(SG.group == CA) & (SG.method == m)]
    nm("Gseven" + tag, f"{float(r['R@1'].iloc[0]):.3f}")
    nm("FARGseven" + tag, f"{100 * float(FG[FG.method == m].FAR.iloc[0]):.1f}")
nm("nCrossGseven", int(SG[SG.group == CA].n.iloc[0])); nm("nPairsGseven", int(SG[SG.group == "all labelled"].n.iloc[0]))
r = PG[(PG.reference == JINX) & (PG.method == INTR)].iloc[0]
nm("dGsevenIntrude", f"{-100 * r['dR@1']:+.1f}"); nm("dGsevenIntrudeLo", f"{-100 * r['dR@1 hi']:+.1f}"); nm("dGsevenIntrudeHi", f"{-100 * r['dR@1 lo']:+.1f}")
AB = pd.read_csv(os.path.join(RES, "ablations.csv"))
ab = lambda st, m: f"{float(AB[(AB.setting == st) & (AB.method == m)]['R@1'].iloc[0]):.3f}"
nm("abJinxNoOpen", ab("benchmark queues (as in paper)", "Jinx without cand_open"))
nm("abIntrudeOpen", ab("benchmark queues (as in paper)", "INTRUDE + time + cand_open"))
nm("nGraceCand", 18)  # ablation log: cross-author gold pairs whose queue held a PR already closed at query time
nm("ROnehaikuAlone", r1(CA, find("LLM judge Claude Haiku 4.5 re-rank top-5")))
FA = pd.read_csv(os.path.join(RES, "false_alarms.csv")); PFA = pd.read_csv(os.path.join(RES, "paired_false_alarms.csv"))
for tag, m in [("links", "Links only (same issue / #ref)"), ("haiku", "LLM judge Claude Haiku 4.5 + Jinx (avg) top-5"), ("qwen", "LLM judge Qwen2.5-14B + Jinx (avg) top-5"), ("cg", CG),
               ("tfidf", "TF-IDF raw text (Li et al. 2017)")]:
    nm("FARx" + tag, f"{100 * float(FA[FA.method == m].FAR.iloc[0]):.1f}")
    q = PFA[(PFA.reference == JINX) & (PFA.method == m)].iloc[0]
    nm("dFAR" + tag, f"{100 * q.dFAR:+.1f}"); nm("dFAR" + tag + "Lo", f"{100 * q['dFAR lo']:+.1f}"); nm("dFAR" + tag + "Hi", f"{100 * q['dFAR hi']:+.1f}")
OC = pd.read_csv(os.path.join(RES, "operating_curve.csv")); occ = OC.columns[2]
oc = lambda m, t: f"{100 * float(OC[(OC.method == m) & (OC['FAR target'] == t)][occ].iloc[0]):.0f}"
for tag, m in [("jinx", JINX), ("haiku", "LLM judge Claude Haiku 4.5 + Jinx (avg) top-5"), ("qwen", "LLM judge Qwen2.5-14B + Jinx (avg) top-5"), ("intrude", INTR), ("links", "Links only (same issue / #ref)"),
               ("cg", CG)]:
    nm("OCone" + tag, oc(m, 0.01)); nm("OCfive" + tag, oc(m, 0.05))
# Impact: cost of duplicates and a replay of day-0 warnings
DC = json.loads(pathlib.Path(os.path.join(RES, "duplicate_cost_summary.json")).read_text())
x = DC["cross-author"]
nm("dupDelayMedMin", f"{60 * x['delay_h median']:.0f}"); nm("dupDelayMeanH", f"{x['delay_h mean']:.0f}")
nm("dupLateOneH", f"{100 * x['share caught after >1h']:.0f}"); nm("dupLateOneD", f"{100 * x['share after >24h']:.0f}")
nm("dupLateSevenD", f"{100 * x['share after >7d']:.0f}"); nm("dupEffort", f"{100 * x['share with >=1 human comment or review before flag']:.0f}")
nm("dupComments", x["human comments before flag (total)"]); nm("dupReviews", x["reviews before flag (total)"])
nm("dupLifeH", f"{x['closed_life_h median']:.0f}"); nm("dupLinesMed", f"{x['lines added median']:.0f}")
nm("dupCommits", f"{x['commits on closed PR (total)']:,}".replace(",", "{,}"))
a = DC["all"]
nm("dupAllLateOneD", f"{100 * a['share after >24h']:.0f}"); nm("dupAllLines", f"{a['lines added (total)'] / 1e6:.1f}")
RP = pd.read_csv(os.path.join(RES, "replay_impact.csv"))
rp = RP[(RP.method == JINX) & (RP.group == CA)].iloc[0]
nm("replayWarn", f"{100 * rp['correct warning at open']:.0f}"); nm("replayWarnLate", f"{100 * rp['correct warning, human took >24h']:.0f}")
nm("replayHours", f"{rp['hours saved (sum, correct warnings)']:,.0f}".replace(",", "{,}"))
nm("replayEffort", int(rp["reviews+comments before flag avoided"])); nm("replayFA", f"{rp['false alarms per 100 PRs without duplicate']:.1f}")
nm("replayWarnLo", f"{100 * rp['correct warning lo']:.0f}"); nm("replayWarnHi", f"{100 * rp['correct warning hi']:.0f}")
nm("replayWrong", f"{100 * rp['wrong-PR warning at open']:.0f}")
for tag, m in [("Intrude", INTR), ("Cg", CG)]:
    r_ = RP[(RP.method == m) & (RP.group == CA)].iloc[0]
    nm("replayWarn" + tag, f"{100 * r_['correct warning at open']:.0f}"); nm("replayFA" + tag, f"{r_['false alarms per 100 PRs without duplicate']:.1f}")
nm("dupN", x["n"])
nm("dupBotOnly", DC["pairs skipped because only a bot wrote the duplicate comment"])
# queue cap, bootstrap count, link rule without tie-break, judge coverage
SJ = json.loads(pathlib.Path(os.path.join(RES, "summary.json")).read_text())
nm("nBoot", f"{SJ['n_bootstrap']:,}".replace(",", "{,}"))
nm("capAll", SJ["cap_dropped"]["all"]); nm("capCross", SJ["cap_dropped"]["cross-author"])
_j = S[(S.group == CA) & (S.method == JINX)].iloc[0]
nm("ROnejinxDeployed", f"{_j['R@1'] * _j.n / (_j.n + SJ['cap_dropped']['cross-author']):.3f}")
nm("ROnelinksraw", f"{float(S[(S.group == CA) & (S.method == 'Links only, no tie-break (same issue / #ref)')]['R@1'].iloc[0]):.3f}")
nm("ROnecgClassD", f"{float(S[(S.group == 'cross-author, class D. no shared files (intent-level)') & (S.method == CG)]['R@1'].iloc[0]):.2f}")
_cov = SJ.get("judge_coverage", {}).get("LLM judge Claude Haiku 4.5 + Jinx (avg) top-5", 1.0)
nm("judgeCovHaiku", f"{100 * _cov:.0f}")
nm("judgeNote", "" if _cov > 0.99 else f"Haiku was run on an earlier candidate set and scored {100 * _cov:.0f}\\% of the current top-5 candidates; the rest keep Jinx's score, so its results are approximate.")
# Claude Haiku re-scored on open-only top-5 candidates: every cross-author query plus a random sample of no-duplicate
# queries; false alarms come from the matching NEG_SUBSET run, where all methods see the same sampled queries.
SUBD = os.path.join(EXP, "results_haiku_subset")
HC = json.loads(pathlib.Path(SUBD, "llm_haiku45_open_cost.json").read_text()) if os.path.exists(os.path.join(SUBD, "llm_haiku45_open_cost.json")) else None
if HC and os.path.exists(os.path.join(SUBD, "false_alarms.csv")):
    nm("haikuNegN", f"{HC['neg_sample_n']:,}".replace(",", "{,}")); nm("haikuNegTotal", f"{HC['n_neg_total']:,}".replace(",", "{,}"))
    nm("costHaikuOpen", f"{HC['new_usd']:.2f}")
    nm("costHaikuPerPR", f"{100 * 5 * HC['new_usd'] / HC['new_pairs']:.1f}")  # US cents for 5 judged candidates
    FS = pd.read_csv(os.path.join(SUBD, "false_alarms.csv")); PS = pd.read_csv(os.path.join(SUBD, "paired_false_alarms.csv"))
    OS = pd.read_csv(os.path.join(SUBD, "operating_curve.csv")); osc = OS.columns[2]
    for tag, m in [("jinx", JINX), ("haiku", "LLM judge Claude Haiku 4.5 + Jinx (avg) top-5"), ("haikuonly", "LLM judge Claude Haiku 4.5 re-rank top-5"),
                   ("intrude", INTR), ("links", "Links only (same issue / #ref)")]:
        r_ = FS[FS.method == m].iloc[0]
        nm("FARsub" + tag, f"{100 * r_.FAR:.1f}"); nm("FARsub" + tag + "Lo", f"{100 * r_['FAR lo']:.1f}"); nm("FARsub" + tag + "Hi", f"{100 * r_['FAR hi']:.1f}")
        nm("OCsubone" + tag, f"{100 * float(OS[(OS.method == m) & (OS['FAR target'] == 0.01)][osc].iloc[0]):.0f}")
        if m != JINX:
            q = PS[(PS.reference == JINX) & (PS.method == m)].iloc[0]
            nm("dFARsub" + tag, f"{100 * q.dFAR:+.1f}"); nm("dFARsub" + tag + "Lo", f"{100 * q['dFAR lo']:+.1f}"); nm("dFARsub" + tag + "Hi", f"{100 * q['dFAR hi']:+.1f}")
# denominators and extra baselines named in the text
FA = pd.read_csv(os.path.join(RES, "false_alarms.csv")).set_index("method")
LEX, LINKS = "Jinx lexical, LR", "Links only (same issue / #ref)"
_nneg = round(FA.loc[LEX, "FAR"] * HC["n_neg_total"]) if HC else None
assert HC is None or abs(_nneg / HC["n_neg_total"] - FA.loc[LEX, "FAR"]) < 1e-9  # rates are over the non-empty-queue negatives
nm("ROnelinksClassD", f"{float(S[(S.group == 'cross-author, class D. no shared files (intent-level)') & (S.method == LINKS)]['R@1'].iloc[0]):.2f}")
nm("ROnejinxlexClassD", f"{float(S[(S.group == 'cross-author, class D. no shared files (intent-level)') & (S.method == LEX)]['R@1'].iloc[0]):.2f}")
for tag, m in [("simili", "Simili-bot (bot, re-impl)"), ("prsense", "PRSense (bot, re-impl)")]:
    nm("ROne" + tag, r1(CA, m)); nm("FARx" + tag, f"{100 * FA.loc[m, 'FAR']:.1f}")
nm("dFARcgLex", f"{100 * (FA.loc[CG, 'FAR'] - FA.loc[LEX, 'FAR']):+.1f}")
P = pd.read_csv(os.path.join(RES, "paired_cross_author.csv"))
_eq = P[(P.reference == JINX) & P.method.isin([INTR, CG, LINKS, "TF-IDF raw text (Li et al. 2017)"])]
nm("eqMargin", f"{100 * max(_eq['dR@1 lo'].abs().max(), _eq['dR@1 hi'].abs().max()):.1f}")
if HC:
    nm("costHaikuPerCall", f"{100 * HC['new_usd'] / HC['new_pairs']:.2f}"); nm("haikuNewPairs", f"{HC['new_pairs']:,}".replace(",", "{,}"))
# tool paper: default (lexical) mode against INTRUDE + time, operating points, boilerplate stripping
_q = P[(P.reference == INTR) & (P.method == LEX)].iloc[0]
nm("dROnelexIntrude", f"{100 * _q['dR@1']:+.1f}"); nm("dROnelexIntrudeLo", f"{100 * _q['dR@1 lo']:+.1f}"); nm("dROnelexIntrudeHi", f"{100 * _q['dR@1 hi']:+.1f}")
OC = pd.read_csv(os.path.join(RES, "operating_curve.csv")); _oc = OC.columns[2]
for tag, m in [("lex", LEX), ("links", LINKS)]:
    for t, tt in [(0.01, "One"), (0.05, "Five")]:
        nm("OC" + tt + tag, f"{100 * float(OC[(OC.method == m) & (OC['FAR target'] == t)][_oc].iloc[0]):.0f}")
for tag, m in [("Raw", "TF-IDF raw text (Li et al. 2017)"), ("Strip", "TF-IDF template-stripped")]:
    nm("ROnetfidf" + tag + "X", r1(CA, m)); nm("FARtfidf" + tag, f"{100 * FA.loc[m, 'FAR']:.1f}")
# tool paper: dry-run of the Action's code path on two busy repositories (experiments/prospective)
PROS = os.path.join(EXP, "prospective")
for tag, fn in [("Old", "action_runtime_v010.json"), ("New", "action_runtime_main.json")]:
    if os.path.exists(os.path.join(PROS, fn)):
        for k, row in zip("AB", json.loads(pathlib.Path(PROS, fn).read_text())):
            nm(f"rt{tag}Calls{k}", row["api_get_calls"]); nm(f"rt{tag}Sec{k}", f"{row['seconds']:.0f}")
# tool paper: frozen shipped weights on post-cutoff GitHub PRs (experiments/prospective/summary.json)
if os.path.exists(os.path.join(PROS, "summary.json")):
    PS2 = json.loads(pathlib.Path(PROS, "summary.json").read_text())
    for k in ["n_cross", "n_cross_capped", "n_repos_pos", "n_neg", "n_repos_neg", "n_fa", "n_warnings", "reasons_listed", "reasons_raising_score",
              "warnings_top_feature_listed", "warnings_surviving_without_listed", "median_queue_pos", "median_queue_neg", "n_pairs_found", "n_cross_noqueue", "n_other_dup", "n_neg_sampled"]:
        if k in PS2: nm("pc" + k.replace("_", "").replace("ncross", "Cross").replace("nneg", "Neg"), PS2[k])
    for k, tag in [("R1", "ROne"), ("link_R1", "LinkROne"), ("R1_any", "ROneany")]:
        nm("pc" + tag, f"{PS2[k]:.2f}"); nm("pc" + tag + "Lo", f"{PS2[k + '_ci'][0]:.2f}"); nm("pc" + tag + "Hi", f"{PS2[k + '_ci'][1]:.2f}")
    nm("pcRFive", f"{PS2['R5']:.2f}")
    for k in ["flagged", "FAR"]:
        nm("pc" + k, f"{100 * PS2[k]:.0f}" if k == "flagged" else f"{100 * PS2[k]:.1f}")
        nm("pc" + k + "Lo", f"{100 * PS2[k + '_ci'][0]:.0f}" if k == "flagged" else f"{100 * PS2[k + '_ci'][0]:.1f}")
        nm("pc" + k + "Hi", f"{100 * PS2[k + '_ci'][1]:.0f}" if k == "flagged" else f"{100 * PS2[k + '_ci'][1]:.1f}")
    nm("pclinkwarn", f"{100 * PS2['link_warn_rate_neg']:.1f}")
    nm("pcreasonsdropped", PS2["v2_reasons_dropped"]); nm("pcreasonskept", PS2["v2_reasons_listed"]); nm("pcsurvivingvtwo", PS2["v2_surviving"])
    nm("pcRandROne", f"{PS2['random_R1']:.2f}"); nm("pcRandRFive", f"{PS2['random_R5']:.2f}"); nm("pcLinkROneany", f"{PS2['link_R1_any']:.2f}")
    if os.path.exists(os.path.join(PROS, "baselines_matched.json")):
        BM = json.loads(pathlib.Path(PROS, "baselines_matched.json").read_text())
        for m in ["jinx", "link", "cg"]:
            nm("pcMatchFAR" + m, f"{100 * BM[m + '_FAR_matched']:.1f}"); nm("pcMatchROne" + m, f"{BM[m + '_R1']:.2f}")
# tool paper: hot-repo benchmark of the v0.1.2 Action path (experiments/hotrepos/summary.json, aggregate.py)
HOT = os.path.join(EXP, "hotrepos")
if os.path.exists(os.path.join(PROS, "action_runtime_v012.json")):
    _rts = {r["repo"]: r for r in json.loads(pathlib.Path(PROS, "action_runtime_v012.json").read_text())}
    for tag, repo in [("Big", "vllm-project/vllm"), ("Small", "openai/codex")]:
        _rt = _rts[repo]
        nm(f"rt{tag}Calls", _rt["api_get_calls"]); nm(f"rt{tag}Sec", f"{_rt['seconds']:.0f}"); nm(f"rt{tag}Queue", f"{_rt['queue_listed']:,}".replace(",", "{,}"))
if os.path.exists(os.path.join(HOT, "summary.json")):
    HS = json.loads(pathlib.Path(HOT, "summary.json").read_text())
    pct = lambda v: f"{100 * v['rate']:.0f}"
    dec = lambda v: f"{v['rate']:.2f}"
    for pre, key in [("hr", "pooled"), ("oc", "openclaw/openclaw")]:
        if key not in HS:
            continue
        h = HS[key]
        nm(pre + "Pairs", h["pos"]); nm(pre + "PairsCross", f"{h['cross_author_pairs']:,}".replace(",", "{,}")); nm(pre + "Neg", h["neg"])
        nm(pre + "MedQueue", f"{h['queue_median']:,.0f}".replace(",", "{,}")); nm(pre + "AgentQ", h["agent_queries"])
        nm(pre + "DupNewest", pct(h["dup_in_newest200"])); nm(pre + "InShort", pct(h["jinx_in_shortlist_full"]))
        for tag, k in [("ROneOld", "jinx_r1_newest200"), ("ROne", "jinx_r1_full"), ("RFive", "jinx_r5_full"), ("LinkROne", "link_r1_full")]:
            nm(pre + tag, dec(h[k])); nm(pre + tag + "Lo", f"{h[k]['lo']:.2f}"); nm(pre + tag + "Hi", f"{h[k]['hi']:.2f}")
        for tag, k in [("Flag", "jinx_warn_dup_full"), ("FAR", "jinx_warn_neg_full"), ("FARcross", "jinx_warn_neg_full_cross_author"), ("LinkFAR", "link_warn_neg_full")]:
            nm(pre + tag, pct(h[k])); nm(pre + tag + "Lo", f"{100 * h[k]['lo']:.0f}"); nm(pre + tag + "Hi", f"{100 * h[k]['hi']:.0f}")
            nm(pre + tag + "K", h[k]["k"])
        if "jinx_minus_link_r1_full" in h:
            d = h["jinx_minus_link_r1_full"]
            nm(pre + "Diff", f"{100 * d['diff']:+.1f}"); nm(pre + "DiffLo", f"{100 * d['lo']:+.1f}"); nm(pre + "DiffHi", f"{100 * d['hi']:+.1f}")
        if h.get("skip_same_author"):
            xa = h["skip_same_author"]
            for tag, k in [("ROne", "jinx_r1_full"), ("RFive", "jinx_r5_full"), ("LinkROne", "link_r1_full")]:
                nm(pre + "xa" + tag, dec(xa[k]))
            for tag, k in [("Flag", "jinx_warn_dup_full"), ("FAR", "jinx_warn_neg_full"), ("LinkFAR", "link_warn_neg_full")]:
                nm(pre + "xa" + tag, pct(xa[k])); nm(pre + "xa" + tag + "K", xa[k]["k"])
                nm(pre + "xa" + tag + "Lo", f"{100 * xa[k]['lo']:.0f}"); nm(pre + "xa" + tag + "Hi", f"{100 * xa[k]['hi']:.0f}")
            for x in xa["sweep_full"]:
                if x["t"] == 0.3:
                    nm(pre + "xaFlagThirty", pct(x["flag_dup"])); nm(pre + "xaFARThirtyK", x["warn_clean"]["k"])
        if h.get("precheck"):
            for mode, tag in (("after", "preAfter"), ("before", "preBefore"), ("task", "preTask")):
                if mode not in h["precheck"]:
                    continue
                pc = h["precheck"][mode]
                for t2, k in [("ROne", "jinx_r1"), ("RFive", "jinx_r5"), ("LinkROne", "link_r1")]:
                    nm(pre + tag + t2, dec(pc[k])); nm(pre + tag + t2 + "Lo", f"{pc[k]['lo']:.2f}"); nm(pre + tag + t2 + "Hi", f"{pc[k]['hi']:.2f}")
                for x in pc["sweep"]:
                    w = {0.3: "Thirty", 0.5: "Half"}.get(x["t"])
                    if w:
                        nm(pre + tag + "Flag" + w, pct(x["flag_dup"])); nm(pre + tag + "FAR" + w + "K", x["warn_clean"]["k"])
        for x in h["sweep_full"]:
            if x["t"] == 0.3:
                nm(pre + "FlagThirty", pct(x["flag_dup"])); nm(pre + "FARThirtyK", x["warn_clean"]["k"])
            if x["t"] == 0.9:
                nm(pre + "FlagNinety", pct(x["flag_dup"])); nm(pre + "FARNinety", pct(x["warn_clean"]))
    repos = [k for k in HS if k not in ("pooled", "openclaw/openclaw")]
    nm("hrnrepos", len(repos))
    rows = []
    for k in repos + ["pooled"]:
        h = HS[k]
        name = {"pooled": f"\\textbf{{All {len(repos)}}}", "openclaw/openclaw": "openclaw (sep.)"}.get(k) or k.split("/")[1]
        rows.append(" & ".join([name, str(h["pos"]), f"{h['queue_median']:,.0f}".replace(",", "{,}"), dec(h["dup_in_newest200"]),
                                dec(h["jinx_r1_newest200"]), dec(h["jinx_r1_full"]), dec(h["jinx_r5_full"]), dec(h["link_r1_full"]),
                                f"{h['jinx_warn_neg_full']['k']}/{h['neg']}", f"{h['link_warn_neg_full']['k']}/{h['neg']}"]) + r" \\")
        if k == repos[-1]:
            rows.append(r"\midrule")
    pathlib.Path(OUT, "tab_hotrepos.tex").write_text(
        "\\begin{tabular}{@{}lrrrrrrrrr@{}}\\toprule\nRepo & Pairs & Queue & In 200 & v0.1.1 & R@1 & R@5 & Link & FA & Link FA \\\\\n\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")
for tag, m in [("lex", LEX), ("links", LINKS)]:
    nm("ROneself" + tag, r1("self-replacement", m))
nm("nSelfPairs", int(S[(S.group == "self-replacement") & (S.method == LEX)].n.iloc[0]))
pathlib.Path(OUT, "numbers_extra.tex").write_text("\n".join(mac) + "\n")
print(len(mac), "macros")
