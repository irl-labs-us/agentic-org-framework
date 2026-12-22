"""The local preflight blocks what the hosted covenant would reject, and nothing else."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from textwrap import dedent

import pytest

ROOT = Path(__file__).resolve().parents[2]
PREFLIGHT = ROOT / "scripts/governance_preflight.py"
sys.path.insert(0, str(ROOT / "scripts"))
from framework_config import load_framework_config, policy_revision  # noqa: E402
import governance_preflight as gp  # noqa: E402

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if os.environ.get("FAKE_GH_SIGNED_OUT"):
    print("You are not logged into any GitHub hosts.", file=sys.stderr); sys.exit(4)
view = os.environ.get("FAKE_GH_PR_VIEW")
if args[:2] == ["pr", "view"] and view:
    print(open(view).read()); sys.exit(0)
if args[:2] == ["pr", "view"]:
    print("no pull requests found for branch", file=sys.stderr); sys.exit(1)
if args[:2] == ["pr", "list"]:
    print("[]"); sys.exit(0)
sys.exit(1)
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def env(tmp_path):
    """A clone whose origin/staging carries the trusted policy, on a feature branch."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "staging")
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "user.email", "test@example.com")
    for relative in ("scripts/check_git_governance.py", "scripts/framework_config.py",
                     ".github/workflows/git-governance.yml"):
        (repo / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / relative, repo / relative)
    shutil.copy(ROOT / ".agentic-org.example.json", repo / ".agentic-org.json")
    (repo / "README.md").write_text("base\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "origin", "staging")
    git(repo, "checkout", "-qb", "feature")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "gh").write_text(FAKE_GH)
    (bindir / "gh").chmod(0o755)
    environ = dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ['PATH']}")
    environ.pop("FAKE_GH_PR_VIEW", None)
    return repo, environ, tmp_path


def commit(repo, path, text="change\n"):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", f"edit {path}")
    return git(repo, "rev-parse", "HEAD")


def body(paths, *, risk="ordinary", scope=None, drop=None):
    policy = policy_revision(load_framework_config(path=ROOT / ".agentic-org.example.json", required=True))
    approved = "\n".join(f"- Approved path: `{p}`" for p in (scope if scope is not None else paths))
    listed = "\n".join(f"- `{p}`" for p in paths)
    text = dedent("""\
        ## Outcome

        Change files.

        ## Authorized scope

        - Scope reference: test
        {approved}

        ## Evidence

        Tests pass.

        ## Coordination and scope

        Target staging.

        ## Changed-file manifest

        {listed}

        ## Risk and review evidence

        - Risk class: {risk}
        - Reviewer: pending
        - Reviewer independence: independent
        - Decision: pending
        - Reviewed head SHA: pending
        - Policy/config version: {policy}
        """).replace("{approved}", approved).replace("{listed}", listed).replace(
        "{risk}", risk).replace("{policy}", policy)
    if drop:
        text = text.replace(f"## {drop}\n", "")
    return text


def pre_push(repo, environ, branch="feature"):
    head = git(repo, "rev-parse", "HEAD")
    stdin = f"refs/heads/{branch} {head} refs/heads/{branch} {'0' * 40}\n"
    return subprocess.run([sys.executable, str(PREFLIGHT), "pre-push", "origin", "url"],
                          cwd=repo, input=stdin, env=environ, capture_output=True, text=True)


def test_clean_branch_push_is_allowed(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    result = pre_push(repo, environ)
    assert result.returncode == 0, result.stderr
    assert "passes the covenant" in result.stderr


def test_merge_commit_push_is_blocked(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    git(repo, "checkout", "-qb", "side", "staging")
    commit(repo, "docs/side.md")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "side")
    result = pre_push(repo, environ)
    assert result.returncode == 1
    assert "BLOCKED" in result.stderr
    assert "feature range contains merge commits" in result.stderr


def test_branch_behind_its_base_is_blocked(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    git(repo, "checkout", "-q", "staging")
    commit(repo, "docs/later.md")
    git(repo, "push", "-q", "origin", "staging")
    git(repo, "checkout", "-q", "feature")
    result = pre_push(repo, environ)
    assert result.returncode == 1
    assert "not an ancestor" in result.stderr


def test_forbidden_file_push_is_blocked(env):
    repo, environ, _ = env
    commit(repo, ".env", "SECRET=1\n")
    result = pre_push(repo, environ)
    assert result.returncode == 1
    assert "forbidden" in result.stderr


def test_push_adding_a_file_outside_the_open_prs_scope_is_blocked(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    commit(repo, "docs/extra.md")
    view = tmp / "view.json"
    view.write_text(json.dumps({"number": 7, "state": "OPEN", "baseRefName": "staging",
                                "body": body(["docs/note.md"])}))
    environ["FAKE_GH_PR_VIEW"] = str(view)
    result = pre_push(repo, environ)
    assert result.returncode == 1
    assert "outside authorized scope: docs/extra.md" in result.stderr
    assert "PR #7" in result.stderr


def test_push_needing_a_high_risk_declaration_is_blocked(env):
    repo, environ, tmp = env
    commit(repo, "AGENTS.md")
    view = tmp / "view.json"
    view.write_text(json.dumps({"number": 7, "state": "OPEN", "baseRefName": "staging",
                                "body": body(["AGENTS.md"])}))
    environ["FAKE_GH_PR_VIEW"] = str(view)
    result = pre_push(repo, environ)
    assert result.returncode == 1
    assert "requires Risk class: high" in result.stderr


def test_push_to_open_pr_with_matching_body_is_allowed(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    commit(repo, "docs/extra.md")
    view = tmp / "view.json"
    # The manifest is stale (one file); the publisher refreshes it after the push.
    view.write_text(json.dumps({"number": 7, "state": "OPEN", "baseRefName": "staging",
                                "body": body(["docs/note.md"], scope=["docs/note.md", "docs/extra.md"])}))
    environ["FAKE_GH_PR_VIEW"] = str(view)
    result = pre_push(repo, environ)
    assert result.returncode == 0, result.stderr


def test_push_is_allowed_with_a_warning_when_base_has_no_policy(env):
    repo, environ, _ = env
    git(repo, "checkout", "-q", "staging")
    git(repo, "rm", "-q", "scripts/check_git_governance.py")
    git(repo, "commit", "-qm", "drop policy")
    git(repo, "push", "-q", "origin", "staging")
    git(repo, "checkout", "-q", "feature")
    git(repo, "rebase", "-q", "staging")
    commit(repo, "docs/note.md")
    result = pre_push(repo, environ)
    assert result.returncode == 0
    assert "bootstrap" in result.stderr


def test_pushes_to_integration_and_deletions_are_not_checked(env):
    repo, environ, _ = env
    head = git(repo, "rev-parse", "HEAD")
    stdin = (f"refs/heads/staging {head} refs/heads/staging {'0' * 40}\n"
             f"(delete) {'0' * 40} refs/heads/old {head}\n")
    result = subprocess.run([sys.executable, str(PREFLIGHT), "pre-push"], cwd=repo, input=stdin,
                            env=environ, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def check_body(repo, environ, text, tmp):
    path = tmp / "pr.md"
    path.write_text(text)
    return subprocess.run([sys.executable, str(PREFLIGHT), "check-body", "--body-file", str(path)],
                          cwd=repo, env=environ, capture_output=True, text=True)


def test_check_body_accepts_a_complete_body(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    result = check_body(repo, environ, body(["docs/note.md"]), tmp)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("drop", ["Risk and review evidence", "Coordination and scope", "Outcome",
                                  "Changed-file manifest"])
def test_check_body_rejects_a_missing_section(env, drop):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    result = check_body(repo, environ, body(["docs/note.md"], drop=drop), tmp)
    assert result.returncode == 1
    assert f"missing '## {drop}'" in result.stderr


def test_check_body_rejects_a_stray_line_in_a_field_section(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    text = body(["docs/note.md"]) + "Fresh independent review pending.\n"
    result = check_body(repo, environ, text, tmp)
    assert result.returncode == 1
    assert "malformed line" in result.stderr


def claude(repo, environ, command):
    event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)}
    return subprocess.run([sys.executable, str(PREFLIGHT), "claude-hook"], cwd=repo,
                          input=json.dumps(event), env=environ, capture_output=True, text=True)


def test_claude_hook_blocks_a_pr_create_whose_body_would_fail(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    (repo / "pr.md").write_text(body(["docs/note.md"], drop="Outcome"))
    result = claude(repo, environ, "cd . && gh pr create --base staging --title T --body-file pr.md")
    assert result.returncode == 2
    assert "missing '## Outcome'" in result.stderr


def test_claude_hook_allows_a_good_body_and_unrelated_commands(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    (repo / "pr.md").write_text(body(["docs/note.md"]))
    assert claude(repo, environ, "gh pr create --base staging --title T --body-file pr.md").returncode == 0
    assert claude(repo, environ, "git status && ls").returncode == 0
    assert claude(repo, environ, "gh pr edit 7 --add-label x").returncode == 0
    assert claude(repo, environ, "gh pr view 7 --json body").returncode == 0


def test_claude_hook_blocks_fill_and_unverifiable_inline_bodies(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    assert claude(repo, environ, "gh pr create --fill").returncode == 2
    heredoc = 'gh pr create --title T --body "$(cat <<\'EOF\'\n## Outcome\nx\nEOF\n)"'
    result = claude(repo, environ, heredoc)
    assert result.returncode == 2
    assert "--body-file" in result.stderr


def test_claude_hook_is_inert_outside_governed_repositories(tmp_path):
    event = {"tool_name": "Bash", "tool_input": {"command": "gh pr create --fill"}, "cwd": str(tmp_path)}
    result = subprocess.run([sys.executable, str(PREFLIGHT), "claude-hook"], cwd=tmp_path,
                            input=json.dumps(event), capture_output=True, text=True)
    assert result.returncode == 0


def test_install_points_hooks_path_at_tracked_hooks(env):
    repo, environ, _ = env
    (repo / ".githooks").mkdir()
    shutil.copy(ROOT / ".githooks/pre-push", repo / ".githooks/pre-push")
    (repo / ".githooks/pre-push").chmod(0o644)
    result = subprocess.run([sys.executable, str(PREFLIGHT), "install"], cwd=repo, env=environ,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert git(repo, "config", "core.hooksPath") == ".githooks"
    assert os.access(repo / ".githooks/pre-push", os.X_OK)


def test_gh_pr_invocations_parses_compound_commands():
    found = gp.gh_pr_invocations("cd x && gh pr create -B staging -F b.md; gh pr list && gh pr edit 3 --body hi")
    assert [args[2] for args in found] == ["create", "edit"]
    assert gp.option(found[0], "--body-file", "-F") == "b.md"
    assert gp.option(found[1], "--body", "-b") == "hi"


def test_tracked_hook_and_claude_settings_call_the_preflight():
    hook = (ROOT / ".githooks/pre-push").read_text()
    assert "governance_preflight.py" in hook and "pre-push \"$@\"" in hook
    assert os.access(ROOT / ".githooks/pre-push", os.X_OK)
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    pre_tool = settings["hooks"]["PreToolUse"][0]
    assert pre_tool["matcher"] == "Bash"
    command = pre_tool["hooks"][0]["command"]
    # The block exit code (2) must reach Claude Code, so nothing may mask it.
    assert "claude-hook" in command and "|| true" not in command


def test_a_checker_that_crashes_or_rejects_a_flag_warns_and_allows(env):
    repo, environ, _ = env
    git(repo, "checkout", "-q", "staging")
    (repo / "scripts/check_git_governance.py").write_text("import sys\nsys.exit(2)\n")
    git(repo, "commit", "-qam", "old checker")
    git(repo, "push", "-q", "origin", "staging")
    git(repo, "checkout", "-q", "feature")
    git(repo, "rebase", "-q", "staging")
    commit(repo, "docs/note.md")
    result = pre_push(repo, environ)
    assert result.returncode == 0, result.stderr
    assert "did not run cleanly" in result.stderr


def pr_view(tmp, repo, *, number=7, branch="feature", head=None, body_text=""):
    view = tmp / "view.json"
    view.write_text(json.dumps({"number": number, "state": "OPEN", "baseRefName": "staging",
                                "headRefName": branch, "headRefOid": head or git(repo, "rev-parse", "HEAD"),
                                "body": body_text}))
    return str(view)


def test_editing_the_body_before_pushing_is_checked_against_the_pushed_head(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    git(repo, "push", "-q", "origin", "feature")
    pushed = git(repo, "rev-parse", "HEAD")
    commit(repo, "docs/extra.md")  # local, not yet pushed
    environ["FAKE_GH_PR_VIEW"] = pr_view(tmp, repo, head=pushed)
    # Widen scope first, keeping the manifest for the head GitHub has: allowed.
    (repo / "pr.md").write_text(body(["docs/note.md"], scope=["docs/note.md", "docs/extra.md"]))
    assert claude(repo, environ, "gh pr edit --body-file pr.md").returncode == 0
    # A manifest for the unpushed head would turn the hosted check red: blocked.
    (repo / "pr.md").write_text(body(["docs/note.md", "docs/extra.md"]))
    result = claude(repo, environ, "gh pr edit --body-file pr.md")
    assert result.returncode == 2
    assert "not in diff: docs/extra.md" in result.stderr


def test_editing_another_branchs_pr_uses_that_prs_head(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    git(repo, "push", "-q", "origin", "feature")
    environ["FAKE_GH_PR_VIEW"] = pr_view(tmp, repo, number=42)
    git(repo, "checkout", "-qb", "other", "staging")
    commit(repo, "docs/unrelated.md")
    (repo / "pr.md").write_text(body(["docs/note.md"]))
    result = claude(repo, environ, "gh pr edit 42 --body-file pr.md")
    assert result.returncode == 0, result.stderr


def test_pushes_to_other_remotes_and_archive_branches_are_not_checked(env):
    repo, environ, _ = env
    commit(repo, ".env", "SECRET=1\n")
    head = git(repo, "rev-parse", "HEAD")
    backup = subprocess.run([sys.executable, str(PREFLIGHT), "pre-push", "backup", "url"], cwd=repo,
                            input=f"refs/heads/feature {head} refs/heads/feature {'0' * 40}\n",
                            env=environ, capture_output=True, text=True)
    assert backup.returncode == 0, backup.stderr
    archive = pre_push(repo, environ, branch="archive/old")
    assert archive.returncode == 0, archive.stderr


def test_signed_out_gh_still_runs_branch_checks_and_says_so(env):
    repo, environ, _ = env
    environ["FAKE_GH_SIGNED_OUT"] = "1"
    commit(repo, "docs/note.md")
    result = pre_push(repo, environ)
    assert result.returncode == 0, result.stderr
    assert "not signed in" in result.stderr


def test_install_never_replaces_another_hooks_path(env):
    repo, environ, _ = env
    (repo / ".githooks").mkdir()
    shutil.copy(ROOT / ".githooks/pre-push", repo / ".githooks/pre-push")
    git(repo, "config", "core.hooksPath", ".husky")
    result = subprocess.run([sys.executable, str(PREFLIGHT), "install"], cwd=repo, env=environ,
                            capture_output=True, text=True)
    assert result.returncode == 0
    assert git(repo, "config", "core.hooksPath") == ".husky"
    assert "not replacing" in result.stderr


def test_non_utf8_body_file_does_not_block(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    (repo / "pr.md").write_bytes(b"\xff\xfe bad")
    result = claude(repo, environ, "gh pr create --title T --body-file pr.md")
    assert result.returncode == 0


def test_hook_parser_sees_newlines_and_command_prefixes():
    assert gp.gh_pr_invocations("echo hi\ngh pr create --fill")[0][2] == "create"
    assert gp.gh_pr_invocations("GH_DEBUG=1 gh pr create --fill")[0][2] == "create"
    assert gp.gh_pr_invocations("command gh pr edit 3 --body x")[0][2] == "edit"
    assert gp.edit_target(["gh", "pr", "edit", "--add-label", "x", "42", "--body-file", "b"]) == "42"


def test_scaffold_keeps_an_existing_claude_settings_file(tmp_path):
    import scaffold_framework as scaffold
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text('{"permissions": {}}\n')
    changes, _hashes = scaffold.plan_changes(tmp_path, {".claude/settings.json": b"{}\n"})
    assert [(c.action, c.path) for c in changes] == [("preserve", ".claude/settings.json")]


def test_editing_a_merged_pr_body_is_not_blocked(env):
    repo, environ, tmp = env
    commit(repo, "docs/note.md")
    git(repo, "push", "-q", "origin", "feature")
    view = tmp / "merged.json"
    view.write_text(json.dumps({"number": 5, "state": "MERGED", "baseRefName": "staging",
                                "headRefName": "feature", "headRefOid": git(repo, "rev-parse", "HEAD"),
                                "body": ""}))
    environ["FAKE_GH_PR_VIEW"] = str(view)
    (repo / "pr.md").write_text("not a covenant body")
    assert claude(repo, environ, "gh pr edit --body-file pr.md").returncode == 0
    assert claude(repo, environ, "gh pr edit 5 --body-file pr.md").returncode == 0


def test_create_for_an_unfetched_head_branch_does_not_use_the_current_head(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    (repo / "pr.md").write_text(body(["docs/other.md"]))
    result = claude(repo, environ, "gh pr create --head other --title T --body-file pr.md")
    assert result.returncode == 0, result.stderr


def test_gh_repo_prefix_targets_another_repository(env):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    assert claude(repo, environ, "GH_REPO=o/x gh pr create --fill").returncode == 0
    assert claude(repo, environ, "gh pr create --fill").returncode == 2


def test_user_quotepath_setting_does_not_cause_a_false_block(env):
    repo, environ, _ = env
    git(repo, "config", "core.quotePath", "false")
    commit(repo, "docs/café.md")
    result = pre_push(repo, environ)
    assert result.returncode == 0, result.stderr


def test_git_c_and_rename_settings_do_not_cause_a_false_block(env):
    repo, environ, _ = env
    commit(repo, "docs/café.md")
    environ["GIT_CONFIG_PARAMETERS"] = "'core.quotepath'='false'"
    assert pre_push(repo, environ).returncode == 0
    del environ["GIT_CONFIG_PARAMETERS"]
    git(repo, "config", "diff.renames", "false")
    git(repo, "mv", "README.md", "docs/readme.md")  # a file that exists on the base
    git(repo, "commit", "-qm", "rename")
    git(repo, "push", "-q", "origin", "feature")
    # The hosted runner quotes non-ASCII paths; the manifest lists them that way.
    (repo / "pr.md").write_text(body(['"docs/caf\\303\\251.md"', "docs/readme.md"]))
    result = claude(repo, environ, "gh pr create --title T --body-file pr.md")
    assert result.returncode == 0, result.stderr


def test_unresolvable_cd_and_exported_gh_repo_are_skipped():
    assert gp.gh_pr_invocations("cd && gh pr create --fill") == []
    assert gp.gh_pr_invocations("cd - ; gh pr create --fill") == []
    assert gp.gh_pr_invocations("export GH_REPO=o/x; gh pr create --fill") == []
    assert gp.gh_pr_invocations("cd sub && gh pr create --fill")[0][2] == "create"


def test_safe_directory_from_global_config_is_kept(env, tmp_path):
    repo, environ, _ = env
    commit(repo, "docs/note.md")
    git(repo, "push", "-q", "origin", "feature")
    home_config = tmp_path / "gitconfig"
    home_config.write_text("[safe]\n\tdirectory = *\n")
    environ["GIT_CONFIG_GLOBAL"] = str(home_config)
    environ["GIT_TEST_ASSUME_DIFFERENT_OWNER"] = "1"
    (repo / "pr.md").write_text(body(["docs/note.md"]))
    result = claude(repo, environ, "gh pr create --title T --body-file pr.md")
    assert result.returncode == 0, result.stderr
    assert pre_push(repo, environ).returncode == 0


def test_runner_env_uses_the_portable_parameter_format(monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_PARAMETERS", "'core.quotepath'='false'")
    env = gp.runner_git_env()
    assert "'core.quotepath=true'" in env["GIT_CONFIG_PARAMETERS"]
    assert "false'" not in env["GIT_CONFIG_PARAMETERS"].split("diff.relative")[0]


def test_a_checker_fail_that_is_only_a_git_error_does_not_block(env):
    repo, environ, _ = env
    git(repo, "checkout", "-q", "staging")
    (repo / "scripts/check_git_governance.py").write_text(
        "import sys\nprint('FAIL: git rev-parse --verify x failed: fatal: detected dubious ownership')\nsys.exit(1)\n")
    git(repo, "commit", "-qam", "checker that hits a git error")
    git(repo, "push", "-q", "origin", "staging")
    git(repo, "checkout", "-q", "feature")
    git(repo, "rebase", "-q", "staging")
    commit(repo, "docs/note.md")
    assert pre_push(repo, environ).returncode == 0


def test_local_directory_trust_stays_local(env, monkeypatch):
    repo, _, _ = env
    monkeypatch.chdir(repo)
    git(repo, "config", "--local", "safe.directory", "/local-only")
    monkeypatch.setenv("GIT_CONFIG_PARAMETERS", "'safe.directory=' 'safe.directory=/allowed path'")
    settings = gp.runner_git_env()["GIT_CONFIG_PARAMETERS"]
    assert "/local-only" not in settings
    assert settings.endswith("'safe.directory=' 'safe.directory=/allowed path'")


@pytest.mark.parametrize("state", ["MERGED", "CLOSED"])
def test_explicit_check_requires_a_verdict(env, state):
    repo, environ, tmp = env
    view = tmp / "view.json"
    view.write_text(json.dumps({"state": state}))
    environ["FAKE_GH_PR_VIEW"] = str(view)
    result = check_body(repo, environ, "ignored", tmp)
    assert result.returncode != 0
    assert "unchecked" in result.stderr.lower()
    assert "passes" not in result.stdout
