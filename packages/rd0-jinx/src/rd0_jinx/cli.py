from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

from .pr import PR
from .scorer import Detector
from .templates import TemplateModel


def _load(path: str):
    with open(path) as fh:
        raw = fh.read().strip()
    if not raw:
        return []
    if raw[0] in "[{":
        try:
            d = json.loads(raw)
            return d if isinstance(d, list) else [d]
        except json.JSONDecodeError:
            pass
    return [json.loads(x) for x in raw.splitlines() if x.strip()]


def _attach_diff(d: dict, diff_path: str | None) -> dict:
    if diff_path:
        with open(diff_path) as fh:
            d = {**d, "diff": fh.read()}
    return d


def cmd_check(a) -> int:
    t0 = time.perf_counter()
    new = PR.from_dict(_attach_diff(_load(a.new_pr)[0], a.diff))
    queue = [PR.from_dict(d) for d in _load(a.open_queue)]
    if a.skip_same_author and new.author:
        queue = [c for c in queue if c.author.casefold() != new.author.casefold()]
    det = _detector(a)
    thr = det.threshold if a.threshold is None else a.threshold
    matches = det.rank(new, queue, top=a.top)
    return _report(new, matches, thr, len(queue), t0, a)


def _detector(a) -> Detector:
    embedder = None
    if a.embed:
        from .embed import Embedder

        embedder = Embedder(a.embed)
    templates = None
    if a.templates:
        with open(a.templates) as fh:
            templates = TemplateModel.from_json(fh.read())
    return Detector(templates=templates, embedder=embedder)


def _report(new: PR, matches, thr: float, n_queue: int, t0: float, a) -> int:
    ms = (time.perf_counter() - t0) * 1000
    flagged = [m for m in matches if m.score >= thr]
    if a.json:
        print(
            json.dumps(
                {
                    "pr": new.number,
                    "threshold": thr,
                    "ms": round(ms, 1),
                    "matches": [m.to_dict() | {"flag": m.score >= thr} for m in matches],
                },
                indent=2,
            )
        )
    else:
        who = f"PR #{new.number}" if new.number else "Your change"
        print(
            f"{who}: checked {n_queue} open PRs in {ms:.0f} ms. "
            f"{len(flagged)} likely duplicate(s) (score >= {thr:.2f})."
        )
        for m in matches:
            mark = "DUPLICATE?" if m.score >= thr else "          "
            print(f"  {mark} #{m.number}  score {m.score:.2f}  {m.title[:70]}")
            for r in m.reasons:
                print(f"               - {r}")
    return 1 if getattr(a, "exit_code", False) and flagged else 0


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def _origin_repo() -> str:
    url = _git("remote", "get-url", "origin").strip()
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if not m:
        raise SystemExit(f"jinx precheck: cannot read a GitHub repository from origin ({url}); pass --repo")
    return m.group(1)


def _token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not t:
        with contextlib.suppress(FileNotFoundError):
            t = subprocess.run(
                ["gh", "auth", "token"], check=False, capture_output=True, text=True
            ).stdout.strip()
    return t


def cmd_precheck(a) -> int:
    t0 = time.perf_counter()
    title, body, diff = a.title, a.body or "", ""
    if not a.no_diff:
        base = _git("merge-base", a.base, "HEAD").strip()
        diff = _git("diff", "--no-color", "--no-ext-diff", base)
        subjects = _git("log", "--reverse", "--format=%s", f"{base}..HEAD").splitlines()
        if title is None and subjects:
            title = subjects[0]
    if a.issue:
        body += "\n" + " ".join(f"Fixes #{i}" for i in a.issue)
    if not (title or body.strip() or diff):
        raise SystemExit(
            "jinx precheck: nothing to compare; commit your change or pass --title/--body/--issue"
        )
    new = PR.from_dict(
        {
            "number": 0,
            "title": title or "",
            "body": body,
            "diff": diff,
            "user": a.author or "",
            "created_at": datetime.now(timezone.utc),
        }
    )
    det = _detector(a)
    thr = det.threshold if a.threshold is None else a.threshold
    shortlist = a.shortlist if new.files else 0
    try:
        if a.open_queue:
            queue, load = [PR.from_dict(d) for d in _load(a.open_queue)], None
        else:
            from .action import GitHub, pr_from_api

            gh = GitHub(_token(), a.repo or _origin_repo())
            raw = gh.pages("/pulls?state=open&sort=created&direction=desc", a.max_open_prs)
            by = {d["number"]: d for d in raw}
            queue = [PR.from_dict(d) for d in raw]
            load = lambda c: pr_from_api(gh, by[c.number])  # noqa: E731
        if a.skip_same_author and new.author:
            queue = [c for c in queue if c.author.casefold() != new.author.casefold()]
        ranked = det.rank(new, queue, top=len(queue), load=load, shortlist=shortlist)
    except (OSError, ValueError) as e:
        # urllib errors are OSErrors; exit 2 so `--exit-code` callers never read an error as a duplicate (1)
        print(f"jinx precheck: could not read the open PRs: {e}", file=sys.stderr)
        return 2
    shown = ranked[: a.top] + [m for m in ranked[a.top :] if m.score >= thr]
    return _report(new, shown, thr, len(queue), t0, a)


def cmd_learn(a) -> int:
    rows = _load(a.corpus)
    tm = TemplateModel.learn(
        ((d.get("agent", ""), d.get("repo", ""), d.get("body", "")) for d in rows),
        min_share=a.min_share,
        min_repos=a.min_repos,
    )
    with open(a.output, "w") as fh:
        fh.write(tm.to_json())
    print(f"learned {sum(len(v) for v in tm.lines_by_agent.values())} template lines -> {a.output}")
    return 0


def main(argv=None) -> int:
    """Command-line entry point for check, precheck and learn-templates."""
    p = argparse.ArgumentParser(prog="jinx", description="Find likely duplicate PRs in an open-PR queue.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="rank open PRs that may duplicate a new PR")
    c.add_argument("new_pr", help="JSON file with the new PR (GitHub API shape; optional files/diff/agent)")
    c.add_argument("--open-queue", required=True, help="JSON list or JSON-lines file of open PRs")
    c.add_argument("--diff", help="unified diff file for the new PR")
    c.add_argument("--top", type=int, default=5)
    c.add_argument("--threshold", type=float)
    c.add_argument(
        "--embed",
        nargs="?",
        const="sentence-transformers/all-MiniLM-L6-v2",
        help="also use a local embedding model (needs rd0-jinx[embed])",
    )
    c.add_argument("--templates", help="template file from `jinx learn-templates`")
    c.add_argument("--skip-same-author", action="store_true", help="ignore open PRs by the new PR's author")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_check)
    pc = sub.add_parser(
        "precheck",
        help="before opening a PR: compare your branch (or a task) with the repository's open PRs",
    )
    pc.add_argument("--repo", help="owner/name to read open PRs from (default: the origin remote)")
    pc.add_argument(
        "--base", default="origin/main", help="branch your change starts from (default origin/main)"
    )
    pc.add_argument(
        "--no-diff", action="store_true", help="before coding: compare only --title/--body/--issue"
    )
    pc.add_argument("--title", help="what the change does (default: first commit subject on the branch)")
    pc.add_argument("--body", help="longer description of the change or task")
    pc.add_argument("--issue", type=int, action="append", help="issue the change addresses (repeatable)")
    pc.add_argument("--author", help="your GitHub login (used by --skip-same-author)")
    pc.add_argument("--skip-same-author", action="store_true", help="ignore your own open PRs")
    pc.add_argument(
        "--open-queue", help="read open PRs from a JSON/JSON-lines file instead of the GitHub API"
    )
    pc.add_argument("--max-open-prs", type=int, default=10000)
    pc.add_argument("--shortlist", type=int, default=20, help="open PRs whose files are fetched (default 20)")
    pc.add_argument("--top", type=int, default=5)
    pc.add_argument("--threshold", type=float)
    pc.add_argument("--embed", nargs="?", const="sentence-transformers/all-MiniLM-L6-v2")
    pc.add_argument("--templates")
    pc.add_argument("--exit-code", action="store_true", help="exit 1 when a likely duplicate is found")
    pc.add_argument("--json", action="store_true")
    pc.set_defaults(fn=cmd_precheck)
    lt = sub.add_parser("learn-templates", help="learn agent boilerplate lines from a PR corpus")
    lt.add_argument("corpus", help="JSON-lines with agent, repo, body")
    lt.add_argument("-o", "--output", required=True)
    lt.add_argument("--min-share", type=float, default=0.01)
    lt.add_argument("--min-repos", type=int, default=5)
    lt.set_defaults(fn=cmd_learn)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
