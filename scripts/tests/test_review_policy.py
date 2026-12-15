"""Exercise the actual adapter and the source-only comparison together."""
import json
from pathlib import Path
import subprocess
import sys
import time

import pytest

from test_review_preview import GitHub, REPO, TARGET, SCRIPTS
from template_quality import matrix_config
from framework_config import parse_framework_config, policy_revision
from review_policy import BINDING, compare


def inputs(path="feature.py", *, routine=False, governed=False, release=False):
    api = GitHub()
    api.files[0]["filename"] = path
    raw = matrix_config("multi", "multi-human" if governed else "single-human", "default")
    raw["repository"].update(slug=REPO, integration_branch="feature" if release else TARGET,
                             release_branch=TARGET if release else "production")
    cfg = parse_framework_config(raw, source_path=Path("config"))
    if routine:
        api.reviews.clear()
        api.checks.clear()
    code, obs = api.verify()
    inv = {k: obs[k] for k in BINDING}
    inv.update(schema="review-inventory/v1", policy=policy_revision(cfg), tier="routine", expires_at=int(time.time()) + 200,
               changed_paths=[path], changed_lines=6, legacy="clear", collector_exit=code,
               risk=None if routine else "Low",
               observed=dict(clean_start=True, checks=True, holds_reconciled=True, scope_reviewed=True))
    if not routine:
        inv.update(review_id=10, check_id=20)
        inv["observed"].update(independent_ai_review=True, full_coverage=True, provider_policy=True,
                               product_tests=True)
    return raw, cfg, inv, obs


@pytest.mark.parametrize("path,expected", [
    ("feature.py", "product"), ("user_auth.py", "high"), ("security.md", "controls"),
    ("scripts/review_policy.py", "controls"), ("AGENTS.md", "controls")])
def test_minimum_tier(path, expected):
    _, cfg, inv, obs = inputs(path)
    result = compare(cfg, inv, obs)
    assert result["tier"] == expected
    assert ("owner_controls" in result["unmet"]) == (expected == "controls")
    assert ("independent_design" in result["unmet"]) == (expected != "product")
    assert result["authorization"] is False


def test_routine_no_assessment_vs_missing_required_assessment():
    _, cfg, inv, obs = inputs("notes.md", routine=True)
    assert compare(cfg, inv, obs)["comparison"] == "consistent"
    inv["tier"] = "product"
    assert {"risk", "native_approval", "independent_ai_review"} <= set(compare(cfg, inv, obs)["unmet"])


@pytest.mark.parametrize("risk", ["Low", "Minimal", None, "Moderate", "low", "Unknown", True])
def test_threshold(risk):
    _, cfg, inv, obs = inputs()
    inv["risk"] = risk
    report = compare(cfg, inv, obs)
    assert (report["comparison"] == "consistent") == (risk in ("Minimal", "Low"))
    assert report["authorization"] is False


@pytest.mark.parametrize("key", BINDING + ("changed_lines", "changed_paths", "policy", "schema"))
def test_replay(key):
    _, cfg, inv, obs = inputs()
    inv[key] = "moved"
    with pytest.raises(ValueError):
        compare(cfg, inv, obs)


@pytest.mark.parametrize("key", ["review_id", "check_id", "collector_exit", "legacy"])
def test_missing_or_stale_evidence(key):
    _, cfg, inv, obs = inputs()
    inv[key] = False
    assert compare(cfg, inv, obs)["comparison"] == "hold"


def test_legacy_deletion_never_clears_a_known_hold():
    _, cfg, inv, obs = inputs()
    inv["legacy"] = "blocked"
    assert compare(cfg, inv, obs)["comparison"] == "hold"
    inv["legacy"] = "clear"
    inv["observed"]["holds_reconciled"] = False
    assert compare(cfg, inv, obs)["comparison"] == "hold"
    inv["observed"]["holds_reconciled"] = True
    obs["independent_holds"] = ["changes requested"]
    assert compare(cfg, inv, obs)["comparison"] == "hold"


def test_release_and_governed_requirements_are_additive():
    _, cfg, inv, obs = inputs(governed=True, release=True)
    expected = {"governed_mode", "covenant", "owner_release", "staging_verified", "independent_design", "independent_testing"}
    assert set(compare(cfg, inv, obs)["unmet"]) == expected
    inv["observed"].update(dict.fromkeys(expected, True))
    assert compare(cfg, inv, obs)["unmet"] == ["governed_mode"]
    inv["head_ref"] = obs["head_ref"] = "wrong"
    assert "release_source" in compare(cfg, inv, obs)["unmet"]


def test_comparison_cli_isolated(tmp_path):
    raw, _, inv, obs = inputs()
    cmd = [sys.executable, "-I", str(SCRIPTS / "review_policy.py")]
    for name, value in (("config", raw), ("inventory", inv), ("observation", obs)):
        path = tmp_path / name
        path.write_text(json.dumps(value))
        cmd.extend(["--"+name, str(path)])
    for expected in (0, 78, 1):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        assert result.returncode == expected, result.stdout + result.stderr
        assert json.loads(result.stdout)["authorization"] is False
        if expected == 0:
            inv["observed"]["checks"] = "true"
            (tmp_path / "inventory").write_text(json.dumps(inv))
        else:
            (tmp_path / "inventory").write_text('{"tier":"high","tier":"routine"}')



@pytest.mark.parametrize("age", [-60, 300, 301])
def test_expiry_and_future_times(age, monkeypatch):
    _, cfg, inv, obs = inputs()
    now = obs["observed_at"]
    monkeypatch.setattr("review_policy.time.time", lambda: now)
    obs["observed_at"] = now - age
    with pytest.raises(ValueError, match="expired"):
        compare(cfg, inv, obs)
    obs["observed_at"] = now
    inv["expires_at"] = now
    with pytest.raises(ValueError, match="expired"):
        compare(cfg, inv, obs)


@pytest.mark.parametrize("field,value", [("provider", "unapproved"), ("schema", "unknown"),
                                         ("evidence_verified", True)])
def test_unsupported_or_authoritative_adapter(field, value):
    _, cfg, inv, obs = inputs()
    obs[field] = value
    with pytest.raises(ValueError):
        compare(cfg, inv, obs)


@pytest.mark.parametrize("count,lines", [(21, 1), (2, 1001)])
def test_size_escalation(count, lines):
    _, cfg, inv, obs = inputs()
    for item in (inv, obs):
        item["changed_lines"] = lines
        item["changed_paths"] = [f"{n}.md" for n in range(count)]
    assert compare(cfg, inv, obs)["tier"] == "high"


@pytest.mark.parametrize("status,conclusion", [
    ("completed", "success"), ("completed", "skipped"), ("completed", "failure"),
    ("completed", "cancelled"), ("in_progress", None)])
def test_attempted_review_is_not_optional_absence(status, conclusion):
    _, cfg, inv, _ = inputs("notes.md", routine=True)
    api = GitHub()
    api.files[0]["filename"] = "notes.md"
    api.reviews.clear()
    api.checks[0].update(status=status, conclusion=conclusion)
    inv["collector_exit"], obs = api.verify()
    report = compare(cfg, inv, obs)
    assert report["comparison"] == "hold" and "native_approval" in report["unmet"]
    assert obs["native_state"] == "unavailable"


@pytest.mark.parametrize("left,right", [
    (REPO.upper(), REPO), (REPO, REPO.upper()), (REPO.upper(), REPO.upper()),
])
def test_only_repository_binding_ignores_ascii_case(left, right):
    _, cfg, inv, obs = inputs()
    inv["repository"], obs["repository"] = left, right
    assert compare(cfg, inv, obs)["comparison"] == "consistent"
    inv["head_ref"] = inv["head_ref"].upper()
    with pytest.raises(ValueError):
        compare(cfg, inv, obs)


@pytest.mark.parametrize("wrong", ["other/repo", "example/PROJECT ", "éxample/project", True, None])
def test_repository_must_match_trusted_policy_even_when_both_inputs_agree(wrong):
    _, cfg, inv, obs = inputs()
    inv["repository"] = obs["repository"] = wrong
    with pytest.raises(ValueError):
        compare(cfg, inv, obs)


@pytest.mark.parametrize("profile", ["solo", "lightweight", "multi"])
@pytest.mark.parametrize("mode", ["single-human", "small-team", "multi-human"])
def test_new_templates_isolate_legacy_governance(profile, mode):
    from scaffold_framework import desired_files
    from test_review_preview import verifier
    cfg = parse_framework_config(matrix_config(profile, mode, "default"))
    files = desired_files(SCRIPTS.parent, cfg)
    text = files[".github/pull_request_template.md"].decode()
    single = mode == "single-human"
    assert verifier.legacy_signal(text) is not single
    assert ("scripts/refresh_pr_review.py" in files) is not single
    assert ("scripts/check_git_governance.py" in files) is not single
    assert ("Review evidence link:" in text) is single
    assert verifier.legacy_signal("- Independent review, when high risk: block")
    assert "docs/coordination/PRODUCT_WORKFLOW.md" in files
    assert "scripts/validate_product_handoff.py" in files
    assert "templates/product-handoff.example.json" in files


def test_governed_config_and_unknown_history_cannot_compare_clean():
    _, cfg, inv, obs = inputs(governed=True)
    inv["observed"].update(covenant=True, clean_start=True)
    assert "governed_mode" in compare(cfg, inv, obs)["unmet"]
    _, cfg, inv, obs = inputs()
    inv["observed"].pop("clean_start", None)
    assert "clean_start" in compare(cfg, inv, obs)["unmet"]


def test_policy_is_importable_without_governed_modules(tmp_path):
    import shutil
    for name in ("framework_config.py", "review_policy.py"):
        shutil.copyfile(SCRIPTS / name, tmp_path / name)
    subprocess.run([sys.executable, "-BI", str(tmp_path / "review_policy.py"), "--help"],
                   check=True, capture_output=True, timeout=10)
