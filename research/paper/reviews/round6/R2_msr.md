# FSE 2027 Tool Demonstrations — Review

**Submission:** Jinx: Explainable Duplicate Warnings for Pull Requests from Coding Agents
**Overall score:** +1 (weak accept)
**Confidence:** 4 (expert in duplicate PR / duplicate issue detection; I installed and ran the artifact)

## 1. Summary

Jinx is a GitHub Action and CLI (`pip install rd0-jinx`, v0.1.2, MIT) that compares a new PR with every open PR in a repository and posts one comment listing likely duplicates, each with plain-language reasons. The pipeline is: (1) list every open PR (up to 10,000) and score it on title, description and links, then fetch files only for the 20 best plus some link-sharing PRs; (2) remove agent boilerplate lines learned per repository; (3) compute 12 pairwise features (TF-IDF text and title similarity, file Jaccard and containment, hunk overlap, added-line containment, shared issue, forward `#ref`, same author, same agent, log time gap, still-open); (4) score with a shipped logistic regression; (5) list one reason for each signal whose per-feature contribution is positive. The paper also gives a `jinx precheck` command that runs before a PR exists, describes the `pull_request_target` security model and API cost, and reports two evaluations. The first covers 341 phrase-labelled cross-author duplicates in 8 large repositories (Table 1: R@1 0.72 vs link rule 0.65, and 0.47 for the previous 200-PR release). The second covers 313 cross-author AIDev duplicates (Table 2: R@1 0.917, link rule 0.936, INTRUDE+time 0.914; false alarms 1.9% vs 4.5–5.5% for three open-source bots).

## 2. Strengths

- **S1. A real, working, well-packaged artifact.** I installed `rd0-jinx` 0.1.2 from PyPI. The walkthrough command (`jinx check examples/new_pr.json --open-queue examples/open_prs.jsonl --top 2`) reproduced Fig. 2 exactly (12–13 ms, #44110 at 1.00, #44133 at 0.05), and the 32 unit tests pass. The DOI resolves to Zenodo and the demo video URL answers. The code is small (about 1,000 lines) and readable. For a tool-demo track this is above average.
- **S2. The Action's safety and CI behaviour is thought through, and the code matches the paper.** `action.yml` passes all inputs through `env:` rather than interpolating PR text into shell. It installs from `github.action_path` and never checks out PR code under `pull_request_target`. It pins `setup-python` by SHA, catches every exception and exits 0 (fail-open), and edits a marker comment rather than adding new ones, including a "no match remains" update. The advice to pin the Action by commit SHA is correct. Many research prototypes ignore this part, and it is what decides whether maintainers will install a bot.
- **S3. The evaluation is honest about the method, and that is a strength.** It uses open-only queues rebuilt at the creation time of the new PR, which follows the "realistic evaluation" lesson of Rakha et al. [9] and Zhang et al. [13]. It uses repository-grouped folds, paired bootstrap CIs, and an explicit in-sample warning on Fig. 2. It openly says that the link rule beats Jinx on AIDev ranking (0.936 vs 0.917) and at strict false-alarm budgets (Fig. 4), and that there are no users outside the authors. It also reports a real false alarm (Fig. 5). Few tool papers state their negative results this plainly.
- **S4. The whole-queue finding is useful to practitioners.** Table 1 shows that only 55% of true duplicates sit among the newest 200 open PRs, and that comparing the whole queue raises R@1 from 0.47 to 0.72 at 104 API calls on an 8,286-PR queue. Many existing bots silently cap the queue, so this is a concrete, transferable lesson.
- **S5. Explanations are tied to the model.** Listing a reason only when its feature's contribution is positive (v0.1.1+) is a simple and checkable faithfulness rule, and the paper reports its effect (23 of 122 reasons removed).

## 3. Weaknesses

**W1. The headline evaluation is mostly not about coding-agent PRs.** The title, abstract and introduction motivate the tool with agent PRs. But Section 4 says "Only 23 of the 341 new PRs carry an agent signature, so these are mostly human duplicates." The abstract's headline numbers (0.72 / 0.92 / +7.3 points / 29% / 10%) all come from this mostly-human set. Meanwhile the AIDev set (Table 2), which is the agent set, is where Jinx does not beat the link rule. The abstract should say plainly that the large-repository result is on mostly human duplicates. Alternatively, report the 23 agent-signed queries separately, even if the result is only indicative.

**W2. At the default threshold the tool rarely warns, and the paper is inconsistent about how often.**
- Section 2, step 4: "Jinx flags a candidate at 0.5, where in the benchmark it flags about half of the cross-author duplicates."
- Abstract and Section 4: "at the default threshold it warns on 29% of these duplicates."
The shipped `weights.json` explains the gap. The intercept was shifted so that 0.5 equals the median top-1 logit of AIDev cross-author queries, with weights trained on 200-most-recent queues. So "about half" holds only on AIDev by construction, while in the large repositories the setting the paper promotes gives 29%. A maintainer reading Section 2 will expect the wrong recall. Moving the threshold to 0.3 helps little (35% recall, 30/200 false alarms). Please (a) state which benchmark "about half" refers to; (b) say that the score is a rank-calibrated value, not a probability; and (c) discuss whether a single global threshold makes sense when per-repository false-alarm counts range from 0/25 (sglang) to 6/25 (core, pytorch) in Table 1.

**W3. The model design adds to the main false-alarm source the paper itself identifies.**
- The shipped coefficient for `same_author` is positive (+0.18 standardised). In AIDev, 1,454 of 1,767 duplicate pairs are same-author replacements, so the model learns that same author means duplicate. Section 5 then names "same-author PRs" as "the main source of false alarms". In 19 of 20 large-repository false alarms, the warning points to the same author's series or backport PRs. Fig. 2's #44133 and Fig. 5 both list "same author" as a reason.
- The fix offered (`skip-same-author`) removes exactly the agent "re-opened instead of updated" case the introduction uses as motivation. Its recall cost on that case is not reported: on the cross-author benchmark it is free by construction, and R@1 even rises from 0.72 to 0.75.
- I would like to see same-author replacement recall with and without the option on AIDev (the 1,454 pairs, R@1 0.900 without it). I would also like an ablation that drops or conditions `same_author`, for example only counting it when the base branch differs.

**W4. Fig. 1 and Section 2 describe a signal that the shipped model counts against duplicates.** Fig. 1's Report box shows "- 100% identical lines". Section 2, step 3 lists "identical added lines" as a code signal. But in the shipped `weights.json`, `line_contain` has a negative coefficient (-0.104). Under the v0.1.1+ rule "listed only when its signal raises the pair's score", the "x% of added lines are identical" reason can therefore never appear when added-line overlap is above the training mean of 0.07. The CLI output I ran for #44110 indeed does not list it. Fig. 3 still lists it, which the caption admits is v0.1.0 output. This is a small point, but it matters in a paper whose selling point is faithful explanations. Please update Fig. 1, explain the sign (it is probably collinear with `hunk_overlap`), and consider whether a feature with a negative weight should be shown to users at all. Relatedly, "raises the score" means "above the training mean" because features are standardised. For example, "similar title/description (0.50)" counts as raising the score of a pair whose final score is 0.05 (Fig. 2). That is worth one sentence.

**W5. The precheck "before coding" result is overstated.** The abstract says precheck ranks the duplicate first for "0.67 from the task text alone", and Section 4 says "for 0.67 from the task text before coding". In the artifact (`research/experiments/hotrepos/score_precheck.py`), the `before` mode uses the PR's actual title and description, with its issue links. That text was written when the PR was opened, after coding, and can contain wording that a real pre-coding task prompt would not. It is a proxy for a task description, not one. It is also odd that it scores at least as high as the "after" mode with the real diff (0.66). This should be reworded as "from the PR's title and description without code", or else evaluated on real task or issue text (for example the linked issue body).

**W6. Labels and negatives are weak, and the per-repository sample is small.**
- Positives come from five comment phrases ("duplicate of", "superseded by", "in favor of", "replaced by", "same as"). The paper's own LLM audit judges only 84.3% of the cross-author labels to be true duplicates or replacements, and the human check is pending. With about 16% label noise and a 7.3-point paired gap, the conclusion over the link rule is probably robust, but this should be stated.
- Silver negatives are merged PRs only, 25 per repository (200 in total). Merged PRs are a biased sample of the incoming population: closed-unmerged non-duplicates and still-open PRs are excluded. So "10% of 200 merged PRs" is not the false-alarm rate a maintainer would see on all incoming PRs.
- 20/200 has a Wilson 95% CI of about 6.6–15%, and 1/200 about 0.1–2.8%. Please give these CIs in the text, as Table 2 does.
- The 8 repositories were chosen from a 16-repository scan (`counts.tsv`), but the paper does not state the selection rule. transformers, langchain, llama_index, llama.cpp, ollama, kubernetes and rust were scanned but are not in Table 1.

**W7. Limited novelty compared with the duplicate-PR literature, and the related work is thin.**
- The feature set is essentially INTRUDE [10] plus Li et al. [6] plus a time gap [11], combined with logistic regression. Table 2 shows that Jinx's ranking is statistically the same as the re-implemented INTRUDE+time (+0.3 points, CI -0.7 to +1.6).
- The tool's contribution is the packaging, whole-queue retrieval, template stripping, explanations and precheck. That is fine for a tool track, but the introduction's sentence "Research detectors [4, 6, 8, 10, 11] ... are not packaged as maintained tools" should be checked: INTRUDE was released as a bot in Ren et al.'s work.
- The paper should also position itself against the competing-PR and redundancy literature, and against the duplicate-question and issue-tracker tooling that already ships as GitHub Apps.
- DupHunter [4] and DupLLM [8] are cited but not compared, and there is no sentence on why not.

**W8. The core tool components are not evaluated in isolation.** Template stripping (step 2) is named as a key design choice ("makes unrelated PRs look alike"), yet no number shows its effect. A one-row ablation (with and without `--templates`, R@1 and false alarms) would justify it. The same holds for the shortlist size (20) and the "+k/4 link-sharing" rule. The paper says "Section 4 measures how often" a true duplicate misses the shortlist, but I could not find that number in Section 4.

**W9. Explanations are the claimed contribution, but their benefit is untested.** The paper is candid about this ("Whether the reasons help maintainers is not yet tested"). Still, the title leads with "Explainable". The only evidence is two hand-picked figures and the self-demo in Fig. 3, where all four PRs were opened by the authors. Even a small study would greatly strengthen the paper: 5–10 maintainers or students judging 20 warnings with and without reasons, measuring time and correctness.

**W10. Presentation and format issues.**
- **Page limit.** The main text runs onto page 5: the last two lines of Section 7 ("tests and end-to-end fixtures; user base: none outside the authors yet.") appear above the references. Under the 4+1 rule this may violate the limit.
- **Lessons Learned.** "Reading only the newest 200 open PRs cost 0.47 versus 0.72 Recall@1 ... more than any model change we tried." No model changes are reported, so this cannot be checked.
- **Limitations, first sentence.** "Jinx often misses duplicates that change different files ... (0.72 Recall@1 on the 25 such cross-author pairs, against 0.88 for the link rule)." The sentence does not say which benchmark this is. Also, 0.72 equals the headline overall R@1, so "often misses" is an odd framing.
- **Post-cutoff paragraph.** It reports "each of the 24 warnings". 25% of 55 duplicates plus 7 negatives is about 21, so please explain what 24 counts.
- **Post-cutoff evaluation.** It scores against "the newest 200 open PRs", which is the v0.1.1 path, in a paper about v0.1.2. With a median queue of 5 it barely matters, but say so.
- **Table 1.** The "Queue" column needs a definition: a per-repository median? And the "All 8" value of 2,791 is the median over queries.
- **Weight provenance.** The weights were trained on 200-most-recent queues (per `weights.json`) but are applied to whole queues of up to 10,000. Please state this and comment on any distribution shift.

## 4. Questions for the authors

1. Q1. What is R@1 and the warning rate on the 23 agent-signed queries in Table 1?
2. Q2. On AIDev's 1,454 same-author replacements, what are R@1 and the warning rate with `skip-same-author: "true"`? Did you try a model without `same_author`, or one where same author only counts if the candidate is not the new PR's base branch?
3. Q3. Why is the `line_contain` coefficient negative, and should "identical added lines" be removed from Fig. 1 and Section 2?
4. Q4. In the precheck "before coding" mode, the "task text" is the PR's final title and body. Can you rerun it with the linked issue's text, or the first commit message, as the task?
5. Q5. How often is the true duplicate outside the 20-PR shortlist (the number promised in Section 3, "Limits")? How do R@1 and API calls change with a shortlist of 5, 20 and 50?
6. Q6. What is the effect of template stripping on R@1 and false alarms?
7. Q7. How were the 8 repositories (plus openclaw) chosen from the 16 you scanned?
8. Q8. PR titles and descriptions are fetched today, not as they were at creation time. Could later edits (e.g., "superseded by #N" added afterwards) leak into the text or `mention_ref` features of historical queries? `mention_ref` is forward-only on the new PR, but the new PR's own body can be edited too.
9. Q9. Is the INTRUDE re-implementation validated against the original (e.g., on Ren et al.'s data), and why are DupHunter and DupLLM not compared?

## 5. Concrete changes that would raise my score

1. State in the abstract that the 341-pair benchmark is mostly human duplicates (23 agent-signed), and report the agent subset separately (W1).
2. Make the default-threshold story consistent: fix "about half" in Section 2, call the score rank-calibrated, and give Wilson CIs for 20/200, 1/200 and 55/200 (W2, W6).
3. Add the `skip-same-author` recall cost on same-author replacements and one `same_author` ablation (W3).
4. Update Fig. 1 to the v0.1.2 reasons and explain the negative `line_contain` weight. Replace Fig. 3 with v0.1.2 output if possible (W4).
5. Reword the precheck "before coding / task text alone" claims, or evaluate them on real pre-PR text (W5).
6. Add a small ablation table: template stripping on/off, shortlist size, and shortlist-miss rate (W8).
7. Even a small user study (5–10 people, 20 warnings, with and without reasons) would turn "explainable" from a design goal into a result (W9).
8. Fit the main text within 4 pages, and fix the unverifiable or unclear sentences listed in W10.

With items 1–5 done, which need little new data, I would move to +2. Item 7 would move me further.

## 6. Overall assessment

This is a careful, honest and genuinely usable tool with a strong security and CI design and a reproducible artifact. The whole-queue lesson is valuable for practitioners. The ranking method is not new, though: it matches INTRUDE+time and does not beat a simple link rule on agent PRs. The headline large-repository numbers are mostly about human PRs. The default setting warns on less than a third of true duplicates, while its main false-alarm source is built into the shipped weights. Explainability, the claimed differentiator, is not evaluated, and a few figures and claims are out of date with v0.1.2. I lean to accept for a demo track on the strength of the artifact, but only weakly.

**Score: +1 (weak accept). Confidence: 4.**
