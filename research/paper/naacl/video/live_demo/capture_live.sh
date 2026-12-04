#!/usr/bin/env bash
# How live_demo/ was recorded (2026-12-04) on ReviewDebtZero/rd0-jinx with rd0-jinx==0.1.3.
# Issues #49 and #50 ask, in different words, for the same README change.
# Bolt's PR #51 (branch demo/bolt-privacy-docs, "Fixes #49") was open; Patch's branch
# demo/patch-data-docs made the same change for #50 and had no PR yet when precheck ran.
set -euo pipefail
DESC="Adds a Privacy section to the README: Jinx runs in your own CI job, reads PR text and diffs with the workflow token, sends nothing to a third-party service, and never runs PR code."
git log --oneline -1
set +e
GITHUB_TOKEN=$(gh auth token) jinx precheck --base origin/main --issue 50 --body "$DESC" --exit-code --top 2 | tee precheck.txt
echo "exit code: ${PIPESTATUS[0]}"
# Patch's PR #52 ("Fixes #50") was then opened; the Jinx GitHub Action (.github/workflows/jinx.yml,
# pull_request trigger) posted the comment saved in live_demo.json and comment_pr52.png.
