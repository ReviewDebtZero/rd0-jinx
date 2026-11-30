# FSE 2027 Tool Demonstrations — Review

**Submission:** Jinx: Explainable Duplicate Warnings for Pull Requests from Coding Agents
**Reviewer expertise:** empirical methods and statistics in SE (sampling, label validity, CIs, baselines, threats to validity)
**Overall score:** +1 (weak accept)
**Confidence:** 4 / 5

## Summary

Jinx is a GitHub Action and CLI (`pip install rd0-jinx`). It compares a new PR with every open PR in the repository and posts one comment that lists likely duplicates, with one plain-language reason per signal that raised the score. The pipeline has five steps. It ranks all open PRs on title, description and links, then fetches code (files, line ranges, identical added lines) for a shortlist of 20. It strips agent boilerplate learned from the repository. It combines the signals with a logistic regression trained on AIDev. A new `precheck` command runs the same ranking from a local branch, or from task text alone, before the PR is opened.

The evaluation has four parts:

1. **8 large repositories (Table 1).** 341 cross-author pairs from April–November 2026. Labels come from comment phrases. 25 merged PRs per repository serve as unchecked "silver" negatives.
2. **AIDev benchmark (Table 2).** 313 cross-author agent pairs and 2,513 silver negatives, with numbers reused from a companion study under review [3].
3. **Post-cutoff replay.** 55 pairs from 45 repositories.
4. **Precheck replay.**

Headline: R@1 = 0.72 versus 0.65 for a link rule on large repositories. On AIDev, false alarms are 1.9% versus 4.5–5.5% for three open-source bots. On AIDev, though, the link rule is better (R@1 0.936, 1.2% false alarms).

I installed v0.1.2 from PyPI and ran the example in Appendix A. It printed the output of Fig. 2 (with a different timing, 21 ms versus 12 ms). I also read the experiment scripts under `research/experiments/hotrepos`, `prospective` and `label_audit`. The pooled numbers in Table 1 match the per-repository rows: I recomputed R@1 0.72, Link 0.645, v0.1.1 0.47, In-200 0.545, FA 20/200 and Link FA 55/200.

## Strengths

- **S1. A real, usable artifact.** It is MIT-licensed, on PyPI, has a pinned Action, a Zenodo DOI and scripts that reproduce the results. The example ran on the first try. For a tool-demo track this matters most.
- **S2. Careful security and cost engineering.** The security model (`pull_request_target` without checking out PR code; shell steps that interpolate only workflow inputs; advice to pin by SHA) is stated precisely, and it is correct. API costs are measured on real queues (104 calls for 8,286 open PRs on vllm), not estimated. The fail-open behaviour (never blocks, edits its one comment, succeeds when the API fails) suits a CI tool.
- **S3. Unusually honest reporting for a tool paper.** The paper reports where the trivial baseline wins (AIDev R@1 and false alarms, strict budgets in Fig. 4, the 25 different-file pairs in §6, the post-cutoff R@1). It flags in-sample examples (Fig. 2 caption). It says the shipped weights have seen the benchmark and that the demo is same-author. It shows a real false alarm (Fig. 5). It states that the usefulness of the explanations is untested.
- **S4. The right evaluation unit.** Each query is scored against the PRs actually open when it was created, rebuilt from the API, not against random pairs. The paper also shows that queue coverage (newest 200 versus the whole queue: 0.47 → 0.72) matters more than any model change. This is a useful lesson for anyone building such a tool.
- **S5. Uncertainty is quantified for the main comparison.** Paired bootstrap CI for Jinx − link (+3.2 to +11.4) and binomial CIs in Table 2.

## Weaknesses

### W1. The warning decision is barely evaluated where it matters. The headline metric (R@1) is not what users experience.
The Action posts a comment only above threshold 0.5. R@1 is computed on positive queries only and ignores the threshold. The deployed operating point is weak:
- On large repositories Jinx warns on **29%** of duplicates (§4).
- In the post-cutoff replay it warns on **25%**.
- Precheck before coding warns on **10%**.

Meanwhile §2 step 4 says 0.5 is where "in the benchmark it flags about half of the cross-author duplicates". So the threshold calibrated on AIDev does not transfer to large repositories (about 50% → 29%). The paper should present this as a calibration-shift finding, not only call Jinx "cautious".

The paper also never reports **precision of a warning** at a realistic duplicate prevalence. Here is a rough calculation. At the Table 1 default (29% recall on duplicates, 10% warnings on non-duplicates), a 3% duplicate rate gives precision ≈ 0.03·0.29 / (0.03·0.29 + 0.97·0.10) ≈ **8%**. Most comments would then be false alarms. With `skip-same-author` (1/200 = 0.5%, CI roughly 0.01–2.8%) the picture changes completely, and that is the configuration the paper should lead with. But its recall at 0.5 is not reported; only the 0.3 figure (35%) is given. For a tool sold on "it should rarely be a false alarm", PPV under stated prevalence assumptions (or prevalence estimated from the scraped repositories) is the central number. It is missing.

### W2. The silver negatives are a convenience sample with known bias, and the false-alarm rates in Table 1 are very imprecise.
- **Different populations.** Negatives are *merged* PRs with no duplicate phrase (`score.py`). Positives are *closed-unmerged* PRs. The two classes differ in more than duplicate status (review depth, author role, size, queue at creation), so the FA rate is not the FA rate on "PRs that are not duplicates". Closed-unmerged PRs without a duplicate comment would be a better control.
- **Never checked by hand.** Undetected duplicates among them inflate the measured FA. The paper's own Fig. 5 case shows the labels are imperfect.
- **25 per repository.** Table 1 FA cells are k/25. The CIs are wide: 6/25 = 24% [11%, 43%] on core and pytorch. The pooled "10%" hides two repositories at 24%. Neither Table 1 nor the abstract gives a CI for 20/200 (≈ [6%, 15%]) or 1/200.
- **Not representative.** 25 negatives against up to 60 positives per repository does not reflect deployment.
- **Unweighted pooling.** The pool weights repositories equally on negatives but unequally on positives (5 to 60). Report repository-macro averages next to the pooled ones.

### W3. The labels behind the headline result are not validated.
Positives in Table 1 come from five regex phrases ("duplicate of", "superseded by", "in favor of", "replaced by", "same as") in non-bot comments. "In favor of" and "same as" are loose: they often mark a design alternative or a related PR, not duplicated work. §6 cites "an LLM audit judged 84.3% of the cross-author labels to be true duplicates or replacements". From the artifact (`label_audit/README.md`), I find three problems:
- **(a)** The audit covers the **AIDev** pairs (n = 342), not the 341 large-repository pairs behind Table 1 and the abstract.
- **(b)** The artifact reports 0.848 [0.810, 0.886], not 84.3%. Please reconcile the two numbers and state the denominator.
- **(c)** The audit model was Claude Haiku with no agreement measurement, and the human sheets (`label_audit/human/`) exist but are "pending".

So every number in the abstract that comes from Table 1 rests on unaudited labels. Two analyses would help: R@1 by phrase type, and a small human audit (even 50 pairs, two raters, κ).

### W4. Baselines: the strongest simple baseline wins on the main AIDev benchmark, and trivial reference points are missing.
- **Link rule wins on AIDev.** Table 2: link rule R@1 0.936 vs Jinx 0.917 and false alarms 1.2% vs 1.9%. On AIDev, then, a two-feature rule is better on both axes. Jinx's advantages there are explanations and installability, not detection. That is fine for a tool demo, but the abstract should say it plainly. Now it reads "the link rule ranks slightly better there" and leaves out that the link rule also has fewer false alarms.
- **The "link rule" is not purely a link rule.** `score.py` ranks by `same_issue + mention_ref + 1e-3·text_tfidf`, so with no links it falls back to TF-IDF ranking. Define it in the paper, because this explains why it is competitive on the 118 no-link pairs.
- **Easy queues.** The AIDev median queue is 40 (DATA_CARD) and the post-cutoff median is 5. With such queues R@1 is easy, and the paper reports no random or recency ("newest open PR") baseline. The artifact computes random R@1 = 0.28 for the post-cutoff set (`prospective/summary.json`) but the paper omits it. Report random and recency baselines, at least for Tables 1–2 and the post-cutoff replay.
- **Bot comparison at unequal recall.** The bot false-alarm rates (4.5–5.5%) are at each bot's default threshold, so they are not comparable without the matching recall. Fig. 4 partly fixes this; cite it in the abstract claim.
- **Re-implementations not validated.** "Re-implemented PRSense / Simili-bot" and "exact port" of contrib-guard need a sentence on how fidelity was checked, for example identical outputs on the bots' own test fixtures.

### W5. The statistical inference ignores between-repository variance.
The paired bootstrap is "within repositories", so repositories are treated as fixed. With 8 hand-picked repositories, the claim "Jinx beats the link rule on large repositories" should generalise over repositories. In fairness, the per-repository Jinx − Link R@1 gaps in Table 1 are all positive: from +0.02 (pytorch) to +0.12 (vllm), and +0.40 on codex with n = 5. A sign test over the 8 repositories gives p ≈ 0.008, so the direction is consistent. The size of the gap is less certain. A cluster (repository-level) bootstrap or a mixed-effects logistic model would give an honest interval, and with 8 clusters it will be wide. The artifact already uses a repository-cluster bootstrap for the label-audit analysis, so this is easy to do.

How the 8 repositories were chosen is also not stated. `scan.sh` screened 16 candidates by open-PR count and duplicate-phrase hits. The paper should state the selection rule, list the excluded repositories (transformers, llama.cpp, kubernetes, rust, …) and say why they were excluded. A rule like "enough labelled pairs" is fine, but it should be written down.

### W6. Mismatch between the title and the evaluation sample.
The title and introduction are about PRs *from coding agents*. But only **23 of 341** queries in the headline evaluation carry an agent signature (§4). Table 1 therefore measures duplicates of mostly human PRs. The agent-specific evidence is the AIDev table (small queues, link rule wins, weights trained on it) and the 55-pair post-cutoff replay (R@1 0.62, CI 0.48–0.78, link 0.64). Neither shows an advantage over the link rule. Either report Table 1 restricted to the 23 agent queries (with the CI it deserves), or soften the framing.

### W7. Inconsistent evaluation conditions across sections.
- The post-cutoff replay is scored "against the newest 200 open PRs", which is the v0.1.1 behaviour that §4 says v0.1.2 removed, while Table 1 uses the whole queue. Re-run it on v0.1.2's code path, or label it clearly as v0.1.1.
- Table 1's caption reports "Queue" per repository. The abstract's "median 2,791 open PRs" is not the median of the 8 per-repository queues (that is 2,291). I assume it is the median over the 341 queries. Say so.
- §6 reports R@1 0.72 vs 0.88 on "25 such cross-author pairs" with no CI. With n = 25 the 95% CI on 0.72 is about [0.52, 0.86], so the gap is suggestive at best.
- §4 says "MiniLM does not change Recall@1 significantly". Name the test and give the paired CI, as for INTRUDE.

### W8. The precheck evaluation leaks future information.
Precheck replay uses "the branch diff and commit subject". For a historical PR this is presumably reconstructed from the final PR diff and its first commit. It is not the state of the branch when an agent would actually run precheck, which may be earlier and smaller. The "task text before coding" mode is described too briefly to judge what text is used (issue body? PR title?). If it uses PR text written after coding, then "before coding" is optimistic. Also, at 10% recall at the default threshold with 17/200 = 8.5% silver warnings, precheck at the default is nearly useless as a gate, and the paper does not say so.

### W9. The explanation-faithfulness check is a property of the code, not an evaluation.
"Do the reasons match the score?" counts that 23 of 122 reasons were dropped and that every warning lists its largest contribution. For a linear model this follows from the design: reasons are listed only for positive contributions. It does not test whether the reasons are *correct* (for example, whether "100% of changed line ranges overlap" is true) or whether they *help*. That is acceptable for a demo, but present it as a sanity check, not as evidence of explainability.

### W10. Too much depends on an unreviewed companion paper.
Table 2, the bot comparison, the INTRUDE re-implementation and the motivation ("duplicates often go unnoticed for more than a day") all come from [3], "Under review", by the same authors. Reviewers cannot check that protocol. For a 4-page demo the reuse is understandable. But the paper should give at least the key protocol facts in a sentence each: fold construction, how bot thresholds were set, and the queue-size distribution.

### Minor
- The abstract is very dense, with about 15 numbers. Readers cannot tell which numbers are whole-queue v0.1.2 results and which are something else. Report fewer numbers and give each its condition.
- "Jinx's Recall@1 is +0.3 points from INTRUDE + time" is unclear: say "0.3 points higher than".
- Fig. 4's caption says "thresholds set on training folds". Say whether the star (default 0.5) is a fixed constant or fold-tuned.
- Fig. 2's timing (12 ms) differs from my run (21 ms). That is harmless, but say "about 10–20 ms on a laptop".
- "1 of these point to another author's PR" should be "1 of these points". It is good that the paper reports this; the cross-author FA of 1/200 is the most persuasive number in the paper and should be in the abstract.

## Questions for the authors

1. What is Jinx's recall on duplicates at threshold 0.5 with `skip-same-author`, on the 341 pairs? What PPV do you estimate at the duplicate prevalence you observe in these 8 repositories?
2. Why are silver negatives merged PRs rather than closed-unmerged PRs without duplicate phrases? How do the results change with the latter?
3. Which population does the 84.3% audit figure refer to, and why does it differ from the artifact's 0.848? Has any of the 341 large-repository labels been audited, by LLM or by a human?
4. What R@1 do a random baseline and a "newest open PR" baseline reach on Table 1, Table 2 and the post-cutoff set?
5. How does R@1 break down by matched phrase ("duplicate of" vs "in favor of" / "same as")?
6. With a repository-cluster bootstrap over the 8 repositories, does the Jinx − link CI still exclude zero?
7. How were the 8 repositories chosen from the 16 screened in `scan.sh`?
8. In precheck replay, what exactly is the "task text", and is the diff the final PR diff?
9. Why was the post-cutoff replay run on the newest-200 path rather than v0.1.2's whole queue?

## Concrete changes that would raise my score

1. Add an **operating-point table**: for the default and recommended configurations (0.5, 0.3, ± `skip-same-author`), report duplicate recall, silver FA with Wilson CIs, and PPV at a stated prevalence. Lead the abstract with the recommended configuration.
2. Change the **negative control**. Add closed-unmerged non-duplicate PRs, or hand-check the 200 silver negatives, or at least the 20 warned ones plus a random 50. Report CIs on every k/25 and k/200 cell.
3. Do a **human label audit** on a sample of the 341 large-repository pairs (two raters, Cohen's κ, precision), and report R@1 by phrase. Fix the 84.3% vs 0.848 mismatch and state which dataset the audit covers.
4. Add **random and recency baselines** everywhere R@1 is reported, and define the link rule exactly, including its TF-IDF tie-break.
5. Use a **repository-cluster bootstrap** (or mixed model) for the Jinx − link comparison, and state the repository selection rule.
6. **Agent subset:** report Table 1 on the 23 agent-signature queries, or retitle and reframe around duplicate PRs in general, with coding agents as the motivation.
7. Re-run the **post-cutoff replay on v0.1.2's whole-queue path**, and add CIs to the §6 subgroup claims (n = 25) and to the MiniLM claim.
8. State plainly in the abstract that on AIDev the link rule is better on both R@1 and false alarms. Say that Jinx's contribution there is explanations and packaging. Add an explicit threats-to-validity paragraph (construct: phrase labels and merged negatives; internal: weights trained on AIDev, in-sample examples; external: 8 chosen repositories, mostly human PRs).

## Justification of score

As a tool demonstration this is a solid, well-engineered and reproducible artifact. It reports its own negative results more candidly than most papers, and the demo plan in Appendix A is concrete and believable. These are why I lean toward acceptance.

From an empirical-methods view, the paper's numbers say less than they seem to. The headline metric (R@1) ignores the threshold that drives user-visible behaviour. The negatives are an unvalidated, biased convenience sample at n = 25 per repository. The headline labels are unaudited. The simplest baseline wins on the agent-specific benchmark. And the CIs treat 8 hand-picked repositories as fixed.

None of this blocks a demo paper, whose main contribution is the tool. But the abstract's quantitative claims should be scoped down or supported with the analyses above. Most of them can be run from the existing artifact.
