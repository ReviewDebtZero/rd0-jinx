# NAACL 2027 demo video (≤ 2:30, narrated by the first author)

Record the screen at 1920×1080 with large terminal fonts (≥ 20 pt). Narrate in your own voice: ACL 2025 demo chairs
criticised text-to-speech and silent videos. Upload unlisted to YouTube and put the URL in OpenReview and the repo README.

| Time | Screen | Narration |
|---|---|---|
| 0:00–0:15 | vLLM's open-PR list (8,000+ open PRs), then two PRs for the same issue | "Coding agents open many pull requests, and some redo work that is already open. In a repository with thousands of open PRs, a maintainer often reviews a duplicate before noticing it. Jinx warns them first." |
| 0:15–0:40 | `pip install rd0-jinx`; `jinx check new_pr.json --open-queue open_prs.jsonl` in `packages/rd0-jinx/examples` | "Jinx is a pip package and a GitHub Action. It needs no API key and runs on the CPU. Here it compares a new agent PR with the open queue: the top match links to it, touches the same file, and its changed lines overlap. Each reason is a signal that raised the score." |
| 0:40–1:00 | The template-stripped description next to the raw one | "Agent descriptions share checklists and 'Generated with' footers, so unrelated agent PRs look alike. Jinx learns this boilerplate and removes it before comparing text, then adds code overlap and links in a small logistic model." |
| 1:00–1:30 | The 15-line workflow file; open a demo PR that redoes an open PR; the Jinx comment appears; an unrelated PR gets no comment | "Installing the Action is one workflow file. It reads metadata and diffs through the API and never runs the PR's code. It scores every open PR on text and links, fetches files only for the best twenty, and posts one comment. It never closes or blocks a PR." |
| 1:30–1:55 | On a local branch: `jinx precheck --exit-code`, then `jinx precheck --no-diff --title "…" --issue N` | "Agents can run the same check before they open a PR. After coding, precheck uses the branch diff. Before coding, it uses the task title and issue. With --exit-code it exits 1 on a likely duplicate, so one line in AGENTS.md can stop a duplicate." |
| 1:55–2:20 | Table 3 and Figure 4 from the paper | "On 341 duplicates that maintainers closed in eight large repositories, Jinx ranks the right open PR first 72% of the time, seven points above a link-matching rule. It is cautious: at the default threshold it warns on 29% of them, so each warning is worth reading." |
| 2:20–2:30 | Repo URL, `pip install rd0-jinx`, DOI | "Jinx is MIT-licensed on GitHub and PyPI. We have not yet run a user study; try it on your repository." |
