from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from framework_config import FrameworkConfigError, load_framework_config  # noqa: E402
from framework_doctor import diagnose  # noqa: E402
from scaffold_framework import (  # noqa: E402
    _engineering_standard,
    apply_changes,
    canonical_bootstrap_hashes,
    desired_files,
    plan_changes,
    specification_source,
)


SOURCE = Path(__file__).resolve().parents[2]


def write_config(
    target: Path,
    *,
    profile: str = "solo",
    operator_mode: str = "single-human",
    manifest_sync: bool = False,
    agent_sessions: str = "parallel",
) -> None:
    raw = json.loads((SOURCE / ".agentic-org.example.json").read_text())
    raw["profile"] = profile
    raw["repository"] = {
        "slug": "acme/widget",
        "remote": "upstream",
        "integration_branch": "develop",
        "release_branch": "production",
    }
    raw["git_governance"]["operator_mode"] = operator_mode
    raw["git_governance"]["agent_sessions"] = agent_sessions
    raw["modules"]["manifest_sync"] = manifest_sync
    if operator_mode == "small-team":
        raw["git_governance"]["operators"] = ["Ada Example", "Grace Example", "Alan Example"]
        raw["git_governance"]["operators_approver"] = "Ada Example"
    if operator_mode == "multi-human":
        raw["git_governance"]["ledger_url"] = "https://github.com/acme/widget/issues/42"
    else:
        raw["git_governance"]["ledger_url"] = None
    (target / ".agentic-org.json").write_text(json.dumps(raw), encoding="utf-8")


def install(target: Path) -> None:
    config = load_framework_config(repo=target, required=True)
    changes, hashes = plan_changes(target, desired_files(SOURCE, config))
    apply_changes(target, changes, hashes, specification_source(SOURCE))


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
@pytest.mark.parametrize("mode", ["single-human", "small-team", "multi-human"])
def test_engineering_review_is_required_for_every_installation(tmp_path, profile, mode):
    write_config(tmp_path, profile=profile, operator_mode=mode)
    install(tmp_path)
    startup = (tmp_path / "docs/coordination/AGENT_STARTUP.md").read_text(encoding="utf-8")
    required = startup.split("## Read when the task needs it")[0]
    assert "two materially distinct attempts" in required
    assert "two correction rounds per assignment" in required
    standard = required.split("## Engineering review and correction rounds\n", 1)[1].strip()
    matrix = (tmp_path / "docs/CONTROL_MATRIX.md").read_text(encoding="utf-8")
    _, separator, tiers = matrix.partition(
        "## Single-human review requirements\n"
    )
    assert bool(separator) == (mode == "single-human")
    skill = (SOURCE / "skills/agentic-org-git/SKILL.md").read_text(encoding="utf-8")
    assert standard in skill
    for phrase in ("independent design review", "root cause", "independent testing",
                   "If a cause recurs, pause immediately for architectural reassessment.",
                   "If findings persist after round two, stop and escalate.",
                   "explicit owner and Strategy Lead reauthorization",
                   "only the stated additional rounds, at most two",
                   "An unspecified count means zero.", "Keep cumulative counts",
                   "active correction time", "earliest limit"):
        assert phrase in standard
    if mode == "single-human":
        assert tiers.strip() in skill
        for phrase in ("automated checks", "independent AI review", "authenticated AI approval",
                       "explicit owner approval", "staging verification", "final owner approval",
                       "Low or Minimal", "human objections", "comparison only"):
            assert phrase in tiers
        instructions = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
        assert "Single-human review requirements in `docs/CONTROL_MATRIX.md`" in instructions
        assert "Markdown cannot grant approval" in instructions
        assert not (tmp_path / "docs/coordination/GIT_WORK_REGISTRY.md").exists()


@pytest.mark.parametrize("case", ["missing", "duplicate", "empty", "unbounded"])
def test_invalid_review_standard_stops_generation(tmp_path, case):
    heading = "\n#### Engineering review and correction rounds\n"
    end = "\n#### Next section\n"
    source = {"missing": end, "duplicate": heading * 2 + "text" + end,
              "empty": heading + end, "unbounded": heading + "text\n### Later" + end}
    (tmp_path / "FRAMEWORK.md").write_text(source[case], encoding="utf-8")
    with pytest.raises(FrameworkConfigError, match="engineering review standard"):
        _engineering_standard(tmp_path)


def test_scaffold_is_idempotent_and_uses_custom_branches(tmp_path: Path) -> None:
    write_config(tmp_path, operator_mode="multi-human", manifest_sync=True)
    install(tmp_path)
    config = load_framework_config(repo=tmp_path, required=True)
    changes, _ = plan_changes(tmp_path, desired_files(SOURCE, config))

    assert {change.action for change in changes} == {"unchanged", "preserve"}
    release = (tmp_path / ".github/workflows/release-pr-sync.yml").read_text()
    feature = (tmp_path / ".github/workflows/feature-pr-manifest-sync.yml").read_text()
    assert "branches: [develop]" in release
    assert "branches-ignore: [develop, production]" in feature


def test_adopter_carries_no_framework_copy_and_upgrades_from_the_framework(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)
    for name in (".agentic-org-scaffold", "FRAMEWORK.md", "OPERATIONS.md", "ASSESS.md", "MIGRATIONS.md",
                 "scripts/scaffold_framework.py", "scripts/framework_doctor.py",
                 "scripts/tests/test_agentic_org_framework.py"):
        assert not (tmp_path / name).exists(), name
    source = json.loads((tmp_path / ".agentic-org.generated.json").read_text())["source"]
    assert source["specification"].endswith("/FRAMEWORK.md") and source["sha256"]

    result = subprocess.run(
        [sys.executable, str(SOURCE / "scripts/scaffold_framework.py"), "--target", "."],
        cwd=tmp_path,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    assert result.returncode == 0, result.stderr
    assert "DRY RUN" in result.stdout
    assert "CONFLICT" not in result.stdout


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
def test_each_profile_scaffolds_and_passes_local_doctor(tmp_path: Path, profile: str) -> None:
    write_config(tmp_path, profile=profile)
    install(tmp_path)

    errors, _ = diagnose(tmp_path, load_framework_config(repo=tmp_path, required=True))

    assert errors == []
    registry = tmp_path / "docs/coordination/GIT_WORK_REGISTRY.md"
    assert not registry.exists()
    matrix = (tmp_path / "docs/CONTROL_MATRIX.md").read_text()
    assert "| lease-ledger |" not in matrix
    assert "| candidate-bound-review |" not in matrix
    assert "| repository-readiness |" in matrix


def test_lightweight_profile_installs_fewer_files_and_short_mission(tmp_path: Path) -> None:
    lightweight = tmp_path / "lightweight"
    solo = tmp_path / "solo"
    lightweight.mkdir()
    solo.mkdir()
    write_config(lightweight, profile="lightweight")
    write_config(solo, profile="solo")

    light_files = desired_files(
        SOURCE, load_framework_config(repo=lightweight, required=True)
    )
    solo_files = desired_files(SOURCE, load_framework_config(repo=solo, required=True))

    assert len(light_files) < len(solo_files)
    assert "docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md" in light_files
    assert "docs/coordination/MISSION_PACKET_TEMPLATE.md" not in light_files
    assert "docs/coordination/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md" not in light_files
    assert "scripts/check_git_governance.py" not in light_files
    assert "docs/governance/AGENT_GOVERNANCE.md" in light_files
    assert ".github/workflows/git-governance.yml" not in light_files
    lightweight_mission = light_files["docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md"]
    full_mission = solo_files["docs/coordination/MISSION_PACKET_TEMPLATE.md"]
    assert len(lightweight_mission) < len(full_mission)
    assert b"LIGHTWEIGHT_MISSION_TEMPLATE.md" in light_files["AGENTS.md"]


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
def test_single_human_mode_omits_coordination_contract(tmp_path: Path, profile: str) -> None:
    write_config(tmp_path, profile=profile)
    files = desired_files(SOURCE, load_framework_config(repo=tmp_path, required=True))

    pull_request_template = files[".github/pull_request_template.md"].decode()
    assert "docs/coordination/GIT_OPERATIONS_COVENANT.md" not in files
    assert ".github/workflows/git-governance.yml" not in files
    assert "scripts/check_git_governance.py" not in files
    assert "\n## Git-work lease\n" not in pull_request_template
    assert "Changed-file manifest" not in pull_request_template
    assert "check_pr_readiness.py" in pull_request_template


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
@pytest.mark.parametrize("operator_mode", ["single-human", "multi-human"])
def test_installed_mission_offers_optional_decision_rehearsal(tmp_path: Path, profile: str, operator_mode: str) -> None:
    write_config(tmp_path, profile=profile, operator_mode=operator_mode)
    files = desired_files(SOURCE, load_framework_config(repo=tmp_path, required=True))
    name = "LIGHTWEIGHT_MISSION_TEMPLATE.md" if profile == "lightweight" else "MISSION_PACKET_TEMPLATE.md"
    assert b"## Decision rehearsal (optional)" in files[f"docs/coordination/{name}"]
    assert "### II.9 Decision rehearsal (optional)" in (SOURCE / "FRAMEWORK.md").read_text()


def test_multi_profile_retains_lease_contract(tmp_path: Path) -> None:
    write_config(tmp_path, profile="multi", operator_mode="multi-human")
    files = desired_files(SOURCE, load_framework_config(repo=tmp_path, required=True))

    pull_request_template = files[".github/pull_request_template.md"].decode()
    covenant = files["docs/coordination/GIT_OPERATIONS_COVENANT.md"].decode()
    assert "\n## Git-work lease\n" in pull_request_template
    assert "https://github.com/acme/widget/issues/42#issuecomment-<digits>" in covenant


def test_governance_workflow_uses_trusted_base_policy() -> None:
    workflow = (SOURCE / ".github/workflows/git-governance.yml").read_text()

    assert "ready_for_review" in workflow
    assert "pull_request_target:" in workflow
    assert "path: trusted-policy" in workflow
    assert "path: candidate" in workflow
    assert 'remote add trusted-base "$GITHUB_WORKSPACE/trusted-policy"' in workflow
    assert "AGENTIC_ORG_BOOTSTRAP_HEAD_SHA" not in workflow


def test_scaffold_preserves_completed_charter(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)
    governed = tmp_path / "docs/governance/AGENT_GOVERNANCE.md"
    governed.write_text(governed.read_text() + "\nhuman edit\n")
    config = load_framework_config(repo=tmp_path, required=True)
    changes, hashes = plan_changes(tmp_path, desired_files(SOURCE, config))

    assert any(c.action == "preserve" and c.path.endswith("AGENT_GOVERNANCE.md") for c in changes)
    apply_changes(tmp_path, changes, hashes)
    assert governed.read_text().endswith("human edit\n")
    assert diagnose(tmp_path, config)[0] == []


def test_scaffold_can_explicitly_preserve_existing_human_file(tmp_path: Path) -> None:
    write_config(tmp_path)
    agents = tmp_path / "AGENTS.md"
    agents.write_text(
        "# Existing project rules\n\nRead `docs/coordination/AGENT_STARTUP.md`.\n"
    )
    config = load_framework_config(repo=tmp_path, required=True)
    changes, hashes = plan_changes(
        tmp_path,
        desired_files(SOURCE, config),
        preserve_existing={"AGENTS.md"},
    )

    assert any(c.action == "preserve" and c.path == "AGENTS.md" for c in changes)
    assert "AGENTS.md" not in hashes
    apply_changes(tmp_path, changes, hashes)

    manifest = json.loads((tmp_path / ".agentic-org.generated.json").read_text())
    assert "AGENTS.md" in manifest["preserved"]
    assert agents.read_text().startswith("# Existing project rules")
    errors, notes = diagnose(tmp_path, config)
    assert errors == []
    assert any("preserved human-owned" in note for note in notes)


def test_first_run_accepts_exact_files_from_github_template(tmp_path: Path) -> None:
    write_config(tmp_path)
    destination = tmp_path / ".github/pull_request_template.md"
    destination.parent.mkdir(parents=True)
    destination.write_bytes((SOURCE / ".github/pull_request_template.md").read_bytes())
    config = load_framework_config(repo=tmp_path, required=True)

    changes, _ = plan_changes(
        tmp_path,
        desired_files(SOURCE, config),
        bootstrap_hashes=canonical_bootstrap_hashes(SOURCE, config),
    )

    assert any(c.action == "update" and c.path == ".github/pull_request_template.md" for c in changes)


def test_disabled_modules_do_not_install_active_artifacts(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)

    assert not (tmp_path / ".github/workflows/release-pr-sync.yml").exists()
    assert not (tmp_path / "docs/customer-feedback/FEEDBACK_HARNESS.md").exists()
    startup = (tmp_path / "docs/coordination/AGENT_STARTUP.md").read_text()
    assert "customer-feedback" not in startup
    errors, _ = diagnose(tmp_path, load_framework_config(repo=tmp_path, required=True))
    assert errors == []


def test_doctor_reports_missing_and_unresolved_placeholder(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)
    pull_request = tmp_path / ".github/pull_request_template.md"
    pull_request.write_text(pull_request.read_text() + "\n{CEO}\n")
    (tmp_path / "docs/governance/AGENT_GOVERNANCE.md").unlink()

    errors, _ = diagnose(tmp_path, load_framework_config(repo=tmp_path, required=True))

    assert any("unresolved placeholder" in error for error in errors)
    assert any("missing required file" in error for error in errors)
    assert any("generated file drift" in error for error in errors)


def test_doctor_reports_missing_configured_remote_branch(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "remote", "add", "upstream", "https://github.com/acme/widget.git"],
        cwd=tmp_path,
        check=True,
    )

    errors, _ = diagnose(tmp_path, load_framework_config(repo=tmp_path, required=True))

    assert any("upstream/develop" in error for error in errors)
    assert any("upstream/production" in error for error in errors)


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
def test_small_team_mode_installs_governance_without_lease(tmp_path: Path, profile: str) -> None:
    write_config(tmp_path, profile=profile, operator_mode="small-team")
    files = desired_files(SOURCE, load_framework_config(repo=tmp_path, required=True))

    pull_request_template = files[".github/pull_request_template.md"].decode()
    covenant = files["docs/coordination/GIT_OPERATIONS_COVENANT.md"].decode()
    startup = files["docs/coordination/AGENT_STARTUP.md"].decode()
    assert ".github/workflows/git-governance.yml" in files
    assert "scripts/check_git_governance.py" in files
    assert "docs/coordination/GIT_WORK_REGISTRY.md" not in files
    assert "\n## Git-work lease\n" not in pull_request_template
    assert "\n## Changed-file manifest\n" in pull_request_template
    assert "draft at the first commit" in pull_request_template
    assert "upstream/develop" in pull_request_template
    assert "The operators are Ada Example, Grace Example and Alan Example." in covenant
    assert "approved by Ada Example" in covenant
    assert "Operator mode `small-team`" in startup
    assert "GIT_OPERATIONS_COVENANT.md" in startup
    assert "GIT_WORK_REGISTRY.md" not in startup


def test_small_team_mode_passes_doctor(tmp_path: Path) -> None:
    write_config(tmp_path, operator_mode="small-team", manifest_sync=True)
    install(tmp_path)
    config = load_framework_config(repo=tmp_path, required=True)

    errors, _ = diagnose(tmp_path, config)

    assert [error for error in errors if "remote" not in error] == []
    matrix = (tmp_path / "docs/CONTROL_MATRIX.md").read_text()
    for control in ("git-governance", "operator-roster", "claim-and-draft", "self-merge-review"):
        assert f"| {control} |" in matrix
    assert "| lease-ledger |" not in matrix


@pytest.mark.parametrize(
    "agent_sessions, present, absent",
    [
        ("parallel", "Agent sessions `parallel`", "Agent sessions `one`"),
        ("one", "Agent sessions `one`", "Agent sessions `parallel`"),
    ],
)
def test_agent_sessions_shape_startup_and_matrix(
    tmp_path: Path, agent_sessions: str, present: str, absent: str
) -> None:
    write_config(tmp_path, agent_sessions=agent_sessions)
    files = desired_files(SOURCE, load_framework_config(repo=tmp_path, required=True))

    startup = files["docs/coordination/AGENT_STARTUP.md"].decode()
    matrix = files["docs/CONTROL_MATRIX.md"].decode()
    assert present in startup
    assert absent not in startup
    assert ("| parallel-sessions |" in matrix) is (agent_sessions == "parallel")


def _source_files():
    # Keep ordinary ownership checks, including a caller's existing config.
    # Never direct the source read through an inherited Git index or worktree.
    allowed = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM",
               "GIT_TEST_ASSUME_DIFFERENT_OWNER"}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k in allowed}
    listing = subprocess.check_output(
        ["git", "-c", "core.fsmonitor=false", "ls-files", "-z"], cwd=SOURCE, env=env)
    return os.fsdecode(listing).split("\0")


def test_source_read_preserves_only_existing_ownership_trust(tmp_path, monkeypatch):
    # Simulate a foreign checkout, with and without explicit user trust.
    config = tmp_path / "global.gitconfig"
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "redirect"))
    config.write_text("[safe]\n    directory = " + str(SOURCE) + "\n")
    assert "FRAMEWORK.md" in _source_files()
    config.write_text("[safe]\n    directory = /unrelated\n")
    with pytest.raises(subprocess.CalledProcessError):
        _source_files()


@pytest.fixture(scope="session")
def tracked_source_files():
    # Collect before the function-scoped fixture isolates temporary Git repos.
    return _source_files()


@pytest.mark.parametrize("profile", ["lightweight", "solo", "multi"])
@pytest.mark.parametrize("mode", ["single-human", "small-team", "multi-human"])
@pytest.mark.parametrize("custom", [False, True])
def test_actual_tracked_template_adoption(tmp_path, profile, mode, custom, tracked_source_files):
    import shutil
    tracked = tracked_source_files
    for relative in filter(None, tracked):
        source = SOURCE / relative
        if source.is_file():
            dest = tmp_path / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    write_config(tmp_path, profile=profile, operator_mode=mode)
    if not custom:
        path = tmp_path / ".agentic-org.json"
        raw = json.loads(path.read_text())
        raw["repository"].update(remote="origin", integration_branch="staging", release_branch="main")
        path.write_text(json.dumps(raw))
    config = load_framework_config(repo=tmp_path, required=True)
    desired = desired_files(SOURCE, config)
    changes, hashes = plan_changes(tmp_path, desired, bootstrap_hashes=canonical_bootstrap_hashes(SOURCE, config))
    apply_changes(tmp_path, changes, hashes)
    assert diagnose(tmp_path, config)[0] == []
    assert not (tmp_path / ".github/workflows/template-quality.yml").exists()
    assert (tmp_path / ".github/workflows/git-governance.yml").exists() == (mode != "single-human")
    assert not any(c.action in {"create", "update", "remove", "conflict"} for c in plan_changes(tmp_path, desired)[0])


def test_custom_source_workflow_is_never_removed(tmp_path):
    write_config(tmp_path)
    workflow = tmp_path / ".github/workflows/git-governance.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("# customized\n")
    config = load_framework_config(repo=tmp_path, required=True)
    changes, hashes = plan_changes(tmp_path, desired_files(SOURCE, config), bootstrap_hashes=canonical_bootstrap_hashes(SOURCE, config))
    with pytest.raises(FrameworkConfigError):
        apply_changes(tmp_path, changes, hashes)
    assert workflow.read_text() == "# customized\n"


def test_legacy_manifest_charter_migrates_without_drift(tmp_path):
    import hashlib
    write_config(tmp_path)
    install(tmp_path)
    manifest_path = tmp_path / ".agentic-org.generated.json"
    manifest = json.loads(manifest_path.read_text())
    charter = tmp_path / "docs/governance/AGENT_GOVERNANCE.md"
    manifest["files"]["docs/governance/AGENT_GOVERNANCE.md"] = hashlib.sha256(charter.read_bytes()).hexdigest()
    manifest.pop("seed_once")
    manifest_path.write_text(json.dumps(manifest))
    charter.write_text(charter.read_text() + "\nOwner approved revised policy.\n")
    config = load_framework_config(repo=tmp_path, required=True)
    assert diagnose(tmp_path, config)[0] == []
    install(tmp_path)
    assert "Owner approved revised policy." in charter.read_text()
    assert "docs/governance/AGENT_GOVERNANCE.md" not in json.loads(manifest_path.read_text())["files"]


def test_installation_does_not_claim_mission_readiness(tmp_path):
    from framework_doctor import diagnose_readiness
    write_config(tmp_path)
    install(tmp_path)
    assert diagnose(tmp_path, load_framework_config(repo=tmp_path, required=True))[0] == []
    assert diagnose_readiness(tmp_path, "mission")[0]
    assert not (tmp_path / "FRAMEWORK.md").exists()
    assert not (tmp_path / "scripts/conformance/reference_adapter.py").exists()  # optional module, off by default
    mission = (tmp_path / "docs/coordination/MISSION_PACKET_TEMPLATE.md").read_text()
    assert "upstream/develop" in mission
    assert "origin/" not in mission


def test_upgrade_removes_an_old_bundle_and_its_folders(tmp_path: Path) -> None:
    write_config(tmp_path)
    install(tmp_path)
    manifest_path = tmp_path / ".agentic-org.generated.json"
    manifest = json.loads(manifest_path.read_text())
    old = tmp_path / ".agentic-org-scaffold/scripts/conformance/protocol.py"
    old.parent.mkdir(parents=True)
    old.write_text("old bundle copy\n")
    spec = tmp_path / "FRAMEWORK.md"
    spec.write_text("old spec copy\n")
    import hashlib
    for path in (old, spec):
        manifest["files"][str(path.relative_to(tmp_path))] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest))
    install(tmp_path)
    assert not (tmp_path / ".agentic-org-scaffold").exists()
    assert not spec.exists()
