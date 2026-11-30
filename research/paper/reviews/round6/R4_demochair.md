# FSE 2027 Tool Demonstrations Review

**Submission:** *Jinx: Explainable Duplicate Warnings for Pull Requests from Coding Agents*  
**Overall Score:** -1 (Weak Reject)  
**Confidence:** 4 / 5  

---

## Summary

This paper presents **Jinx** (`rd0-jinx` v0.1.2), an MIT-licensed GitHub Action and Python CLI tool that flags likely duplicate pull requests (PRs) against a repository's open-PR queue. Jinx strips repeated PR boilerplate, scores open PRs on text, links, and (for a metadata-ranked shortlist of 20+ PRs) code overlap using a shipped logistic regression model trained on AIDev, and posts a single self-updating GitHub comment listing plain-language reasons for each flagged candidate. Release v0.1.2 adds whole-queue shortlisting (up to 10,000 open PRs), a `skip-same-author` option, fail-open API error handling, and a local `jinx precheck` command for checking branches or task descriptions before opening a PR. The paper explicitly separates its tool contribution from a companion empirical study [3] and evaluates v0.1.2 on 341 cross-author duplicates across 8 large repositories (median 2,791 open PRs), 55 post-cutoff agent PR pairs, and historical AIDev queues (Table 2, reused from [3]).

---

## Strengths

1. **Timely problem and genuinely installable, self-contained artifact.** Duplicate PRs on active repositories—accelerated by coding agents—are a real maintainer burden. Inspecting the public artifacts confirms that `pip install rd0-jinx` installs v0.1.2 cleanly, all 32 unit tests in `packages/rd0-jinx/tests` pass in 0.23 s, `jinx check` reproduces Figure 2 on the bundled `examples/` files in 38 ms with zero external API keys, and Zenodo DOI `10.5281/zenodo.24667225` is live and archived as v0.1.2.
2. **Well-engineered GitHub Action security and operational model.** Section 3 and `action.yml`/`action.py` demonstrate strong tool-engineering judgment: `pull_request_target` is used without ever checking out or executing untrusted PR code, PR text is never interpolated into shell steps, rendered comments escape Markdown and break `@`-mentions (`_safe()`), the Action edits a single marker comment in place (clearing it when matches disappear), and API/rate-limit errors fail open so contributor PRs are never blocked. The two-stage shortlist design (104 GET calls for an 8,286-PR queue on `vllm-project/vllm`) is a practical solution to GitHub API limits.
3. **Refreshingly candid reporting and clear scoping against the companion paper.** The "Relation to the companion study" paragraph (Section 1) cleanly delineates the tool paper from [3]. The authors are unusually transparent about limitations: they disclose zero external users, note that Figure 2 is in-sample and Figure 3 is a same-author self-demo, acknowledge that fast dismissal via explanations and agent use of `precheck` are untested, and report honestly where the simple link rule beats Jinx (AIDev Table 2 and post-cutoff agent PRs).
4. **Thoughtful pre-PR workflow (`jinx precheck`).** Extending the same detector to a local branch diff or pre-coding task description (`--no-diff`, `--exit-code`) is a sensible, concrete hook for agentic workflows (`AGENTS.md`).

---

## Weaknesses

1. **The demo video is silent, outdated (v0.1.0), and omits the flagship v0.1.2 features.** For a Tool Demonstrations submission, the video and walkthrough are central evaluation artifacts. Inspecting `https://rd0-jinx.netlify.app/jinx_demo.mp4` shows an 81.5-second, 1080p MP4 with **no audio stream** (video-only with short overlay captions). Worse, it demonstrates **v0.1.0**, not the submitted **v0.1.2**:
   - It shows `Successfully installed rd0-jinx-0.1.0` and v0.1.0 CLI output (including `100% of added lines are identical`, which v0.1.1+ removed).
   - It displays the website showing `v0.1.0`, the old personal repository (`harshuljain13/rd0-jinx@main`), `types: [opened, reopened, synchronize, edited]`, `max-open-prs: "200"` (the exact cap v0.1.2 replaced), and "All 66 strategies" (whereas Section 1 says 67).
   - It does **not** demonstrate `jinx precheck`, `skip-same-author`, or whole-queue shortlisting.
   - Similarly, **Figure 3** in the paper still shows a v0.1.0 Action comment ("v0.1.0 output; since v0.1.1 only reasons that raise the score are listed") from a same-author self-demo PR (#15), and **Appendix A ("Demonstration Walkthrough")** never walks through `jinx precheck` or `skip-same-author`.
2. **Core tool value propositions—"Explainable", "for Coding Agents", and practical recall—are weakly supported.**
   - *Explainability is unvalidated:* The title highlights *Explainable Duplicate Warnings* and Section 1 frames fast maintainer dismissal as the central design goal, yet there is no maintainer study, pilot, or even a small qualitative evaluation of whether the explanations actually speed up triage or reduce false-alarm friction.
   - *Mismatch between title and main evaluation:* The paper targets *Pull Requests from Coding Agents*, yet in the flagship v0.1.2 evaluation (Table 1), "Only 23 of the 341 new PRs carry an agent signature, so these are mostly human duplicates" (p. 3). On actual coding-agent PRs, Jinx trails the simple link rule on AIDev (Table 2: R@1 0.917 vs. 0.936; FA 1.9% vs. 1.2%) and on the 55 post-cutoff agent PR pairs (p. 4: R@1 0.62 vs. 0.64, warning on only 25% of duplicates).
   - *Very low warning recall at the default threshold on large queues:* In Table 1, Jinx ranks 0.72 first and 0.92 in top-5, yet at the default threshold (`0.5`) it warns on only **29%** of cross-author duplicates (and only **35%** even at `0.3`). This gap between strong ranking (0.72 R@1) and weak firing (29% recall) indicates a score-calibration mismatch when moving from small AIDev queues to large repositories, yet the paper offers no diagnosis or practical threshold-calibration workflow for maintainers.
   - *Unvalidated `precheck` adoption:* `precheck` is only evaluated via offline replay, never with a coding agent actually invoking it via `AGENTS.md`.
3. **Evaluation-heavy balance leaves key tool mechanics under-explained.** Nearly 40% of the 4-page main text (Section 4, Tables 1–2, Figure 4) is dense empirical benchmarking, while concrete tool details that belong in a tool-demo paper are missing or unclear:
   - *Template stripping in Action vs. CLI:* Section 2 Step 2 says Jinx learns repeating lines across a repository's PRs, and Appendix A Step 3 demos `jinx learn-templates` + `--templates`. However, `action.yml` exposes no `templates` input; the Action relies on bundled defaults plus `queue_common_lines` over the current open queue. This distinction is never explained.
   - *Why matching signals are suppressed in explanations:* Section 2 Step 4 and Section 4 ("Do the reasons match the score?") note that since v0.1.1 reasons are omitted if their signal lowers the score, removing 23 of 122 reasons (and indeed removing `100% of added lines are identical` from Figure 2 in v0.1.2). A reader is never told *why* a 100% identical-lines match can have a negative contribution in the standardized logistic model (e.g., negative weight from collinearity with `hunk_overlap`/`file_jacc`, or `(x - mean)/scale` centering), nor whether hiding a true 100% line-match reason might confuse maintainers.
   - *Unexplained `openclaw` result:* Page 3 (col. 2) reports `openclaw` separately ("Recall@1 0.82 (link rule 0.75), 0 of 25 warnings") without stating the number of duplicate pairs (`n`) or why it is separated from Table 1.
4. **Formatting, page-limit, and technical/editorial defects.**
   - **Page-limit violation:** Main text (Section 7, *Availability*) overflows by **2 lines onto page 5** ("tests and end-to-end fixtures; *user base*: none outside the authors yet."), exceeding the 4-page main-text limit.
   - **Unfulfilled forward reference:** Section 3 (*Limits*, p. 2) states: "An open PR whose title, description and links do not place it among the shortlist is never compared on code (Section 4 measures how often this happens)." Section 4 **never** reports the shortlist-miss rate (it only reports `In 200`, `R@1`, and `R@5`).
   - **Unnecessary write permission in `pull_request_target` workflow:** Section 3's YAML requests `pull-requests: write`, even though the next paragraph notes comments use the Issues API (`issues: write`). Reading PRs and diffs only requires `pull-requests: read`; requesting unnecessary write scope under `pull_request_target` undermines the least-privilege security argument.
   - **"Dry-run mode" not exposed in the Action:** Section 3 (p. 2) reports API counts "In dry-run mode (no comment posted)", but neither `action.yml` nor `rd0_jinx/action.py` offers a `dry-run` input for maintainers who want to trial Jinx silently.
   - **Rate-limit ceiling on large repos:** Section 3 notes 104 GET calls per PR on `vllm-project/vllm` and a 1,000 calls/hour `GITHUB_TOKEN` limit, which means >9 new PRs/hour would exhaust the token—worth stating explicitly alongside the recommendation not to enable `synchronize`.
   - **Editorial/artifact polish:** CLI flags in Section 3 (p. 2, col. 2) are typeset with en-dashes (`–exit-code`, `–no-diff`, `–issue`) instead of monospace double hyphens (`--`); Appendix A Step 6 cites `Table 2` instead of `Figure 4` for the threshold trade-off; Reference [5] (`AIDev`) has no venue, arXiv ID, or URL; typo "1 of these point" (p. 3, col. 1); and the repository `README.md` still shows v0.1.0 CLI output (`100% of added lines are identical`) and an older Zenodo badge DOI (`10.5281/zenodo.24650026`).

---

## Questions for the Authors

1. **Shortlist miss rate:** Section 3 (*Limits*) promises that Section 4 measures how often a true duplicate fails to make the metadata/links shortlist, but this number is missing. On the 341 large-repository pairs in Table 1, what fraction of true duplicates missed the shortlist of 20 (+ linked PRs)?
2. **Score calibration on large queues:** Why does Jinx rank 72% of Table 1 duplicates first yet only score 29% of them above `0.5` (and 35% above `0.3`)? Is this due to `log_gap_hours`, missing links, or the distribution shift from AIDev? How should a maintainer pick a threshold without labelled history?
3. **Least-privilege permissions:** Does the Action ever write to the Pull Requests API, or can `pull-requests: write` in Section 3 and `README.md` be downgraded to `pull-requests: read`?
4. **Explanation suppression:** Why did `100% of added lines are identical` get suppressed in Figure 2 under v0.1.2's contribution filter (`contrib > 0`)? Does collinearity among the code-overlap features cause negative weights or negative centered contributions on legitimate matches?
5. **`openclaw` sample size:** How many duplicate pairs were evaluated in `openclaw` (p. 3, col. 2), and why was it reported separately from Table 1?

---

## Concrete Changes That Would Raise My Score

1. **Re-record a narrated v0.1.2 demo video and align Figure 3 + Appendix A.** Replace the silent 81-second v0.1.0 clip with a 3–4 minute narrated screencast demonstrating v0.1.2 end to end: `pip install rd0-jinx`, `jinx check`, `jinx precheck` (both branch diff and `--no-diff`), a live v0.1.2 Action comment (updating Figure 3 to v0.1.2 output), and `skip-same-author` / threshold tuning. Add `precheck` and `skip-same-author` to Appendix A and fix the `Table 2` -> `Figure 4` reference.
2. **Fix the 4-page main-text overflow and the unfulfilled forward reference.** Tighten Section 4 (moving secondary AIDev details to [3]) so Section 7 fits cleanly on page 4, and report the actual shortlist-miss rate promised by Section 3 (plus `n` and rationale for `openclaw`).
3. **Add lightweight user/agent validation of the tool's core UX claims.** Even a small maintainer pilot (or a structured blind triage check measuring whether Jinx's explanations speed up dismissing false alarms like Figure 5) and a small live test of a coding agent running `jinx precheck` from `AGENTS.md` would substantially strengthen the Tool Demonstrations contribution.
4. **Address the operating-point / calibration gap and Action polish.** Explain why default-threshold recall is 29% on large repos and provide concrete threshold guidance (or a `dry-run: "true"` Action input so maintainers can observe scores before posting comments). Downgrade `pull-requests: write` to `pull-requests: read` if unused, clarify how template stripping differs between the Action and CLI, fix the en-dash CLI flags (`--exit-code`, `--no-diff`, `--issue`), complete Reference [5], and sync the `README.md` Zenodo badge and CLI output with v0.1.2.
