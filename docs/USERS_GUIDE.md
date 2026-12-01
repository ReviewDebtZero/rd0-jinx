# Jinx user guide

Reference for `rd0-jinx`: the GitHub Action inputs, the `jinx` CLI, the Python API, learning templates
from your own PRs, and a documentation-based comparison with other tools. The short version is in the
[README](../README.md).

## As a GitHub Action

```yaml
- uses: ReviewDebtZero/rd0-jinx@v0.1.2
  with:
    threshold: ""        # empty = bundled default (0.5); lower catches more, with more false alarms
    max-open-prs: "10000" # open PRs compared against (listed 100 per API call)
    shortlist: "20"       # best text/link matches whose files are fetched and compared
    top: "3"
    embed: "false"       # "true" adds MiniLM (installs PyTorch on every run)
    repo: ""             # empty = this repository; "owner/name" compares against that repo's open PRs
    skip-same-author: "true"   # default: leaves out the PR author's own open PRs (stacked or backport series)
```

The comment is posted once and edited in place on later runs; if a later run finds no match above the
threshold, the comment is changed to say so. To re-check on every push, keep `synchronize` in the workflow's
`types` (one run, about 110 API calls on an 8,000-PR queue, per push). If the GitHub API fails or the
token runs out of calls, Jinx prints a warning and the job still succeeds, so it never fails a contributor's PR.

On large repositories the default threshold is cautious: on 341 maintainer-labelled duplicates from eight
busy repositories Jinx ranked the right PR first for 72% but scored it above 0.5 for 29%. Most warnings on
PRs with no duplicate pointed to the same author's follow-up or backport PRs; `skip-same-author` (on by default)
removes those, at the cost of missing an author who reopens the same change as a new PR.

Jinx lists up to `max-open-prs` open PRs and scores every one on title, description and links. It then
fetches the changed files of only the `shortlist` best of them and rescores those on code overlap, so a run
costs about one API call per 100 open PRs plus `shortlist` + 1 file listings (about 110 calls for an
8,000-PR queue). A repository's `GITHUB_TOKEN` allows 1,000 calls per hour.

`repo` only changes where the open queue is read from. The new PR is read from, and the comment is posted
on, the repository running the workflow, so the token never needs write access to `repo`. Reading a public
`repo` with the default `GITHUB_TOKEN` counts against that token's hourly API limit.
Matches in another repository are linked as `owner/name#N`. Only the new PR's references into `repo`
(`owner/name#N` or its PR/issue URLs) count as links; a bare `#N` points into this repository. The comment lists queue PR numbers and match reasons, so do
not point a public repository's workflow at a private `repo` with a token that can read it.

## Command line

```bash
pip install rd0-jinx            # adds the `jinx` command
pip install "rd0-jinx[embed]"   # optional local MiniLM model (installs PyTorch)

jinx check packages/rd0-jinx/examples/new_pr.json \
  --open-queue packages/rd0-jinx/examples/open_prs.jsonl --top 2
```

Input uses the GitHub API's JSON shape (`number`, `title`, `body`, `user.login`, `created_at`). The optional
fields are `diff` (unified diff text), `files`, `agent` and `linked_issues`. The queue can be a JSON list or
a JSON-lines file.

| Flag | What it does |
|---|---|
| `--top N` | List at most N candidates |
| `--threshold X` | Flag only scores >= X (default 0.5) |
| `--json` | Machine-readable output |
| `--embed` | Also use the local MiniLM text model (needs `[embed]`) |
| `--templates FILE` | Use templates learned from your own PRs |

## Before you open a PR: `jinx precheck`

Run it on your branch (or as an agent's last step before `gh pr create`). It reads the open PRs of the
repository from the GitHub API (token from `GITHUB_TOKEN`, `GH_TOKEN` or `gh auth token`) and compares
`git diff $(git merge-base origin/main HEAD)` and your first commit subject with all of them, with the
same two-stage ranking as the Action.

```bash
jinx precheck                                  # after coding: branch diff + commit subject
jinx precheck --issue 123 --exit-code          # also counts PRs that link issue 123; exit 1 on a match
jinx precheck --no-diff --title "Add Granite 4 tool parser" --issue 123   # before coding: task text only
```

| Flag | What it does |
|---|---|
| `--repo owner/name` | Repository to read open PRs from (default: the `origin` remote) |
| `--base REF` | Branch the change starts from (default `origin/main`) |
| `--no-diff` | Before coding: compare only `--title`, `--body` and `--issue` |
| `--issue N` | Issue the change addresses (repeatable) |
| `--author LOGIN --skip-same-author` | Ignore your own open PRs |
| `--open-queue FILE` | Read open PRs from a file instead of the API |
| `--exit-code` | Exit 1 when a likely duplicate is found (2 if the open PRs cannot be read) |

Before coding there is no code to compare, so only titles, descriptions and links count; on the
large-repository benchmark this mode is weaker (see `research/experiments/hotrepos/`). A line for `AGENTS.md`:

```text
Before opening a PR, run `jinx precheck --exit-code`. If it reports a likely duplicate, stop and
comment on that PR instead of opening a new one.
```

## Python API

```python
from rd0_jinx import PR, Detector

new = PR.from_dict(new_pr_json)                      # GitHub API JSON shape
queue = [PR.from_dict(d) for d in open_prs_json]

det = Detector()                                     # ships with trained weights
for m in det.rank(new, queue, top=3):
    if m.score >= det.threshold:
        print(m.number, round(m.score, 2), m.reasons)
```

## How it works, in detail

1. **Remove template text.** The template lines were learned from 361k agent PRs in AIDev; lines repeated
   across the current queue are removed too.
2. **Compare the code:** shared files, overlapping changed line ranges, identical added lines.
3. **Check links:** the same linked issue, or the new PR mentioning the other one.
4. **Add context:** the same author, and the time gap between the PRs.
5. **Combine** these with a small logistic model. The shipped weights are in
   `packages/rd0-jinx/src/rd0_jinx/data/weights.json` (lexical) and `weights_emb.json` (`--embed`), trained on
   all 4,832 AIDev queue queries by `research/experiments/bench_v2/train_package_weights.py`.

## Learn templates for your own PRs

```bash
jinx learn-templates corpus.jsonl -o my_templates.json   # JSON-lines with agent, repo, body
jinx check new.json --open-queue open.jsonl --templates my_templates.json
```

## Where Jinx sits in the market

We read the full public documentation of every major AI review tool in November 2026, looking for duplicate,
similar or related **pull request** detection. The AI reviewers answer a different question — *is this code any
good?* — and none of them answers *is this PR already open somewhere else?* Where duplicate detection exists at
all, it is for **issues**.

| Tool | Kind | Warns a PR duplicates an **open PR** | Explains why | Reads the diff | No API key | Stays in your CI | Price |
|---|---|:---:|:---:|:---:|:---:|:---:|---|
| **Jinx** | duplicate-PR detector | ✅ | ✅ | ✅ | ✅ | ✅ | Free, MIT |
| CodeRabbit | AI reviewer + triage | 🟡 | ✅ | ✅ | ❌ | ❌ | $24–72/dev/mo · free on public repos |
| Greptile | AI reviewer | ❌ | ✅ | ✅ | ❌ | 🟡 | ~$30/seat/mo or $1/review credit |
| Graphite Diamond | AI reviewer | ❌ | ✅ | ✅ | ❌ | ❌ | $20–40/user/mo |
| GitHub Copilot review | AI reviewer | ❌ | ✅ | ✅ | ❌ | ❌ | Paid Copilot plan |
| Qodo Merge / PR-Agent | AI reviewer | ❌ | ✅ | ✅ | ❌ | 🟡 | Free tier + paid |
| contrib-guard | duplicate-PR bot | ✅ | ❌ | ❌ | ✅ | ✅ | Free, open source |
| Simili-bot | duplicate-PR bot | ✅ | 🟡 | ❌ | ❌ | ❌ | Needs a paid embedding key |
| GitHub, out of the box | platform | ❌ | ❌ | ❌ | ✅ | ✅ | Free |

<details>
<summary><b>What the 🟡 and ❌ actually mean</b></summary>

- **CodeRabbit** — Duplicate detection is a documented feature for *issues* ("Issue Enrichment"). For PRs, Triage
  surfaces *close candidates* for superseded PRs, and "Related PRs" lists merged and open PRs that touched the
  same code as reviewer context. Neither is a duplicate alarm raised on a newly opened PR.
- **Qodo Merge / PR-Agent** — ships `/similar_issue`, using embeddings and a vector database. Nothing equivalent
  exists for pull requests.
- **Greptile, Graphite, Copilot, Ellipsis, Sourcery, Dosu** — we searched each vendor's full docs for
  duplicate / similar PR / related PR and found no such feature. That is not proof no hidden feature exists.
- **Self-hosting** — Greptile offers bring-your-own-LLM self-hosting on Enterprise only; Qodo has a self-hosted
  tier. Neither keeps the default path inside your CI the way Jinx does.

Full audit, with the doc URL behind every cell: [`research/docs/commercial_tools_comparison.md`](research/docs/commercial_tools_comparison.md).
</details>

> [!IMPORTANT]
> This table is about **what each tool is built to do**, read from its own documentation. We have **not**
> benchmarked the commercial tools head to head — that needs paid accounts on live repositories. Nothing here
> says Jinx reviews code better than CodeRabbit or Greptile. It does not. It answers a question they do not ask.

### Or from the command line

```bash
pip install "git+https://github.com/ReviewDebtZero/rd0-jinx#subdirectory=packages/rd0-jinx"   # adds the `jinx` command
pip install "rd0-jinx[embed] @ git+https://github.com/ReviewDebtZero/rd0-jinx#subdirectory=packages/rd0-jinx"   # optional local MiniLM model

jinx check packages/rd0-jinx/examples/new_pr.json \
  --open-queue packages/rd0-jinx/examples/open_prs.jsonl --top 2
```

Input uses the GitHub API's JSON shape (`number`, `title`, `body`, `user.login`, `created_at`). The optional
fields are `diff` (unified diff text), `files`, `agent` and `linked_issues`. The queue can be a JSON list or a
JSON-lines file.

| Flag | What it does |
|---|---|
| `--top N` | List at most N candidates |
| `--threshold X` | Flag only scores ≥ X (default 0.5) |
| `--json` | Machine-readable output |
| `--embed` | Also use the local MiniLM text model (needs `[embed]`) |
| `--templates FILE` | Use templates learned from your own PRs |

### From Python

```python
from rd0_jinx import PR, Detector

new = PR.from_dict(new_pr_json)                  # GitHub API JSON shape
queue = [PR.from_dict(d) for d in open_prs_json]

det = Detector()                                 # ships with trained weights
for m in det.rank(new, queue, top=3):
    if m.score >= det.threshold:
        print(m.number, round(m.score, 2), m.reasons)
```

1. **Remove template text.** The template lines were learned from 361k agent PRs in AIDev; lines repeated across the current queue are removed too.
2. **Compare the code:** shared files, overlapping changed line ranges, identical added lines.
3. **Check links:** the same linked issue, or the new PR mentioning the other one.
4. **Add context:** the same author, and the time gap between the PRs.
5. **Combine** these with a small logistic model. The shipped weights are in `packages/rd0-jinx/src/rd0_jinx/data/weights.json` (lexical) and `weights_emb.json` (`--embed`), trained on all 4,832 AIDev queue queries by `research/experiments/bench_v2/train_package_weights.py`.

### Learn templates for your own PRs

```bash
jinx learn-templates corpus.jsonl -o my_templates.json   # JSON-lines with agent, repo, body
jinx check new.json --open-queue open.jsonl --templates my_templates.json
```

