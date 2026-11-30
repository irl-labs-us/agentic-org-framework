"""A PR waiting for review is pending, not failed; real defects still fail."""
import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from framework_config import load_framework_config, policy_revision  # noqa: E402

CHECKER = ROOT / "scripts/check_git_governance.py"
CONFIG = ROOT / ".agentic-org.example.json"
WORKFLOW = ROOT / ".github/workflows/git-governance.yml"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "user.email", "test@example.com")
    (repo / "README.md").write_text("base\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "-qb", "feature")
    return repo, base


def commit(repo, path, text="change\n"):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", ".")
    git(repo, "commit", "-qm", f"edit {path}")
    return git(repo, "rev-parse", "HEAD")


def body(path, *, risk="ordinary", reviewer="pending", decision="pending",
         reviewed="pending", outcome="Change one file."):
    policy = policy_revision(load_framework_config(repo=ROOT, path=CONFIG, required=True))
    return dedent(f"""\
        ## Outcome

        {outcome}

        ## Authorized scope

        - Scope reference: test
        - Approved path: `{path}`

        ## Evidence

        Tests pass.

        ## Coordination and scope

        Target staging.

        ## Changed-file manifest

        - `{path}`

        ## Risk and review evidence

        - Risk class: {risk}
        - Reviewer: {reviewer}
        - Reviewer independence: independent
        - Decision: {decision}
        - Reviewed head SHA: {reviewed}
        - Policy/config version: {policy}
        - Evidence references: checked
        - Decision expiry: none
        - Decision timestamp: 2026-11-29T00:00:00Z
        """)


def check(repo, base, head, text, tmp_path, config=CONFIG):
    body_file = tmp_path / "body.md"
    body_file.write_text(text)
    return subprocess.run(
        [sys.executable, str(CHECKER), "--repo", str(repo), "--config", str(config),
         "--base-ref", "staging", "--head-ref", "feature", "--base-sha", base,
         "--head-sha", head, "--body-file", str(body_file)],
        capture_output=True, text=True,
    )


def test_unreviewed_pr_is_pending(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    result = check(repo, base, head, body("docs/note.md"), tmp_path)
    assert result.returncode == 78, result.stderr
    assert "PENDING: no independent review is recorded yet" in result.stderr


@pytest.mark.parametrize("decision", ["approve", "needs-work", "block"])
def test_review_of_earlier_head_is_pending(repo, tmp_path, decision):
    repo, base = repo
    earlier = commit(repo, "docs/note.md", "one\n")
    head = commit(repo, "docs/note.md", "two\n")
    text = body("docs/note.md", reviewer="R", decision=decision, reviewed=earlier)
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 78, result.stderr
    assert f"bound to {earlier}, not current head {head}" in result.stderr


def test_approval_of_current_head_passes(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=head)
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("decision", ["needs-work", "block"])
def test_rejection_of_current_head_fails(repo, tmp_path, decision):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision=decision, reviewed=head)
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 1
    assert f"review decision is {decision}" in result.stderr


def test_structure_defects_fail_while_review_is_pending(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    result = check(repo, base, head, body("docs/note.md", outcome="TBD"), tmp_path)
    assert result.returncode == 1
    assert "Outcome" in result.stderr


def test_wrong_risk_class_fails_while_review_is_pending(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "AGENTS.md")
    result = check(repo, base, head, body("AGENTS.md"), tmp_path)
    assert result.returncode == 1
    assert "requires Risk class: high" in result.stderr
    # The failure names the reason the scope is high risk.
    assert "high-risk paths: AGENTS.md" in result.stderr


def test_merge_commit_failure_explains_how_to_rebase(repo, tmp_path):
    repo, base = repo
    commit(repo, "docs/note.md")
    git(repo, "checkout", "-qb", "staging", base)
    commit(repo, "docs/other.md")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "staging")
    head = git(repo, "rev-parse", "HEAD")
    result = check(repo, base, head, body("docs/note.md"), tmp_path)
    assert result.returncode == 1
    assert "feature range contains merge commits (" in result.stderr
    assert "git rebase origin/staging" in result.stderr
    assert "--force-with-lease" in result.stderr


def test_merge_commit_advice_uses_configured_remote(repo, tmp_path):
    import json
    repo, base = repo
    commit(repo, "docs/note.md")
    git(repo, "checkout", "-qb", "side", base)
    commit(repo, "docs/side.md")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "side")
    head = git(repo, "rev-parse", "HEAD")
    raw = json.loads(CONFIG.read_text())
    raw["repository"]["remote"] = "upstream"
    config = tmp_path / "config.json"
    config.write_text(json.dumps(raw))
    result = check(repo, base, head, body("docs/note.md"), tmp_path, config=config)
    assert result.returncode == 1
    assert "git fetch upstream && git rebase upstream/staging" in result.stderr


def test_attribution_footer_after_review_section_is_ignored(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=head)
    text += "\n\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)\n"
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 0, result.stderr


def test_other_stray_text_in_review_section_still_fails(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=head)
    text += "\nGenerated with care\n"
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 1
    assert "malformed line" in result.stderr


@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x0c", "\x85"])
def test_field_hidden_behind_unicode_line_separator_is_not_parsed(repo, tmp_path, separator):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=head)
    # GitHub renders these separators inline, so a reader sees the SHA as part
    # of the evidence text, not as a Reviewed head SHA field.
    text = text.replace(f"- Reviewed head SHA: {head}\n", "")
    text = text.replace("- Evidence references: checked",
                        f"- Evidence references: checked{separator}- Reviewed head SHA: {head}")
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 78, result.stderr
    assert "no independent review is recorded yet" in result.stderr


def test_footer_alone_does_not_fill_a_required_section(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=head)
    text = text.replace("Tests pass.", "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)")
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 1
    assert "'## Evidence' is empty or placeholder-only" in result.stderr


def test_merge_commit_list_is_capped(repo, tmp_path):
    repo, base = repo
    commit(repo, "docs/note.md")
    for n in range(7):
        git(repo, "checkout", "-qb", f"side{n}", base)
        commit(repo, f"docs/side{n}.md")
        git(repo, "checkout", "-q", "feature")
        git(repo, "merge", "-q", "--no-ff", "--no-edit", f"side{n}")
    head = git(repo, "rev-parse", "HEAD")
    result = check(repo, base, head, body("docs/note.md"), tmp_path)
    assert result.returncode == 1
    assert ", and 2 more)" in result.stderr


def multi_file_body(paths, **kwargs):
    text = body(paths[0], **kwargs)
    text = text.replace(f"- Approved path: `{paths[0]}`",
                        "\n".join(f"- Approved path: `{p}`" for p in paths))
    manifest = "\n".join(f"- `{p}`" for p in sorted(paths))
    return text.replace(f"- `{paths[0]}`\n", manifest + "\n", 1)


def test_high_risk_reason_names_file_count(repo, tmp_path):
    repo, base = repo
    paths = [f"docs/n{i:02}.md" for i in range(21)]
    for path in paths:
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "many files")
    head = git(repo, "rev-parse", "HEAD")
    result = check(repo, base, head, multi_file_body(paths), tmp_path)
    assert result.returncode == 1, result.stderr
    assert "(21 files changed, over 20)" in result.stderr


def test_high_risk_reason_names_line_count(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/big.md", "line\n" * 1001)
    result = check(repo, base, head, body("docs/big.md"), tmp_path)
    assert result.returncode == 1, result.stderr
    assert "(1001 lines changed, over 1000)" in result.stderr


def test_high_risk_reason_names_substring_rule_paths_and_truncates(repo, tmp_path):
    repo, base = repo
    paths = [f"docs/auth{i}.md" for i in range(6)]
    for path in paths:
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "auth docs")
    head = git(repo, "rev-parse", "HEAD")
    result = check(repo, base, head, multi_file_body(paths), tmp_path)
    assert result.returncode == 1, result.stderr
    assert "high-risk paths: docs/auth0.md, docs/auth1.md, docs/auth2.md, docs/auth3.md, docs/auth4.md, ...)" in result.stderr


@pytest.mark.parametrize("rc,state,gh_rc,fails", [
    (0, "success", 0, False),
    (78, "pending", 0, False),
    (1, "failure", 0, True),
    # Without the pending status an unreviewed PR would look green: fail closed.
    (78, "pending", 1, True),
    (0, "success", 1, False),
    (1, "failure", 1, True),
])
def test_workflow_publishes_review_status(tmp_path, rc, state, gh_rc, fails):
    step = WORKFLOW.read_text().split("      - name: Enforce covenant", 1)[1]
    shell = dedent(step.split("        run: |\n", 1)[1])
    mocks = f"""
        python() {{ return {rc}; }}
        gh() {{ printf '%s\\n' "$@" > gh-args; return {gh_rc}; }}
    """
    env = dict(os.environ, HEAD_SHA="a" * 40, GITHUB_REPOSITORY="test/example",
               GITHUB_SERVER_URL="https://github.com", GITHUB_RUN_ID="9",
               GOVERNANCE_POLICY_DIR="x", CANDIDATE_REPO="x", BASE_REF="staging",
               HEAD_REF="feature", BASE_SHA="b" * 40, PRIOR_PR_COUNT="0",
               RUNNER_TEMP=str(tmp_path))
    result = subprocess.run(["bash", "-e", "-c", dedent(mocks) + shell],
                            cwd=tmp_path, env=env, timeout=15)
    assert (result.returncode != 0) is fails
    args = (tmp_path / "gh-args").read_text().splitlines()
    assert f"repos/test/example/statuses/{'a' * 40}" in args
    assert f"state={state}" in args
    assert "context=Independent review" in args


@pytest.mark.parametrize("recorded", ["`HEAD`", "SHORT", "UPPER"])
def test_malformed_reviewed_sha_fails(repo, tmp_path, recorded):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    value = {"`HEAD`": f"`{head}`", "SHORT": head[:7], "UPPER": head.upper()}[recorded]
    text = body("docs/note.md", reviewer="R", decision="approve", reviewed=value)
    result = check(repo, base, head, text, tmp_path)
    assert result.returncode == 1
    assert "full 40-character lowercase commit SHA" in result.stderr


@pytest.mark.parametrize("risk", ["pending", "tbd"])
def test_high_risk_scope_needs_declared_risk_class_while_pending(repo, tmp_path, risk):
    repo, base = repo
    head = commit(repo, "AGENTS.md")
    result = check(repo, base, head, body("AGENTS.md", risk=risk), tmp_path)
    assert result.returncode == 1
    assert "requires Risk class: high" in result.stderr


def test_ordinary_scope_may_leave_risk_class_pending(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "docs/note.md")
    result = check(repo, base, head, body("docs/note.md", risk="pending"), tmp_path)
    assert result.returncode == 78, result.stderr


def test_high_risk_scope_with_high_risk_class_is_pending(repo, tmp_path):
    repo, base = repo
    head = commit(repo, "AGENTS.md")
    result = check(repo, base, head, body("AGENTS.md", risk="high"), tmp_path)
    assert result.returncode == 78, result.stderr


import refresh_pr_review  # noqa: E402


def settle(monkeypatch, review_states):
    """Run settle_governance against snapshots whose review status changes over time."""
    approved = {"state": "OPEN", "body": "b", "headRefOid": "h", "baseRefOid": "x", "number": 1}
    snapshots = []
    for state in review_states:
        rollup = [{"workflowName": "Git governance", "name": "Git operations covenant",
                   "detailsUrl": "https://github.com/o/r/actions/runs/5/job/6",
                   "status": "COMPLETED", "conclusion": "SUCCESS"}]
        if state:
            rollup.append({"__typename": "StatusContext", "context": "Independent review",
                           "state": state})
        snapshots.append(dict(approved, statusCheckRollup=rollup))
    calls = iter(snapshots)
    monkeypatch.setattr(refresh_pr_review, "belongs_to_review", lambda *a: True)
    pauses = []
    refresh_pr_review.settle_governance(
        "o/r", approved, lambda: next(calls), None, timeout=60, pause=pauses.append)
    return len(pauses)


def test_publisher_waits_for_independent_review_success(monkeypatch):
    assert settle(monkeypatch, [None, "PENDING", "SUCCESS"]) == 2


def test_publisher_rejects_failed_independent_review(monkeypatch):
    with pytest.raises(ValueError, match="Independent review status is FAILURE"):
        settle(monkeypatch, ["FAILURE"])
