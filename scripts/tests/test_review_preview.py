"""Offline controls. No GitHub session, runner token or configured provider."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap
import re
from unittest.mock import Mock

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from preview_coderabbit import SOURCE, preview
sys.path.insert(0, str(SOURCE))
import revalidate_covenant as covenant
import verify_review_attestation as verifier


def config(mode="single-human"):
    return {"repository": {"slug": "example/project", "integration_branch": "team/it's-$here",
                           "release_branch": "release"},
            "git_governance": {"operator_mode": mode}}


@pytest.mark.parametrize("mode", ["single-human", "small-team", "multi-human"])
def test_render_is_opaque_and_isolated(mode, tmp_path):
    files = preview(config(mode))
    expected = mode != "single-human"
    assert ("scripts/revalidate_covenant.py" in files) == expected
    assert (".github/workflows/git-governance.yml" in files) == expected
    policy = json.loads(files[".github/review-attestation-trust.json"])
    verifier.validate_policy(policy, "example/project")
    with pytest.raises(ValueError):
        verifier.validate_policy(policy, "another/project")
    for name, content in files.items():
        dest = tmp_path / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(content)
        if b"TRUSTED_BASE_BRANCHES_JSON:" in content:
            line = next(row for row in content.decode().splitlines() if "TRUSTED_BASE_BRANCHES_JSON:" in row)
            value = line.partition(":")[2].strip()
            assert "$" not in value
            assert json.loads(value[1:-1].replace("''", "'")) == policy["base_branches"]
    if expected:
        for name in ("check_git_governance.py", "framework_config.py"):
            shutil.copy(SCRIPTS / name, tmp_path / "scripts")
    for name in ("verify_review_attestation.py", "check_git_governance.py", "revalidate_covenant.py"):
        script = tmp_path / "scripts" / name
        if script.exists():
            subprocess.run([sys.executable, "-I", str(script), "--help"], check=True, capture_output=True)


def test_ambiguous_or_unknown_bindings_block_preview():
    with pytest.raises(ValueError):
        preview(config("unknown"))
    raw = config()
    raw["repository"]["integration_branch"] = "release"
    with pytest.raises(ValueError):
        preview(raw)


def test_second_page_change_holds_and_stable_scan_finds_both():
    api = Mock()
    head = "a" * 40
    rows = [dict(number=i, state="open", head=dict(sha=head if i in (1, 101) else "b" * 40))
            for i in range(1, 102)]
    api.get.side_effect = [rows[:100], [], rows[1:], []]
    with pytest.raises(ValueError, match="changed"):
        covenant.shared_head_prs(api, "example/project", head)
    api.get.side_effect = [rows[:100], rows[100:]] * 2
    assert covenant.shared_head_prs(api, "example/project", head) == [1, 101]


def test_expiry_and_revocation_do_not_reuse_earlier_approval(monkeypatch):
    monkeypatch.setattr(verifier.time, "time", lambda: 2)
    assert verifier.proof_expired(dict(denial_deadline="1970-01-01T00:00:03Z",
                                       decision_expiry="1970-01-01T00:00:02Z"))
    head = "a" * 40
    review = dict(id=10, user=dict(id=verifier.BOT_ID, type="Bot", login=verifier.LOGIN),
                  state="APPROVED", commit_id=head, submitted_at="2026-12-11T16:00:00Z",
                  html_url="https://github.com/example/project/pull/7#pullrequestreview-10")
    checks = [dict(id=20, name="CodeRabbit", app=dict(id=verifier.APP_ID, slug=verifier.SLUG),
                   head_sha=head, status="completed", conclusion="success")]
    def decide(records):
        return verifier.native_decision(records, checks, head, 7, "example/project")[0]
    assert decide([]) == 78
    assert decide([review]) == 0
    assert decide([review, dict(review, id=11, state="CHANGES_REQUESTED",
                                submitted_at="2026-12-11T16:01:00Z")]) == 1


@pytest.mark.parametrize("rc,expires_after,lost", [(0, 0, 0), (0, 1, 0), (0, 2, 2), (78, 2, 0)])
def test_publication_corrects_expired_statuses(rc, expires_after, lost):
    workflow = (SOURCE / "git-governance.yml").read_text()
    step = workflow.split("      - name: Publish final explicit head verdict", 1)[1]
    script = textwrap.dedent(step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0])
    harness = """
set -e
PHASE=final
calls=0
sleep(){ :; }
python3(){ [[ "$calls" -lt "$expires_after" ]]; }
timeout(){
  calls=$((calls+1))
  echo "$*" >&2
  [[ "$calls" -gt "$lost" ]] || return 124
}
"""
    # Only shell functions in this harness may service publication and time queries.
    result = subprocess.run(["/bin/bash", "-c", harness + script], timeout=5,
                            env=dict(PATH="/nonexistent", RC=str(rc), PROOF_DEADLINE="2",
                                     expires_after=str(expires_after), lost=str(lost)),
                            text=True, capture_output=True)
    assert result.returncode == 1, result.stderr
    states = re.findall(r"state=(\w+) .*?context=(Git operations covenant|Independent review)", result.stderr)
    assert {context: state for state, context in states} == {
        "Git operations covenant": "failure", "Independent review": "failure",
    }
    assert all(state != "success" for state, _ in states[expires_after:])


def test_governed_review_projection_is_readable_and_preserves_scope(tmp_path):
    import hashlib
    from types import SimpleNamespace
    import check_git_governance as checker
    import framework_config
    from template_quality import matrix_config
    data = matrix_config("multi", "multi-human", "default")
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(data))
    trust = tmp_path / "trust.json"
    trust.write_bytes(preview(data)[".github/review-attestation-trust.json"])
    repo = data["repository"]["slug"]
    scope = "## Changed-file manifest\n- `a<!--b-->c`\n"
    original = scope + "## Risk and review evidence\n- Risk class: high\n"
    head, base = "a" * 40, "b" * 40
    args = SimpleNamespace(repository=repo, pr=7, trust=trust, head=head, base=base,
                           framework_policy=cfg, validation_body=tmp_path / "body.md")
    api = Mock()
    api.get.return_value = dict(body=original, number=7, state="open", user=dict(id=99),
                                head=dict(sha=head, repo=dict(full_name=repo)),
                                base=dict(sha=base, ref="staging", repo=dict(full_name=repo)))
    result = dict(scope_sha256=hashlib.sha256(original.encode()).hexdigest(),
                  reason=f"https://github.com/{repo}/pull/7#pullrequestreview-10",
                  review_submitted_at="2026-12-11T16:00:00Z")
    verifier.validation_body(api, args, result, 0)
    projected = args.validation_body.read_text()
    assert projected.startswith(scope)
    assert checker.declared_manifest(projected) == {"a<!--b-->c"}
    checker.validate_review_evidence(projected, head_sha=head, high_risk=True,
                                     config=framework_config.load_framework_config(path=cfg))
