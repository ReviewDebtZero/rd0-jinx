"""GitHub Action entry point: comment on a newly opened PR when likely duplicates are open.

Uses only the GitHub REST API with the workflow's GITHUB_TOKEN. No LLM or paid API calls."""

from __future__ import annotations

import dataclasses
import json
import os
import re
import sys
import urllib.error
import urllib.request

from .pr import PR
from .scorer import Detector

MARKER = "<!-- rd0_jinx:v1 -->"
API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
SHORTLIST = 20
CLEARED = "**Jinx:** no likely duplicate open PR any more (checked again after this PR or the queue changed)."


class GitHub:
    def __init__(self, token: str, repo: str):
        self.token, self.repo = token, repo

    def call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(
            f"{API}/repos/{self.repo}{path}",
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
        )
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"null")

    def pages(self, path: str, limit: int):
        out, page = [], 1
        while len(out) < limit:
            sep = "&" if "?" in path else "?"
            batch = self.call("GET", f"{path}{sep}per_page=100&page={page}")
            if not batch:
                break
            out.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return out[:limit]


def _write(gh: GitHub, method: str, path: str, body: dict) -> None:
    """Post or edit the comment; a read-only token (fork PRs under `pull_request`) only gets a warning."""
    try:
        gh.call(method, path, body)
    except urllib.error.HTTPError as e:
        if e.code != 403:
            raise
        print(
            "::warning::rd0_jinx: this token cannot comment here (fork PRs get a read-only token); see the job summary"
        )


def pr_from_api(gh: GitHub, d: dict) -> PR:
    files = gh.pages(f"/pulls/{d['number']}/files", 300)
    diff = "".join(f"diff --git a/{f['filename']} b/{f['filename']}\n{f.get('patch') or ''}\n" for f in files)
    return PR.from_dict({**d, "diff": diff, "files": [f["filename"] for f in files]})


_MD = str.maketrans({c: "\\" + c for c in "\\`*_[]()<>#|!~"})


def _safe(text: str) -> str:
    """Escape Markdown and break @-mentions so PR-controlled text (file names, titles) cannot inject markup."""
    return " ".join(text.split()).translate(_MD).replace("@", "@\u200b")


_REF = re.compile(
    r"(?<![\w.-])(?:(?:https?://github\.com)?/([\w.-]+/[\w.-]+)/(?:pull|issues)/\d+|([\w.-]+/[\w.-]+)#(\d+)|#\d+)\b"
)


def _refs_into(text: str, repo: str) -> str:
    """Keep references into `repo` and blank the number of all others (local `#N`, other repos)."""

    def keep(m: re.Match) -> str:
        url_repo, ref_repo, n = m.groups()
        if (url_repo or ref_repo or "").casefold() != repo.casefold():
            return (
                m.group(0).rstrip("0123456789") + "_"
            )  # keeps the words; a closing keyword cannot bind past it
        return m.group(0) if url_repo else f"#{n}"

    return _REF.sub(keep, text)


def render(new: PR, matches, threshold: float, repo: str = "") -> str:
    """`repo` qualifies the links when the queue lives in another repository."""
    rows = [m for m in matches if m.score >= threshold]
    lines = [MARKER, f"**Jinx:** this PR may duplicate {len(rows)} open PR(s).", ""]
    for m in rows:
        lines.append(f"- {repo}#{m.number} (score {m.score:.2f}): " + "; ".join(_safe(r) for r in m.reasons))
    lines += ["", "_Automated hint, not a decision. A maintainer should confirm before closing anything._"]
    return "\n".join(lines)


def run(
    event: dict,
    gh: GitHub,
    threshold: float | None,
    max_open: int,
    top: int,
    embed: bool = False,
    queue_gh: GitHub | None = None,
    shortlist: int = SHORTLIST,
    skip_same_author: bool = False,
) -> str | None:
    """`gh` reads the new PR and posts the comment; `queue_gh` (default `gh`) reads the open queue.

    Up to `max_open` open PRs are listed and all are scored on text and links; files are fetched only for
    the `shortlist` best of them, which are then rescored with code overlap. `skip_same_author` leaves the
    new PR's author's own open PRs (stacked or backport series) out of the queue. A comment posted by an
    earlier run is updated in place, including when no match is left above the threshold."""
    queue_gh = queue_gh or gh
    same_repo = queue_gh.repo.casefold() == gh.repo.casefold()
    new = pr_from_api(gh, event["pull_request"])
    if not same_repo:
        # Its number means nothing in the queue repo; only refs into the queue repo count.
        q = queue_gh.repo
        new = dataclasses.replace(
            new, number=0, title=_refs_into(new.title, q), body=_refs_into(new.body, q), linked_issues=set()
        )
    me = (new.author or "").casefold()
    open_prs = [
        d
        for d in queue_gh.pages("/pulls?state=open&sort=created&direction=desc", max_open)
        if not (same_repo and d["number"] == new.number)
        and not (skip_same_author and me and ((d.get("user") or {}).get("login") or "").casefold() == me)
    ]
    # Listing is cheap (100 PRs per call); files are fetched only for the shortlist.
    queue = [PR.from_dict(d) for d in open_prs]
    by_number = {d["number"]: d for d in open_prs}
    embedder = None
    if embed:
        from .embed import Embedder

        embedder = Embedder()
    det = Detector(embedder=embedder)
    thr = det.threshold if threshold is None else threshold
    matches = det.rank(
        new, queue, top=top, load=lambda c: pr_from_api(queue_gh, by_number[c.number]), shortlist=shortlist
    )
    hit = any(m.score >= thr for m in matches)
    num = event["pull_request"]["number"]
    old = [c for c in gh.pages(f"/issues/{num}/comments", 300) if MARKER in (c.get("body") or "")]
    if not hit:
        if old and CLEARED not in old[0]["body"]:
            _write(gh, "PATCH", f"/issues/comments/{old[0]['id']}", {"body": f"{MARKER}\n{CLEARED}"})
        return None
    body = render(new, matches, thr, "" if same_repo else queue_gh.repo)
    if old:
        _write(gh, "PATCH", f"/issues/comments/{old[0]['id']}", {"body": body})
    else:
        _write(gh, "POST", f"/issues/{num}/comments", {"body": body})
    return body


def main() -> int:
    with open(os.environ["GITHUB_EVENT_PATH"]) as fh:
        event = json.load(fh)
    if "pull_request" not in event:
        print("rd0_jinx: not a pull_request event, skipping")
        return 0
    thr = os.environ.get("INPUT_THRESHOLD") or None
    token, here = os.environ["INPUT_GITHUB_TOKEN"], os.environ["GITHUB_REPOSITORY"]
    queue_repo = (os.environ.get("INPUT_REPO") or "").strip() or here
    gh = GitHub(token, here)
    try:
        body = run(
            event,
            gh,
            float(thr) if thr else None,
            int(os.environ.get("INPUT_MAX_OPEN_PRS", "10000")),
            int(os.environ.get("INPUT_TOP", "3")),
            os.environ.get("INPUT_EMBED", "true").lower() == "true",
            GitHub(token, queue_repo),
            int(os.environ.get("INPUT_SHORTLIST") or SHORTLIST),
            os.environ.get("INPUT_SKIP_SAME_AUTHOR", "false").lower() == "true",
        )
    except Exception as e:  # fail open: an API error or rate limit must not fail the contributor's PR
        print(f"::warning::rd0_jinx: skipped, {type(e).__name__}: {str(e)[:200]}")
        return 0
    print(body or "rd0_jinx: no likely duplicates")
    if body and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write(body + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
