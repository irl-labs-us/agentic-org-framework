from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

import check_git_governance as governance  # noqa: E402


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(repo), *args],
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def governed_feature_repo(tmp_path: Path, changed_path: str = "app.py") -> tuple[Path, str, str, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "staging")
    git(repo, "config", "user.name", "Framework Fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    (repo / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(repo, "add", "seed.txt")
    git(repo, "commit", "-m", "seed")
    base_sha = git(repo, "rev-parse", "HEAD")
    git(repo, "switch", "-c", "feature/fixture")
    target = repo / changed_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("changed\n", encoding="utf-8")
    git(repo, "add", changed_path)
    git(repo, "commit", "-m", "feature")
    head_sha = git(repo, "rev-parse", "HEAD")
    high_risk = "auth" in changed_path
    body = repo / "pr-body.md"
    body.write_text(
        "## Outcome\n\nFixture outcome.\n\n"
        "## Coordination and scope\n\nFixture scope.\n\n"
        "## Changed-file manifest\n\n"
        f"- `{changed_path}`\n\n"
        "## Authorized scope\n\n"
        "- Scope reference: MISSION-001\n"
        f"- Approved path: `{changed_path}`\n\n"
        "## Risk and review evidence\n\n"
        f"- Risk class: {'high' if high_risk else 'ordinary'}\n"
        "- Reviewer: Independent Reviewer\n"
        f"- Reviewer independence: {'independent' if high_risk else 'not-required'}\n"
        "- Decision: approve\n"
        f"- Reviewed head SHA: {head_sha}\n"
        "- Policy/config version: agentic-org-config/v1\n"
        "- Evidence references: test://fixture\n"
        "- Decision timestamp: 2026-09-15T12:00:00Z\n"
        "- Decision expiry: None\n\n"
        "## Evidence\n\nFixture evidence.\n",
        encoding="utf-8",
    )
    return repo, base_sha, head_sha, body


def args_for(repo: Path, base_sha: str, head_sha: str, body: Path) -> argparse.Namespace:
    return argparse.Namespace(
        repo=str(repo),
        base_ref="staging",
        head_ref="feature/fixture",
        base_sha=base_sha,
        head_sha=head_sha,
        body_file=str(body),
        prior_pr_count=0,
        solo_mode=True,
    )


def test_feature_governance_validates_exact_diff_in_solo_mode(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)

    files, lines, high_risk = governance.validate(
        args_for(repo, base_sha, head_sha, body)
    )

    assert files == ["app.py"]
    assert lines == 1
    assert high_risk is False


def test_feature_governance_classifies_auth_scope_as_high_risk(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path, "src/auth_policy.py")

    files, _, high_risk = governance.validate(
        args_for(repo, base_sha, head_sha, body)
    )

    assert files == ["src/auth_policy.py"]
    assert high_risk is True


def test_feature_governance_rejects_nested_forbidden_artifacts(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path, "config/.env.local")

    with pytest.raises(governance.GovernanceError, match="forbidden local/generated artifacts"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


def test_feature_governance_rejects_manifest_mismatch(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    body.write_text(
        body.read_text(encoding="utf-8").replace("`app.py`", "`different.py`"),
        encoding="utf-8",
    )

    with pytest.raises(governance.GovernanceError, match="manifest mismatch"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


def test_governance_uses_configured_branch_names_and_paths(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path, "policy/critical.txt")
    raw = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    raw["repository"]["integration_branch"] = "develop"
    raw["repository"]["release_branch"] = "production"
    raw["git_governance"]["high_risk_paths"] = ["policy/"]
    config = repo / ".agentic-org.json"
    config.write_text(json.dumps(raw))
    body.write_text(
        body.read_text()
        .replace("Risk class: ordinary", "Risk class: high")
        .replace("Reviewer independence: not-required", "Reviewer independence: independent")
    )
    from framework_config import load_framework_config, policy_revision
    body.write_text(body.read_text().replace("agentic-org-config/v1", policy_revision(load_framework_config(path=config))))
    args = args_for(repo, base_sha, head_sha, body)
    args.base_ref = "develop"
    args.config = config

    files, _, high_risk = governance.validate(args)

    assert files == ["policy/critical.txt"]
    assert high_risk is True


def test_governance_rejects_placeholder_only_required_section(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    body.write_text(body.read_text().replace("Fixture outcome.", "TBD"))

    with pytest.raises(governance.GovernanceError, match="empty or placeholder-only"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


def test_governance_rejects_review_for_old_head(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    body.write_text(body.read_text().replace(head_sha, "0" * 40))

    with pytest.raises(governance.GovernanceError, match="not current head"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


@pytest.mark.parametrize("decision", ["block", "needs-work"])
def test_stale_non_approving_decision_reports_pending_review(tmp_path, decision):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    text = body.read_text().replace(head_sha, "0" * 40).replace("Decision: approve", f"Decision: {decision}")
    body.write_text(text)

    with pytest.raises(governance.GovernanceError, match="not current head") as exc:
        governance.validate(args_for(repo, base_sha, head_sha, body))
    assert "Review is pending for the new head" in str(exc.value)
    assert "review decision is" not in str(exc.value)


def test_governance_reports_files_outside_authorized_scope_separately(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    body.write_text(body.read_text().replace("Approved path: `app.py`", "Approved path: `docs/**`"))

    with pytest.raises(governance.GovernanceError, match="outside authorized scope: app.py"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


def test_high_risk_scope_requires_independent_approval(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path, "src/auth_policy.py")
    body.write_text(body.read_text().replace("Reviewer independence: independent", "Reviewer independence: not-required"))

    with pytest.raises(governance.GovernanceError, match="independent reviewer"):
        governance.validate(args_for(repo, base_sha, head_sha, body))


@pytest.mark.parametrize("decision", ["block", "needs-work"])
def test_non_approving_review_decision_blocks_validation(tmp_path, decision):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    body.write_text(body.read_text().replace("Decision: approve", f"Decision: {decision}"))

    with pytest.raises(governance.GovernanceError, match=f"review decision is {decision}") as exc:
        governance.validate(args_for(repo, base_sha, head_sha, body))
    assert "intentional review gate, not a code or test failure" in str(exc.value)
    assert "Editing the PR body reruns this check" in str(exc.value)


def test_small_team_config_drops_only_the_lease_requirement(tmp_path):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path)
    raw = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    raw["git_governance"]["operator_mode"] = "small-team"
    raw["git_governance"]["operators"] = ["Operator A", "Operator B"]
    raw["git_governance"]["operators_approver"] = "Operator A"
    (repo / ".agentic-org.json").write_text(json.dumps(raw))
    from framework_config import load_framework_config, policy_revision
    body.write_text(body.read_text().replace("agentic-org-config/v1", policy_revision(load_framework_config(repo=repo))))
    args = args_for(repo, base_sha, head_sha, body)
    args.solo_mode = None

    files, _, _ = governance.validate(args)
    assert files == ["app.py"]

    body.write_text(
        body.read_text(encoding="utf-8").replace("`app.py`", "`different.py`"),
        encoding="utf-8",
    )
    with pytest.raises(governance.GovernanceError, match="manifest mismatch"):
        governance.validate(args)


def _high_risk_review_by_principal(tmp_path, operator_mode):
    repo, base_sha, head_sha, body = governed_feature_repo(tmp_path, "src/auth_policy.py")
    raw = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    raw["leadership"]["principal"] = "Operator A"
    raw["git_governance"]["operator_mode"] = operator_mode
    if operator_mode == "small-team":
        raw["git_governance"]["operators"] = ["Operator A", "Operator B"]
        raw["git_governance"]["operators_approver"] = "Operator A"
    (repo / ".agentic-org.json").write_text(json.dumps(raw))
    from framework_config import load_framework_config, policy_revision
    body.write_text(body.read_text().replace("agentic-org-config/v1", policy_revision(load_framework_config(repo=repo))))
    body.write_text(
        body.read_text(encoding="utf-8").replace(
            "- Reviewer: Independent Reviewer", "- Reviewer: Operator A"
        ),
        encoding="utf-8",
    )
    args = args_for(repo, base_sha, head_sha, body)
    args.solo_mode = None if operator_mode == "small-team" else True
    return args


def test_small_team_principal_may_review_a_teammates_high_risk_work(tmp_path):
    args = _high_risk_review_by_principal(tmp_path, "small-team")

    _, _, high_risk = governance.validate(args)

    assert high_risk is True


def test_single_human_principal_still_cannot_review_high_risk_work(tmp_path):
    args = _high_risk_review_by_principal(tmp_path, "single-human")

    with pytest.raises(governance.GovernanceError, match="differ from the configured principal"):
        governance.validate(args)


@pytest.mark.parametrize(
    "path",
    [
        ".agentic-org.json",
        "CLAUDE.md",
        "scripts/check_git_governance.py",
        "scripts/check_pr_readiness.py",
        "scripts/create_feature_worktree.py",
        "scripts/create_release_pr.py",
        "scripts/sync_pr_manifest.py",
        "docs/coordination/GIT_OPERATIONS_COVENANT.md",
        "docs/coordination/GIT_WORK_REGISTRY.md",
        "docs/governance/AGENT_GOVERNANCE.md",
        "docs/operations/review-config.json",
    ],
)
def test_policy_paths_cannot_be_downgraded_by_configuration(path):
    assert governance.is_high_risk(path, ("unrelated/",))


def test_policy_revision_changes_when_policy_changes(tmp_path):
    from framework_config import parse_framework_config, policy_revision
    raw = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    first = policy_revision(parse_framework_config(raw, source_path=tmp_path / "config.json"))
    raw["git_governance"]["high_risk_paths"].append("payments/")
    second = policy_revision(parse_framework_config(raw, source_path=tmp_path / "config.json"))
    assert first != second


def test_default_high_risk_paths_are_generic():
    from framework_config import DEFAULT_HIGH_RISK_PATHS
    example = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    for paths in (DEFAULT_HIGH_RISK_PATHS, example["git_governance"]["high_risk_paths"]):
        assert not [p for p in paths if p.startswith(("backend/", "supabase/"))]
    assert not governance.is_high_risk("backend/server.py")


def test_lightweight_config_without_paths_gets_new_revision_from_new_defaults(tmp_path):
    from framework_config import DEFAULT_HIGH_RISK_PATHS, parse_framework_config, policy_revision
    raw = json.loads((SCRIPT_DIR.parent / ".agentic-org.example.json").read_text())
    raw["profile"] = "lightweight"
    raw["git_governance"].pop("high_risk_paths")
    source = tmp_path / "config.json"
    omitted = policy_revision(parse_framework_config(raw, source_path=source))
    raw["git_governance"]["high_risk_paths"] = list(DEFAULT_HIGH_RISK_PATHS)
    assert policy_revision(parse_framework_config(raw, source_path=source)) == omitted
    raw["git_governance"]["high_risk_paths"] += ["supabase/migrations/", "backend/server.py"]
    assert policy_revision(parse_framework_config(raw, source_path=source)) != omitted


def test_manifest_distinguishes_hidden_sections_from_literal_paths():
    body = """<!--
## Changed-file manifest
- `hidden`
-->
## Changed-file manifest
- `a<!--b-->c`
- `a<!--b` <!-- explanation -->
<!--
- `ignored`
-->
## Outcome
- `other`
"""
    assert governance.declared_manifest(body) == {"a<!--b-->c", "a<!--b"}
    with pytest.raises(governance.GovernanceError, match="duplicate"):
        governance.declared_manifest(body + "\n## Changed-file manifest\n- `extra`")


def test_visible_section_offsets_match_standalone_tools():
    import governance_preflight as preflight
    import refresh_pr_review as publisher
    tick = chr(96)
    path = "a<!--b-->c"
    source = (f"<!--\n## Authorized scope\n-->\n## Authorized scope\n- Scope reference: T\n"
              f"- Approved path: {tick}{path}{tick}\n## Outcome\nDone")
    assert governance.declared_authorized_scope(source) == (path,)
    for tool in (preflight, publisher):
        assert tool.visible_sections(source) == governance.visible_sections(source)
        updated = tool.replace_section(source, "Authorized scope", "new scope")
        assert updated.startswith("<!--\n## Authorized scope\n-->\n")
        assert updated.endswith("new scope\n\n## Outcome\nDone")


@pytest.mark.parametrize("opening,closing", [
    (" <!-- note\n-->", ""), ("", "<!-- note\n--> "),
    (" <!-- first\n-->", "<!-- second\n--> "),
])
def test_refresh_does_not_split_multiline_comments(opening, closing):
    import governance_preflight as preflight
    import refresh_pr_review as publisher
    old = f"## Changed-file manifest{opening}\n- `old`\n{closing}## Authorized scope\n- Scope reference: S\n- Approved path: `new`"
    for tool in (preflight, publisher):
        updated = tool.replace_section(old, "Changed-file manifest", "- `new`")
        assert governance.declared_manifest(updated) == {"new"}
        assert governance.declared_authorized_scope(updated) == ("new",)
        assert updated.count("<!--") == updated.count("-->")


@pytest.mark.parametrize("boundary", [
    "    ## Example", "\t## Example", " \t## Example", "\u00a0## Example",
    "\u2028## Example", "<div>\n## Example\n</div>", "## Notes",
])
def test_ambiguous_boundary_cannot_hide_a_later_block(tmp_path, boundary):
    repo, base, head, body = governed_feature_repo(tmp_path)
    original = body.read_text()
    governance.validate(args_for(repo, base, head, body))
    body.write_text(original.replace("## Evidence", f"<!-- end list -->\n\n{boundary}\n\n- Decision: block\n\n## Evidence"))
    with pytest.raises(governance.GovernanceError, match="review field|malformed line"):
        governance.validate(args_for(repo, base, head, body))
