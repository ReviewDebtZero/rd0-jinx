export const REPO = "https://github.com/ReviewDebtZero/rd0-jinx";
export const PIP_INSTALL = "pip install rd0-jinx";
export const AIDEV = "https://huggingface.co/datasets/hao-li/AIDev";
export const VERSION = "v0.1.4";
export const DOI = "10.5281/zenodo.24827632";
export const VIDEO = "https://drive.google.com/file/d/1tmFgqIymPChamtY_97sn7B7a9pKOZYUo/view";

export const PAPERS = {
  naacl: `${REPO}/blob/main/research/paper/naacl/main.pdf`,
  empirical: `${REPO}/blob/main/research/paper/empirical/main.pdf`,
  tooldemo: `${REPO}/blob/main/research/paper/tooldemo/main.pdf`,
  report: `${REPO}/blob/main/research/experiments/report/REPORT.md`,
  dataCard: `${REPO}/blob/main/research/docs/DATA_CARD.md`,
  marketNotes: `${REPO}/blob/main/research/docs/commercial_tools_comparison.md`,
};

/** The agents whose PRs the template stripper was trained on. */
export const AGENTS = ["Copilot", "Codex", "Devin", "Claude Code", "Cursor", "Jules"];

export const ACTION_YAML = `name: jinx
on:
  pull_request:
    types: [opened, reopened, synchronize]
permissions:
  contents: read
  pull-requests: write
  issues: write
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: ReviewDebtZero/rd0-jinx@v0.1.4
        with:
          threshold: ""      # empty = bundled default (0.5)
          top: "3"
          embed: "false"     # "true" adds MiniLM (installs PyTorch)`;

export const CLI_OUTPUT = `$ jinx check new_pr.json --open-queue open_prs.jsonl --top 2

PR #44134: checked 19 open PRs in 12 ms. 1 likely duplicate(s) (score >= 0.50).
  DUPLICATE? #44110  score 1.00  refactor(tvp): use capture_outputs for output tracing
               - one PR links to the other (#44110)
               - shares 1 of 1 changed files (src/transformers/models/tvp/modeling_tvp.py)
               - 100% of changed line ranges overlap
               - 100% of added lines are identical
               - similar title/description after removing agent template text (0.92)
             #44133  score 0.05  refactor(poolformer): use capture_outputs for output tracing
               - similar title/description after removing agent template text (0.50)
               - same author (possible re-opened or replacement PR)`;

/** Real `jinx precheck` output from the live demo (research/paper/naacl/video/live_demo/precheck.txt). */
export const PRECHECK_OUTPUT = `$ jinx precheck --base origin/main --issue 50 --body "$DESC" --exit-code --top 2
Your change: checked 2 open PRs in 1096 ms. 1 likely duplicate(s) (score >= 0.50).
  DUPLICATE? #51  score 0.88  docs: add a Privacy section to the README
               - shares 1 of 1 changed files (README.md)
               - 100% of changed line ranges overlap
               - similar title/description after removing agent template text (0.48)
             #48  score 0.00  NAACL paper: larger-model result and two-checkpoint framing; presenter
               - weak match
$ echo $?
1`;
