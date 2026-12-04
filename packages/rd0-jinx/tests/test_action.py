from rd0_jinx import action


class FakeGH:
    def __init__(self, prs, files, repo="o/r"):
        self.prs, self.files, self.posted, self.repo = prs, files, [], repo

    def pages(self, path, limit):
        if path.startswith("/pulls?"):
            return self.prs
        if path.endswith("/files"):
            return self.files[int(path.split("/")[2])]
        return []

    def call(self, method, path, body=None):
        self.posted.append((method, path, body))


def test_action_posts_comment():
    def pr(n, t, b):
        return {
            "number": n,
            "title": t,
            "body": b,
            "user": {"login": f"u{n}"},
            "created_at": f"2026-01-0{n}T00:00:00Z",
        }

    files = {
        1: [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}],
        2: [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}],
        3: [{"filename": "README.md", "patch": "@@ -1 +1 @@\n+typo fixed here"}],
    }
    gh = FakeGH([pr(1, "Fix timeout", "Fixes #9"), pr(3, "Docs", "typo")], files)
    body = action.run({"pull_request": pr(2, "Fix session timeout", "Fixes #9")}, gh, None, 50, 3)
    assert body and "#1" in body and gh.posted[0][0] == "POST"


def test_read_only_token_still_returns_body(capsys):
    import urllib.error

    def pr(n, t):
        return {"number": n, "title": t, "body": "Fixes #9", "user": {"login": f"u{n}"}}

    files = {
        n: [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}] for n in (1, 2)
    }
    gh = FakeGH([pr(1, "Fix timeout")], files)

    def denied(method, path, body=None):
        raise urllib.error.HTTPError(path, 403, "Resource not accessible by integration", {}, None)

    gh.call = denied
    body = action.run({"pull_request": pr(2, "Fix session timeout")}, gh, None, 50, 3)
    assert body and "#1" in body and "read-only token" in capsys.readouterr().out


def test_pages_stops_after_short_page():
    gh = action.GitHub("t", "o/r")
    calls = []

    def fake(method, path, body=None):
        calls.append(path)
        return [{"n": i} for i in range(100 if len(calls) == 1 else 7)]

    gh.call = fake
    assert len(gh.pages("/pulls/1/files", 300)) == 107 and len(calls) == 2
    calls.clear()
    gh.call = lambda m, p, b=None: calls.append(p) or [{"n": 1}]
    assert len(gh.pages("/pulls/2/files", 300)) == 1 and len(calls) == 1


def test_render_escapes_pr_controlled_text():
    from rd0_jinx.scorer import Match

    m = Match(7, 0.9, ["shares 1 of 1 changed files ([x](http://evil) @org/team `a`\nb)"])
    body = action.render(None, [m], 0.5)
    assert "[x](http" not in body and "@org" not in body and "\\`a\\`" in body and "\n- #7" in body


def test_reasons_only_list_score_raising_signals():
    from rd0_jinx.scorer import PR, explain

    a = PR(1, "t", "b", files={"x.py"}, linked_issues=set())
    f = {"mention_ref": 0, "hunk_overlap": 0.5, "line_contain": 0.5, "text_tfidf": 0.0, "same_author": 0}
    assert len(explain(a, a, f)) == 3
    r = explain(a, a, f, {"file_jacc": 1.0, "hunk_overlap": 0.4, "line_contain": -0.2})
    assert len(r) == 2 and not any("identical" in x for x in r)


def test_queue_from_another_repo():
    def pr(n, t, b):
        return {
            "number": n,
            "title": t,
            "body": b,
            "user": {"login": f"u{n}"},
            "created_at": "2026-01-01T00:00:00Z",
        }

    patch = [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}]
    here = FakeGH([], {2: patch}, repo="me/fork")
    up = FakeGH(
        [pr(2, "Fix timeout", "Fixes #9") | {"user": {"login": "other"}}], {2: patch}, repo="org/upstream"
    )
    body = action.run(
        {"pull_request": pr(2, "Fix session timeout", "Fixes #9")}, here, None, 50, 3, queue_gh=up
    )
    assert (
        body
        and "org/upstream#2" in body
        and here.posted[0][:2] == ("POST", "/issues/2/comments")
        and not up.posted
    )


def test_remote_queue_ignores_local_refs():
    def pr(n, b):
        return {
            "number": n,
            "title": "Update docs",
            "body": b,
            "user": {"login": f"u{n}"},
            "created_at": "2026-01-01T00:00:00Z",
        }

    here = FakeGH([], {5: []}, repo="me/fork")
    up = FakeGH([pr(31, "Unrelated"), pr(9, "Other")], {31: [], 9: []}, repo="org/upstream")
    body = action.run({"pull_request": pr(5, "Fixes #9, see #31")}, here, 0.0, 50, 3, queue_gh=up)
    assert body and "references" not in body and "same issue" not in body


def test_same_repo_any_case_skips_self():
    def pr(n):
        return {
            "number": n,
            "title": "Fix session timeout",
            "body": "Fixes #9",
            "user": {"login": "a"},
            "created_at": "2026-01-01T00:00:00Z",
        }

    patch = [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}]
    here = FakeGH([pr(2)], {2: patch}, repo="Org/Repo")
    body = action.run(
        {"pull_request": pr(2)}, here, None, 50, 3, queue_gh=FakeGH([pr(2)], {2: patch}, repo="org/repo")
    )
    assert body is None and not here.posted


def test_refs_into_queue_repo():
    r = action._refs_into(
        "Fixes me/fork#9, fixes org/up#4. See #31 and https://github.com/org/up/pull/7, other/x#2", "Org/Up"
    )
    pr = action.PR.from_dict({"number": 0, "title": "", "body": r})
    assert pr.mentions == {4, 7} and pr.linked_issues == {4}
    r = action._refs_into(
        "Fixes #4\n\nSee https://github.com/org/up/issues/9, my-org/up#7 and [x](/me/fork/pull/31)", "org/up"
    )
    pr = action.PR.from_dict({"number": 0, "title": "", "body": r})
    assert pr.mentions == {9} and not pr.linked_issues
    assert "/api/v1/issues/_" in action._refs_into("calls /api/v1/issues/31", "org/up")


def test_files_fetched_only_for_shortlist():
    def pr(n, t):
        return {
            "number": n,
            "title": t,
            "body": "",
            "user": {"login": f"u{n}"},
            "created_at": "2026-01-01T00:00:00Z",
        }

    queue = [pr(n, f"Update unrelated module number {n}") for n in range(10, 60)] + [
        pr(1, "Fix session timeout in auth")
    ]
    files = {n: [{"filename": f"m{n}.py", "patch": "@@ -1 +1 @@\n+x = 1"}] for n in range(10, 60)}
    files[1] = files[2] = [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}]
    gh = FakeGH(queue, files)
    fetched = []
    pages = gh.pages
    gh.pages = lambda path, limit: (
        (fetched.append(path) if path.endswith("/files") else None) or pages(path, limit)
    )
    body = action.run({"pull_request": pr(2, "Fix session timeout")}, gh, None, 1000, 3, shortlist=5)
    assert body and "#1 " in body
    assert len(fetched) <= 1 + 5 + 1  # new PR + shortlist + at most one linked extra


def test_zero_shortlist_fetches_no_queue_files():
    from rd0_jinx.pr import PR
    from rd0_jinx.scorer import Detector

    queue = [PR(number=n, title=f"Fix timeout {n}") for n in range(1, 30)]
    loaded = []
    Detector().order(
        PR(number=99, title="Fix timeout"), queue, load=lambda c: loaded.append(c) or c, shortlist=0
    )
    assert loaded == []


def test_two_stage_equals_one_stage_when_shortlist_covers_queue():
    from rd0_jinx.pr import PR
    from rd0_jinx.scorer import Detector

    def pr(n, t, f, line):
        return PR.from_dict(
            {
                "number": n,
                "title": t,
                "body": "",
                "user": {"login": f"u{n}"},
                "diff": f"diff --git a/{f} b/{f}\n@@ -1 +1 @@\n+{line}\n",
                "files": [f],
            }
        )

    full = [
        pr(1, "Fix timeout", "auth.py", "TIMEOUT = 3600"),
        pr(3, "Docs", "README.md", "typo"),
        pr(4, "Refactor auth", "auth.py", "def login(): pass"),
    ]
    new = pr(2, "Fix session timeout", "auth.py", "TIMEOUT = 3600")
    bare = [PR.from_dict({"number": p.number, "title": p.title, "body": ""}) for p in full]
    det, by = Detector(), {p.number: p for p in full}
    one = det.rank(new, full, top=3)
    two = det.rank(new, bare, top=3, load=lambda c: by[c.number], shortlist=3)
    assert [m.number for m in one] == [m.number for m in two]
    assert [round(m.score, 6) for m in one] == [round(m.score, 6) for m in two]


def _api_pr(n, t, b, login=None):
    return {
        "number": n,
        "title": t,
        "body": b,
        "user": {"login": login or f"u{n}"},
        "created_at": f"2026-01-0{n}T00:00:00Z",
    }


_SAME = [{"filename": "auth.py", "patch": "@@ -1,3 +1,4 @@\n+TIMEOUT = 3600 # seconds"}]


def test_skip_same_author_drops_own_prs():
    gh = FakeGH([_api_pr(1, "Fix timeout", "Fixes #9", "me")], {1: _SAME, 2: _SAME})
    new = {"pull_request": _api_pr(2, "Fix session timeout", "Fixes #9", "Me")}
    assert action.run(new, gh, None, 50, 3) is not None
    gh = FakeGH([_api_pr(1, "Fix timeout", "Fixes #9", "me")], {1: _SAME, 2: _SAME})
    assert action.run(new, gh, None, 50, 3, skip_same_author=True) is None and gh.posted == []


class CommentGH(FakeGH):
    def __init__(self, prs, files, comments):
        super().__init__(prs, files)
        self.comments = comments

    def pages(self, path, limit):
        if path.endswith("/comments"):
            return self.comments
        return super().pages(path, limit)


def test_stale_comment_is_cleared_once():
    old = [{"id": 5, "body": action.MARKER + "\n**Jinx:** this PR may duplicate 1 open PR(s)."}]
    gh = CommentGH([_api_pr(3, "Docs", "typo")], {2: _SAME, 3: []}, old)
    assert action.run({"pull_request": _api_pr(2, "Fix session timeout", "")}, gh, None, 50, 3) is None
    assert gh.posted == [("PATCH", "/issues/comments/5", {"body": action.MARKER + "\n" + action.CLEARED})]
    gh = CommentGH(
        [_api_pr(3, "Docs", "typo")], {2: _SAME, 3: []}, [{"id": 5, "body": gh.posted[0][2]["body"]}]
    )
    action.run({"pull_request": _api_pr(2, "Fix session timeout", "")}, gh, None, 50, 3)
    assert gh.posted == []


def test_main_fails_open_on_api_error(tmp_path, monkeypatch, capsys):
    import json

    ev = tmp_path / "event.json"
    ev.write_text(json.dumps({"pull_request": _api_pr(2, "t", "")}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(ev))
    monkeypatch.setenv("INPUT_GITHUB_TOKEN", "t")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")

    def boom(*a, **k):
        raise OSError("HTTP Error 403: rate limit exceeded")

    monkeypatch.setattr(action, "run", boom)
    assert action.main() == 0 and "::warning::rd0_jinx: skipped" in capsys.readouterr().out
