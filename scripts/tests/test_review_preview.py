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


@pytest.mark.parametrize("profile, expected", [("multi", True), ("solo", False), ("lightweight", False)])
def test_preview_uses_profile_default(profile, expected, tmp_path):
    from framework_config import load_framework_config
    from template_quality import matrix_config
    mode = "multi-human" if expected else "single-human"
    raw = matrix_config(profile, mode, "default")
    del raw["git_governance"]["operator_mode"]
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(raw))
    assert load_framework_config(path=cfg).git_governance.operator_mode == mode
    assert ("scripts/revalidate_covenant.py" in preview(raw)) is expected


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_veto_and_checker_agree_across_comment_boundary(newline):
    import check_git_governance as checker
    head = "a" * 40
    body = newline.join(["- `path<!--literal`", "## Risk and review evidence<!--",
                         "-->- Reviewed head SHA: " + head, "- Decision: block"])
    assert checker._field_lines(body, "Risk and review evidence")["decision"] == ["block"]
    holds, _ = verifier.independent_holds({"body": body}, [], "example/project", 7, head, "b"*40)
    assert holds == ["body: independent review hold"]


def test_slug_case_variants_keep_native_and_human_bindings():
    head, base = "a"*40, "b"*40
    repo = "Example/Project"
    policy = json.loads(preview(config())[".github/review-attestation-trust.json"])
    verifier.validate_policy(policy, repo)
    with pytest.raises(ValueError):
        verifier.validate_policy(policy, "Example/Other")
    meta = dict(number=7, state="open", user=dict(id=99), body="", changed_files=1, commits=1,
                head=dict(sha=head, repo=dict(full_name=repo.lower())),
                base=dict(sha=base, ref="release", repo=dict(full_name=repo.lower())))
    review = dict(id=10, user=dict(id=verifier.BOT_ID, type="Bot", login=verifier.LOGIN),
                  state="APPROVED", commit_id=head, submitted_at="2026-12-11T16:00:00Z",
                  html_url="https://github.com/example/project/pull/7#pullrequestreview-10")
    check = dict(id=20, name="CodeRabbit", app=dict(id=verifier.APP_ID, slug=verifier.SLUG),
                 head_sha=head, status="completed", conclusion="success")
    api = Mock()
    api.get.return_value = meta
    from unittest.mock import patch
    with patch.object(verifier, "pages", side_effect=[
            [dict(filename="readme")], [dict(sha=head)], [review], [check], [],
            [review], [check], []]):
        code, result = verifier.guard(api, policy, repo, 7, head, base)
    assert code == 0 and result["check_id"] == 20
    record = dict(repository=repo.lower(), pr=7, head=head, base=base,
                  review_evidence=f"- Reviewed head SHA: {head}\n- Decision: block")
    comment = dict(id=1, user=dict(id=99),
                   body="<!-- rolewise-governance-record:v1 -->\n" + json.dumps(record))
    assert verifier.independent_holds(meta, [comment], repo, 7, head, base)[0]
    review["html_url"] = review["html_url"].replace("/pull/", "/PULL/")
    with pytest.raises(ValueError):
        verifier.native_decision([review], [check], head, 7, repo)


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


@pytest.mark.parametrize("template", ["ai-review-guard.yml", "git-governance.yml"])
def test_late_check_reconciliation_uses_only_trusted_dispatch(template, tmp_path, monkeypatch):
    """Exercise the discovery program with no check_run for a late App result."""
    workflow = preview(config("multi-human"))[".github/workflows/" + template].decode()
    assert "  workflow_dispatch:\n    inputs:\n      pr:" in workflow
    assert "  check_run:\n    types: [created, completed, rerequested]" in workflow
    code = textwrap.dedent(workflow.split("<<'PY'\n", 1)[1].split("\n          PY\n", 1)[0])
    repo, sha = "example/project", "a" * 40
    pr = dict(number=7, state="open", head=dict(sha=sha), base=dict(repo=dict(full_name=repo)))
    event, output = tmp_path / "event", tmp_path / "output"
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_REPOSITORY", repo)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    def lookup(cmd, **kwargs):
        assert cmd[cmd.index("--method")+1] == "GET"
        rows = {"pulls/7": pr, "pulls?state=open&per_page=100&page=1": [pr]}
        return Mock(stdout=json.dumps(rows[cmd[-1].split(repo + "/")[1]]))
    monkeypatch.setattr(subprocess, "run", lookup)
    def run(ref, value):
        monkeypatch.setenv("GITHUB_REF", ref)
        event.write_text(json.dumps(dict(repository=dict(default_branch="main"), inputs=dict(pr=value))))
        exec(code, {})
    for ref, number in [("refs/heads/other", "7"), ("refs/tags/main", "7"),
                        ("refs/heads/main", "7\n8"), ("refs/heads/main", "0")]:
        with pytest.raises(SystemExit, match="Invalid refresh"):
            run(ref, number)
        assert not output.exists()
    run("refs/heads/main", "7")
    candidates = json.loads(output.read_text().partition("=")[2])
    if template == "ai-review-guard.yml":
        assert candidates == [7]
    else:
        assert candidates == [dict(head=sha, pr=7, anchors=[7], hint_incomplete=False)]


@pytest.mark.parametrize("template", ["ai-review-guard.yml", "git-governance.yml"])
def test_guard_repository_case_matching_keeps_branch_binding(template, tmp_path, monkeypatch):
    import time
    workflow = preview(config("multi-human"))[".github/workflows/" + template].decode()
    code = textwrap.dedent(workflow.split("      - id: metadata" if template == "ai-review-guard.yml"
                                         else "        id: metadata", 1)[1]
                          .split("<<'PY'\n", 1)[1].split("\n          PY\n", 1)[0])
    meta = dict(number=7, state="open", head=dict(sha="a" * 40, repo=dict(full_name="KING/repo")),
                base=dict(sha="b" * 40, repo=dict(full_name="king/REPO"), ref="main"))
    metadata, output = tmp_path / "live-pr.json", tmp_path / "output"
    for key, value in dict(GITHUB_REPOSITORY="king/repo", GITHUB_OUTPUT=str(output), PR_NUMBER="7",
                           TRUSTED_BASE_BRANCHES_JSON='["main"]', HEAD_SHA="a"*40, RUNNER_TEMP=str(tmp_path),
                           COVENANT_WORKER_DEADLINE=str(time.monotonic() + 240)).items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: Mock(stdout=metadata.read_text()))
    def run():
        metadata.write_text(json.dumps(meta))
        exec(code, {})
    run()
    assert "base=" + "b"*40 in output.read_text()
    output.unlink()
    for invalid in ["other/repo", "King/repo"]:
        meta["base"]["repo"]["full_name"] = invalid
        with pytest.raises(SystemExit):
            run()
        assert not output.exists()
    meta["base"]["repo"]["full_name"] = "king/repo"
    meta["base"]["ref"] = "Main"
    if template == "ai-review-guard.yml":
        run()
        assert "allowed=false" in output.read_text()
    else:
        with pytest.raises(SystemExit, match="Untrusted covenant base"):
            run()


def test_covenant_invalidates_both_contexts_before_validation():
    workflow = preview(config("multi-human"))[".github/workflows/git-governance.yml"].decode()
    step = workflow.split("      - name: Invalidate previous head verdict before validation", 1)[1]
    script = textwrap.dedent(step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0])
    harness = 'set -eu\ntimeout(){ echo "$*" >&2; }\n'
    result = subprocess.run(["/bin/bash", "-c", harness + script], timeout=5, check=True,
                            env=dict(PATH="/nonexistent", HEAD_SHA="a"*40, GITHUB_REPOSITORY="example/project",
                                     GITHUB_SERVER_URL="https://github.com", GITHUB_RUN_ID="42"),
                            text=True, capture_output=True)
    assert re.findall(r"state=pending -f context=(.*?) -f description=Full covenant pending", result.stderr) == [
        "Git operations covenant", "Independent review"]


@pytest.mark.parametrize("denial,expiry,expected", [
    (None, None, "none"), ("1970-01-01T00:00:04Z", "1970-01-01T00:00:02Z", "2.0"),
])
def test_advisory_deadline_is_explicit_and_never_extended(tmp_path, monkeypatch, denial, expiry, expected):
    workflow = preview(config())[".github/workflows/ai-review-guard.yml"].decode()
    code = textwrap.dedent(workflow.split('python3 - "$verdict" <<\'PY\'\n', 1)[1].split("\n          PY\n", 1)[0])
    verdict, output = tmp_path / "verdict", tmp_path / "output"
    verdict.write_text(json.dumps(dict(denial_deadline=denial, decision_expiry=expiry)))
    monkeypatch.setattr(sys, "argv", ["-", str(verdict)])
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    exec(code, {})
    assert output.read_text() == f"proof_deadline={expected}\n"


@pytest.mark.parametrize("template,step,contexts", [
    ("git-governance.yml", "Publish final explicit head verdict", ["Git operations covenant", "Independent review"]),
    ("ai-review-guard.yml", "Publish advisory exact-head evidence", ["Authenticated AI review #7"]),
])
@pytest.mark.parametrize("rc,deadline,expires_after,lost", [
    (0, "none", 0, ""), (0, "2", 10, ""), (78, "2", 10, ""),
    (0, "2", 0, ""), (0, "2", 1, "2"), (0, "2", 1, "2 3 4"),
    (0, "2", 2, "1 2"), (78, "2", 1, ""), (0, "", 0, ""),
])
def test_publication_corrects_expired_statuses(template, step, contexts, rc, deadline, expires_after, lost):
    workflow = preview(config("multi-human"))[".github/workflows/" + template].decode()
    script = textwrap.dedent(workflow.split("      - name: " + step, 1)[1]
                             .split("        run: |\n", 1)[1].split("\n      - name:", 1)[0])
    harness = """
set -e
calls=0
sleep(){ :; }
python3(){ [[ "$calls" -lt "$expires_after" ]]; }
timeout(){
  calls=$((calls+1))
  echo "attempt $*" >&2
  case " $lost " in *" $calls "*) return 124 ;; esac
  echo "accepted $*" >&2
}
"""
    # Test the final state at GitHub, distinguishing delivery failures from accepted writes.
    result = subprocess.run(["/bin/bash", "-c", harness + script], timeout=5,
                            env=dict(PATH="/nonexistent", RC=str(rc), PROOF_DEADLINE=deadline,
                                     expires_after=str(expires_after), lost=lost, PR_NUMBER="7"),
                            text=True, capture_output=True)
    expired = deadline != "none" and expires_after <= 2
    assert result.returncode == int(expired), result.stderr
    events = re.findall(r"^(attempt|accepted) .*?state=(\w+) .*?context=(.*?) -f", result.stderr, re.M)
    attempts = [(context, state) for action, state, context in events if action == "attempt"]
    accepted = {context: state for action, state, context in events if action == "accepted"}
    assert len(attempts) - sum(action == "accepted" for action, _, _ in events) == len(lost.split())
    if deadline != "none":
        assert all(state != "success" for _, state in attempts)
    expected = dict.fromkeys(contexts, "success" if deadline == "none" else "failure" if expired else "pending")
    if lost.startswith("2"):
        assert attempts[:3] == [(contexts[0], "pending"), (contexts[0], "failure"), (contexts[0], "failure")]
        if lost == "2 3 4":
            # Even a complete outage on the correction path can leave at most pending.
            expected[contexts[0]] = "pending"
    assert accepted == expected, result.stderr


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


@pytest.mark.parametrize("case", [
    "feature", "release", "history-limit", "base-advance", "branch-swap",
    "review-replaced", "check-replaced", "review-revoked", "pending", "wrong-repo",
])
def test_full_covenant_binds_checker_inputs_through_final_read(tmp_path, case):
    """Use real guard and body projection. Change only one input after the checker."""
    from types import SimpleNamespace
    from template_quality import matrix_config
    data = matrix_config("multi", "multi-human", "default")
    settings = data["repository"]
    repo = settings["slug"]
    args = SimpleNamespace(config=tmp_path / "config.json", trust=tmp_path / "trust.json",
                           repo=str(tmp_path), repository=repo, pr=7, head="a" * 40, base="b" * 40)
    args.trust.write_bytes(preview(data)[".github/review-attestation-trust.json"])
    settings["slug"] = "another/project" if case == "wrong-repo" else repo.upper()
    args.config.write_text(json.dumps(data))
    release = case in {"release", "wrong-repo"}
    pr = dict(number=args.pr, state="open", user=dict(id=42), changed_files=1, commits=1,
              body="## Risk and review evidence\n- Risk class: high\n",
              head=dict(sha=args.head, ref=settings["integration_branch"] if release else "feature",
                        repo=dict(full_name=repo)),
              base=dict(sha=args.base, ref=settings["release_branch"] if release else settings["integration_branch"],
                        repo=dict(full_name=repo)))
    route = f"repos/{repo}/pulls/7"
    checked, history, faults = [], [], []

    def get(path):
        if path == route:
            return json.loads(json.dumps(pr))
        if "pulls?state=open" in path:
            return [pr]
        if "pulls?state=all" in path:
            history.append(path)
            if case in {"release", "history-limit"}:
                start = len(history) * 100
                return [dict(number=i) for i in range(start, start + 100)]
            if checked and case in {"base-advance", "branch-swap"}:
                faults.append(case)
                if case == "base-advance":
                    pr["base"]["sha"] = "c" * 40
                else:
                    pr["head"]["ref"] = "other-feature"
            return [pr]
        if path.startswith(route + "/files?"):
            return [dict(filename="README.md")]
        if path.startswith(route + "/commits?"):
            return [dict(sha=args.head)]
        if "/comments?" in path:
            return []
        if path.startswith(route + "/reviews?"):
            if case == "pending":
                return []
            identity = 10
            state = "APPROVED"
            if checked and case in {"review-replaced", "review-revoked"}:
                faults.append(case)
                if case == "review-replaced":
                    identity = 11
                else:
                    state = "DISMISSED"
            return [dict(id=identity, user=dict(id=verifier.BOT_ID, type="Bot", login=verifier.LOGIN),
                         state=state, commit_id=args.head, submitted_at="2026-12-11T16:00:00Z",
                         html_url=f"https://github.com/{repo}/pull/7#pullrequestreview-{identity}")]
        if "/check-runs?" in path:
            identity = 20
            if checked and case == "check-replaced":
                faults.append(case)
                identity = 21
            return dict(total_count=1, check_runs=[
                dict(id=identity, name="CodeRabbit", app=dict(id=verifier.APP_ID, slug=verifier.SLUG),
                     head_sha=args.head, status="completed", conclusion="success")])
        pytest.fail(f"Unexpected endpoint {path}")

    def run(command, **kwargs):
        assert command[command.index("--prior-pr-count") + 1] == "0"
        checked.append(Path(command[command.index("--body-file") + 1]).read_text())
        return SimpleNamespace(returncode=0)

    api = SimpleNamespace(get=get)
    if case in {"base-advance", "branch-swap", "review-replaced", "check-replaced"}:
        with pytest.raises(ValueError, match="moved|ref names changed|approval evidence changed"):
            covenant.revalidate(api, args, run=run)
        assert faults and set(faults) == {case}
    else:
        expected = {"pending": 78, "review-revoked": 1, "wrong-repo": 1, "history-limit": 1}
        assert covenant.revalidate(api, args, run=run) == expected.get(case, 0)
        if case == "review-revoked":
            assert faults
    if case in {"history-limit", "wrong-repo"}:
        assert not checked
        assert len(history) == (30 if case == "history-limit" else 0)
    else:
        assert len(checked) == 1
        assert ("#pullrequestreview-10" in checked[0]) == (case != "pending")
        assert len(history) == (0 if release else 2)


@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r", "\u2028"])
def test_record_marker_agrees_with_workflow_on_create_and_edit(ending, tmp_path, monkeypatch):
    repo, head, base = "example/project", "a"*40, "b"*40
    meta = dict(number=7, state="open", user=dict(id=99), body="", head=dict(sha=head),
                base=dict(repo=dict(full_name=repo)))
    record = dict(repository=repo, pr=7, head=head, base=base,
                  review_evidence=f"- Reviewed head SHA: {head}\n- Decision: block")
    text = "<!-- rolewise-governance-record:v1 -->" + ending + json.dumps(record)
    comment = dict(id=2, user=dict(id=99), body=text)
    valid = ending != "\u2028"
    assert bool(verifier.independent_holds(meta, [comment], repo, 7, head, base)[0]) == valid

    workflow = preview(config("multi-human"))[".github/workflows/git-governance.yml"].decode()
    code = textwrap.dedent(workflow.split("<<'PY'\n", 1)[1].split("\n          PY\n", 1)[0])
    event, output = tmp_path / "event", tmp_path / "output"
    monkeypatch.setenv("GITHUB_EVENT_NAME", "issue_comment")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_REPOSITORY", repo)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    def lookup(cmd, **kwargs):
        rows = {"pulls/7": meta, "pulls?state=open&per_page=100&page=1": [meta]}
        return Mock(stdout=json.dumps(rows[cmd[-1].split(repo + "/")[1]]))

    monkeypatch.setattr(subprocess, "run", lookup)
    issue = dict(number=7, pull_request=dict(number=7))
    for current, prior in [(text, ""), ("edited", text)]:
        event.write_text(json.dumps(dict(issue=issue, comment=dict(comment, body=current),
                                         changes={"body": {"from": prior}})))
        try:
            exec(code, {})
        except SystemExit as exc:
            assert exc.code == 0
        candidates = json.loads(output.read_text().partition("=")[2])
        assert [item["pr"] for item in candidates] == ([7] if valid else [])
        output.unlink()


@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
def test_every_manifest_refresh_preserves_human_scope_and_block(ending):
    import check_git_governance as checker
    import governance_preflight
    import refresh_pr_review
    head = "a" * 40
    title = "Changed-file manifest"
    body = "## " + title + "\n- OLD" + ending + ending.join([
        "## Authorized scope", "- Approved path: OLD",
        "## Risk and review evidence", "- Reviewed head SHA: " + head, "- Decision: block"])
    for module in (governance_preflight, refresh_pr_review, verifier):
        updated = module.replace_section(body, title, "- NEW")
        assert checker.body_section(updated, title)[1].strip() == "- NEW"
        assert "- Approved path: OLD" in checker.body_section(updated, "Authorized scope")
        assert verifier.independent_holds({"body": updated}, [], "example/project", 7, head, "b"*40)[0]
