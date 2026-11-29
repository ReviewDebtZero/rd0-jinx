# Changelog

## Unreleased

- Action: the whole open queue is compared, not just the 200 most recent PRs. Every open PR (up to
  `max-open-prs`, now 10000) is scored on title, description and links; files are fetched only for the
  `shortlist` best (new input, default 20), which are rescored on code overlap. A dry run on
  vllm-project/vllm (8,286 open PRs) made 104 API calls in 122 s.
- `Detector.rank` and the new `Detector.order` take an optional `load` callback and `shortlist` size for
  this two-stage ranking; without `load` they behave as before.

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
