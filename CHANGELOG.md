# Changelog

## v0.1.1 (2026-11-28)

- Reasons: a reason is listed only when its signal raises the pair's score (per-feature contribution > 0).
- Action: PR-controlled text (file names, titles) is Markdown-escaped and @-mentions are broken in the comment.
- Action: pagination stops at the first short page, roughly halving GitHub API calls per run
  (huggingface/transformers: 412 -> 214 calls; openai/codex: 323 -> 163).
- Example workflow runs on `opened` and `reopened` only.
- Action: new `repo` input reads the open queue from another repository (default: the workflow's own). Matches there are linked as `owner/name#N`, the new PR's local `#N` references are ignored, and repository names compare case-insensitively.
- Regression tests for escaping and score-raising reasons and the cross-repository queue (21 tests).

## v0.1.0

- First release: CLI, Python API and GitHub Action.
