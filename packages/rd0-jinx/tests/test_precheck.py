import json
import subprocess

from rd0_jinx.cli import main

OPEN = [
    {
        "number": 41,
        "title": "Fix token refresh race in auth client",
        "body": "Fixes #7",
        "user": {"login": "alice"},
        "created_at": "2026-11-01T00:00:00Z",
        "diff": "diff --git a/src/auth.py b/src/auth.py\n--- a/src/auth.py\n+++ b/src/auth.py\n"
        "@@ -1,2 +1,3 @@\n def refresh():\n+    with LOCK:  # serialise token refresh\n     pass\n",
    },
    {
        "number": 42,
        "title": "Add dark mode to settings page",
        "body": "",
        "user": {"login": "bob"},
        "created_at": "2026-11-02T00:00:00Z",
        "diff": "diff --git a/web/settings.css b/web/settings.css\n--- a/web/settings.css\n+++ b/web/settings.css\n"
        "@@ -1 +1,2 @@\n body {}\n+.dark { color: white; }\n",
    },
]


def git(cwd, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True
    )


def repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "auth.py").write_text("def refresh():\n    pass\n")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "init")
    git(tmp_path, "checkout", "-qb", "fix")
    (tmp_path / "src" / "auth.py").write_text(
        "def refresh():\n    with LOCK:  # serialise token refresh\n    pass\n"
    )
    git(tmp_path, "commit", "-qam", "Serialise auth token refresh")
    q = tmp_path / "open.json"
    q.write_text(json.dumps(OPEN))
    return q


def test_precheck_branch_diff_finds_overlapping_pr(tmp_path, monkeypatch, capsys):
    q = repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["precheck", "--base", "main", "--open-queue", str(q), "--json", "--exit-code"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["matches"][0]["number"] == 41 and out["matches"][0]["flag"]


def test_precheck_before_coding_uses_task_text_and_issue(tmp_path, monkeypatch, capsys):
    q = tmp_path / "open.json"
    q.write_text(json.dumps(OPEN))
    monkeypatch.chdir(tmp_path)
    args = ["precheck", "--no-diff", "--title", "token refresh race", "--issue", "7", "--open-queue", str(q)]
    assert main([*args, "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["matches"][0]["number"] == 41


def test_precheck_skip_same_author(tmp_path, monkeypatch, capsys):
    q = repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    main(
        [
            "precheck",
            "--base",
            "main",
            "--open-queue",
            str(q),
            "--author",
            "Alice",
            "--skip-same-author",
            "--json",
        ]
    )
    assert all(m["number"] != 41 for m in json.loads(capsys.readouterr().out)["matches"])


def test_precheck_exit_code_counts_matches_beyond_top(tmp_path, monkeypatch, capsys):
    q = repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert (
        main(["precheck", "--base", "main", "--open-queue", str(q), "--top", "0", "--exit-code", "--json"])
        == 1
    )
    assert [m["number"] for m in json.loads(capsys.readouterr().out)["matches"]] == [41]


def test_precheck_api_error_exits_2_not_duplicate(tmp_path, monkeypatch, capsys):
    import urllib.error

    from rd0_jinx import action

    def fail(self, path, limit):
        raise urllib.error.HTTPError(path, 403, "rate limit exceeded", None, None)

    monkeypatch.setattr(action.GitHub, "pages", fail)
    monkeypatch.chdir(tmp_path)
    args = ["precheck", "--no-diff", "--title", "token refresh race", "--repo", "o/r", "--exit-code"]
    assert main(args) == 2
    assert "could not read the open PRs" in capsys.readouterr().err
