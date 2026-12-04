# Changelog

## v0.1.4 (2026-12-04)

- Workflow and docs: the Action runs on `pull_request` (opened, reopened, synchronize), because GitHub now
  blocks `pull_request_target` on public repositories by default.
- Action: on fork PRs, where the token is read-only, a 403 on the comment prints a clear warning and the job
  still passes. Scoring is unchanged from v0.1.3.
- `rd0_jinx.__version__` is read from the installed package, so it matches the release (it said 0.1.2 in v0.1.3).

## v0.1.2 (2026-11-29)

- Action: the whole open queue is compared, not just the 200 most recent PRs. Every open PR (up to
  `max-open-prs`, now 10000) is scored on title, description and links; files are fetched only for the
  `shortlist` best (new input, default 20), which are rescored on code overlap. A dry run on
  vllm-project/vllm (8,286 open PRs) made 104 API calls in 122 s.
- `Detector.rank` and the new `Detector.order` take an optional `load` callback and `shortlist` size for
  this two-stage ranking; without `load` they behave as before.
- Action: new `skip-same-author` input (default `"false"`) leaves the PR author's own open PRs out of the
  queue; `jinx check --skip-same-author` does the same locally.
- Action: a comment from an earlier run is edited to say no likely duplicate remains when a re-run finds none.
- Action: API errors and rate limits print a warning and exit 0, so Jinx never fails a contributor's PR.
- Action: `actions/setup-python` is pinned to a commit SHA.
- CLI: new `jinx precheck` compares a local branch (`git diff` against the merge base and the first commit
  subject) or, with `--no-diff`, a task description and `--issue` links with a repository's open PRs before a
  PR is opened; `--exit-code` exits 1 on a likely duplicate, for agents and pre-push hooks.
- Benchmark: `research/experiments/hotrepos/` (8 large repositories plus openclaw, whole-queue replay).

## v0.1.1 (2026-11-28)

- Reasons: a reason is listed only when its signal raises the pair's score (per-feature contribution > 0).
- Action: PR-controlled text (file names, titles) is Markdown-escaped and @-mentions are broken in the comment.
- Action: pagination stops at the first short page, roughly halving GitHub API calls per run
  (huggingface/transformers: 412 -> 214 calls; openai/codex: 323 -> 163).
- Example workflow runs on `opened` and `reopened` only.
- Action: new `repo` input reads the open queue from another repository (default: the workflow's own). Matches there are linked as `owner/name#N`, only the new PR's references into that repository count, and repository names compare case-insensitively.
- Regression tests for escaping and score-raising reasons and the cross-repository queue (22 tests).

## v0.1.0

- First release: CLI, Python API and GitHub Action.
