# Review: "Jinx: Explainable Duplicate Warnings for Pull Requests from Coding Agents"

FSE 2027 Tool Demonstrations. Reviewer expertise: maintainer of a large open-source project; I build GitHub Actions and bots.

**Overall score: +1 (weak accept)**
**Confidence: 4 (high)**

## Summary

Jinx is a GitHub Action and CLI (PyPI `rd0-jinx`, MIT). It compares a new PR with the repository's open PRs and posts one comment that lists likely duplicates, each with short reasons (shared files, overlapping changed line ranges, shared issue or reference, similar text). A logistic regression over 12 hand-built features gives the score. The weights were trained on AIDev agent PR pairs and ship with the package. It runs on the runner CPU and needs no LLM API. v0.1.2 adds three things. The Action now lists the whole open queue and fetches code only for a shortlist of 20 (plus up to 5 that share a link). A `jinx precheck` command runs before a PR is opened. A `skip-same-author` option is added. The evaluation has three parts:

- 341 maintainer-labelled cross-author duplicates from 8 large repositories (Table 1): R@1 0.72 against 0.65 for a link rule, and warnings on 20/200 silver negatives against 55/200 for the link rule.
- The AIDev historical benchmark, reused from a companion study [3] (Table 2): R@1 0.917 against 0.936 for the link rule, and 1.9% false alarms against 4.5–5.5% for three bots.
- A small post-cutoff replay and a replay of precheck.

## Assessment of the artifact (what I checked)

- `pip install rd0-jinx==0.1.2` installs cleanly. It has no runtime dependencies, and the MiniLM extra is optional. The walkthrough command in Appendix A reproduces Fig. 2 exactly: "checked 19 open PRs in 12 ms", #44110 at 1.00, #44133 at 0.05.
- The package's 32 tests pass in 0.2 s.
- `jinx precheck --repo openai/codex --no-diff --title ...` worked against the live API: 158 open PRs in about 1.4 s.
- `action.yml` and `action.py` match the security claims in Section 3. The setup-python step is pinned to a SHA. The package is installed from `github.action_path`, not from the PR. Shell steps interpolate only `inputs.*`. The PR's code is never checked out. All API errors are caught in `main()`, so the job succeeds. Text the PR controls (file names) is escaped for Markdown, and `@` is broken in the comment, which stops mention spam and markup injection. That is good practice, and the paper does not mention it.
- The tags v0.1.0–v0.1.2 exist, and PyPI has all three versions. The demo video URL returns 200. I could not load the Zenodo record from my environment (HTTP 403, probably bot blocking), so I did not verify what the DOI archives.

Overall, the artifact is real and installable, and on the security side it is more careful than most duplicate bots I have looked at. That is the main reason I lean towards accepting.

## Strengths

1. **Usable, low-risk deployment model.** It is CPU-only, has no API keys, never runs PR code, never closes, labels or blocks a PR, edits one comment in place, and fails open. These are the properties a maintainer checks before adding a `pull_request_target` workflow. The paper also says honestly that tags can move and that users should pin to a SHA.
2. **Honest reporting.** The paper says where the simple baseline wins (link rule on AIDev: 0.936 vs 0.917 R@1, 1.2% vs 1.9% false alarms, better at strict budgets in Fig. 4). It says Fig. 2 is in-sample and that Fig. 5 is a real false alarm. It says the explanations are untested and that there are no users outside the authors. This is rare and welcome.
3. **The large-repository evaluation fixes a real deployment bug.** It shows that reading only the newest 200 open PRs (v0.1.1) cost 0.47 vs 0.72 R@1. The shortlist design keeps vllm (8,286 open PRs) at 104 API calls. This is the most useful lesson in the paper for people who build similar bots.
4. **Explanations are tied to the model.** Since v0.1.1, a reason is shown only when its feature raises the score (Section 4, "Do the reasons match the score?"). This avoids the common failure where a bot lists reasons that did not drive its decision.

## Weaknesses

1. **On the agent benchmark, the trivial baseline is at least as good.** The title and abstract frame Jinx around coding-agent PRs. On the agent-PR benchmark (Table 2), the link rule beats Jinx on both R@1 (0.936 vs 0.917) and false alarms (1.2% vs 1.9%). Jinx's ranking gain over the INTRUDE re-implementation is "+0.3 points (paired CI -0.7 to +1.6)", which is no measurable gain. Jinx wins clearly only on the large-repository set (Table 1). But the paper itself says "Only 23 of the 341 new PRs carry an agent signature, so these are mostly human duplicates." So the headline win is on human duplicates, and the agent-specific claim in the title rests on a benchmark where Jinx does not win. A tool paper does not need to beat every baseline. But the abstract should say plainly that on agent PRs the value is the code-level explanations, not better detection.

2. **At the default threshold, few true duplicates get a warning, and the paper is inconsistent about how many.** Section 2 says: "Jinx flags a candidate at 0.5, where in the benchmark it flags about half of the cross-author duplicates." Section 4 and the abstract report that it "warns on only 29% of the duplicates" (large repositories), and the post-cutoff replay "flags 25% of the duplicates". `weights.json` explains the "half": the intercept was shifted so that 0.5 equals the median top-1 logit of AIDev cross-author queries. So "about half" holds only in-sample on AIDev. Please state the deployed rate (25–29%) wherever the threshold is introduced. As a maintainer, I care that roughly 7 in 10 known duplicates get no comment.

3. **There is no precision at a realistic base rate, and the negative sample is small and easy.** The false-alarm figures come from 25 merged PRs per repository (200 in total), "not checked by hand". Merged PRs are the easiest negatives. Closed-unmerged PRs and PRs that were never labelled are where unlabelled duplicates and near-duplicates live. With 20/200 silver warnings and 29% duplicate coverage, a repository where 3% of new PRs are cross-author duplicates would get about 0.29×0.03 ≈ 0.009 true warnings and 0.10×0.97 ≈ 0.097 false ones per PR. That means about 9 of 10 comments would be false alarms. With `skip-same-author`, the paper reports 1/200 silver warnings (95% CI roughly 0.01%–2.8%). But it does not report the duplicate warning rate at the default threshold with that option, so I cannot work out precision for the configuration the paper recommends. Please add: (a) the duplicate warning rate at the default threshold with `skip-same-author`, (b) precision for an assumed or measured base rate, and (c) a larger negative sample that includes closed-unmerged PRs.

4. **The model puts positive weight on same-author, and that drives the main false alarm.** In the shipped `weights.json`, `same_author` has coefficient +0.18 (and `same_agent` −0.12). This makes sense for AIDev, where 1,454 of the 1,767 positive pairs are same-author replacements. But it is exactly why follow-up and stacked PRs get flagged (Fig. 5 lists "same author (possible re-opened or replacement PR)" as a reason that raises the score). The paper calls same-author PRs "the main source of false alarms" and offers an opt-in filter that is off by default. A cross-author model, or a different weight when the authors differ, looks like an obvious and cheap fix. It is worth either doing it or explaining why not. Also, `weights.json` says the model was trained on queues of "open PRs only, 200 most recent", but v0.1.2 scores the whole queue (median 2,791 in Table 1). The paper should say whether this train/deploy mismatch matters. For example, `log_gap_hours` has a negative weight, so old open PRs in long queues are penalised.

5. **Precheck as an agent gate is weak and has an exit-code problem.** The before-coding precheck "warns on 10% of the duplicates and 17 of the 200 silver negatives" (8.5%). With `--exit-code` used as the paper suggests ("lets an agent stop before `gh pr create`"), an agent would be stopped on non-duplicates almost as often as on duplicates. I also found that `jinx precheck --exit-code` returns 1 both when it finds a duplicate and when the API call fails. For example, `--repo nonexist-zz/nope` gives exit 1 with an uncaught `HTTPError`. An agent told "stop if precheck exits non-zero" would therefore stop on rate limits and network errors. This contradicts the fail-open principle the paper gives for the Action ("A CI check must not get in the way"). Please use a separate exit code for errors (e.g. 2), or fail open.

6. **API budget on busy repositories is understated.** The paper reports 104 GET calls and 122 s on vllm, and notes the 1,000 calls/hour per-repository `GITHUB_TOKEN` limit. That is about 10% of the shared hourly budget per opened PR. Other workflows in the same repository share that budget. A burst of 10 PRs, which is common when a bot or agent opens a series, would use the whole budget for an hour. Because the Action fails open, other workflows are the ones that suffer. Please give per-PR call counts as a function of queue size and recommend `max-open-prs`, a `concurrency:` group, or caching the open-queue listing between runs.

7. **Explanations are the stated contribution, but they are not evaluated.** The title says "Explainable", and the design goal is fast dismissal. The paper says "we have not yet tested whether the reasons help maintainers". Section 4 checks only that the reasons match the score. For a demo track, I do not expect a user study. But even a small annotation would help: for N warnings, did the reasons let an annotator decide correctly without opening the diffs, and how long did it take? Without this, "explainable" is a feature description, not a supported claim.

8. **The evaluation depends heavily on an unpublished companion study by the same authors.** Table 2, Fig. 4, the bot re-implementations ("exact port", "re-implemented PRSense") and the 84.3% LLM label audit all come from [3], which is "under review". Reviewers cannot check how the bots were ported or how the silver negatives in Table 2 were built. The label audit was done by an LLM, and "a human check is pending". I accept this for a demo paper, but the release should include the benchmark scripts and data needed to rebuild Tables 1 and 2. Please state in the paper exactly which scripts and data are included.

9. **Smaller issues.**
   - Section 3 says that an open PR outside the text-and-link shortlist "is never compared on code (Section 4 measures how often this happens)". Section 4 does not give this number.
   - Fig. 3 is "v0.1.0 output" in a paper about v0.1.2. Its reason list is the old one, before the v0.1.1 rule that a reason is shown only when it raises the score. Please replace it with a v0.1.2 comment.
   - Fig. 5's caption names giselle #904, but the command output shows "#901 score 0.59". Please make clear which PR is the new one and which is the candidate.
   - "Jinx's Recall@1 is +0.3 points from INTRUDE + time" is unclear. It should say "0.3 points above".
   - Table 1 gives FA as counts out of 25 per repository, so per-repository rates are very noisy (one PR = 4 points). The paper says so, but the table invites per-repository comparison anyway.
   - Section 2 says the Action posts "one comment" and later runs edit it. But marker comments are searched only in the first 300 PR comments (`gh.pages(..., 300)`). On very long threads with `synchronize` enabled, a second comment could be posted. This is minor.
   - The example workflow requests both `pull-requests: write` and `issues: write`. As far as I know, `pull-requests: write` alone is enough for the issue-comments endpoint on a PR. If so, the paper should not say `issues: write` is needed.
   - `main()` defaults `INPUT_EMBED` to "true" while `action.yml` defaults to "false". This does no harm through the Action, but anyone who runs the module directly gets MiniLM silently.

## Questions for the authors

1. At the default threshold with `skip-same-author: "true"`, what share of the 341 duplicates gets a warning? What is your estimate of the precision of a posted comment on a typical large repository?
2. Did you try a model without `same_author` (or one trained only on cross-author pairs) for the default cross-author setting? What happens to R@1 and to the silver warnings?
3. The shipped weights were trained on 200-most-recent queues, but v0.1.2 scores queues of thousands. Did you retrain on whole queues, and does it change Table 1?
4. How often is the true duplicate dropped by the text-and-link shortlist before code is compared (Section 3 says "Section 4 measures how often this happens", but I could not find the number)?
5. Why do silver negatives include only merged PRs? How do warning rates change on closed-unmerged PRs with no duplicate comment?
6. Will precheck use a separate exit code for errors, so agents do not stop on API failures?
7. What exactly does the Zenodo record archive: the code only, or also the benchmark data and scripts for Tables 1 and 2?

## Concrete changes that would raise my score

1. Reframe the abstract and introduction: say plainly that on agent PRs (Table 2) the link rule matches or beats Jinx's ranking and false alarms, and that Jinx's added value there is code-level reasons and packaging. Keep the large-repository gain as the main detection result, and say it is mostly human duplicates.
2. Fix the "about half" vs 29% inconsistency, and report the duplicate warning rate and the precision of a posted comment at a stated base rate, including with `skip-same-author`.
3. Strengthen the negatives: more than 25 per repository, include closed-unmerged PRs, and have a human check at least the PRs that got a warning.
4. Fix or justify the positive `same_author` weight (e.g. a cross-author model, or turn `skip-same-author` on by default and handle reopened PRs some other way).
5. Make `precheck --exit-code` fail open, or use a separate exit code on errors. Report precheck false alarms next to its warning rate on duplicates, and drop or qualify the claim that it can be used as an agent gate.
6. Add a small annotation study of the explanations (even 30–50 warnings, two annotators). This would turn "explainable" into a supported claim.
7. Replace Fig. 3 with a v0.1.2 comment, fix the Fig. 5 numbering, and add guidance on the API budget (calls per PR vs queue size, `concurrency:`, `max-open-prs`).
8. Release and point to the scripts and data that rebuild Tables 1 and 2 without the companion paper.

## Recommendation

This is a careful, installable, safe-by-design tool with an unusually honest evaluation, and it fits a demonstrations track. My main reservations: the detection advantage on agent PRs is not shown (the link rule ties or wins); at the shipped default most warnings would likely be false alarms in a real repository, and only about 3 in 10 duplicates get a warning; and the "explainable" claim is not evaluated. Weak accept. Most of the fixes above are changes to the text or small extra analyses, and they would move me to accept.
