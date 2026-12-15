import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from refresh_pr_review import replace_section


def test_manifest_refresh_preserves_scope_and_decision():
    source = "## Outcome\n\nReview the map.\n\n## Changed-file manifest\n\nold\n\n## Authorized scope\n\noriginal\n\n## Risk and review evidence\n\nblocked"
    result = replace_section(source, "Changed-file manifest", "- `map.js`")
    assert result == source.replace("old", "- `map.js`")
    assert replace_section(result, "Changed-file manifest", "- `map.js`") == result


def test_missing_section_and_duplicate_section():
    result = replace_section("Original description", "Changed-file manifest", "- `map.js`")
    assert result.startswith("Original description\n\n## Changed-file manifest")
    with pytest.raises(ValueError, match="duplicate"):
        replace_section(result + "\n## Changed-file manifest\n", "Changed-file manifest", "")


def test_unicode_name_matches_covenant_display(tmp_path, monkeypatch):
    import subprocess
    from refresh_pr_review import file_manifest

    monkeypatch.chdir(tmp_path)
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    git("init", "-q")
    git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "--allow-empty", "-qm", "base")
    Path("café.md").write_text("value")
    git("add", ".")
    git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "head")
    display = git("diff", "--name-only", "HEAD^", "HEAD")
    assert file_manifest("HEAD^", "HEAD") == (f"- `{display}`", 1)


def test_approved_governance_retries_sequentially(monkeypatch):
    import refresh_pr_review as mod
    import json

    base, head = "b" * 40, "a" * 40
    approved = dict(number=9, state="OPEN", body="approved", baseRefOid=base, headRefOid=head)
    jobs = {1: [101, "FAILURE"], 2: [102, "FAILURE"], 3: [103, "SUCCESS"], 4: [104, "SUCCESS"]}
    calls = []

    def live():
        checks = [dict(workflowName="Git governance", name="Git operations covenant",
                       status="COMPLETED", conclusion=result,
                       detailsUrl=f"https://github.com/org/app/actions/runs/{rid}/job/{job}")
                  for rid, (job, result) in jobs.items()]
        # The covenant passes while review is pending; approval is the status.
        checks.append(dict(context="Independent review", state="SUCCESS"))
        return dict(approved, statusCheckRollup=checks)

    def fake(*args):
        if args[1] == "api":
            return json.dumps(dict(head_sha=head, event="pull_request_target",
                                   path=".github/workflows/git-governance.yml",
                                   status="completed", conclusion="failure"))
        if args[2] == "view":
            return ("Git operations covenant\tPrepare trusted policy and candidate history\ttime   BASE_SHA: " + base +
                    "\nGit operations covenant\tCollect live pull-request metadata and branch history\ttime   PR_NUMBER: " + ("10" if args[3] == "4" else "9") + "\n")
        assert args[2] == "rerun" and args[-1] == "--failed"
        rid = int(args[3])
        calls.append(rid)
        jobs[rid] = [jobs[rid][0] + 100, "SUCCESS"]
        return ""

    monkeypatch.setattr(mod, "run", fake)
    mod.settle_governance("org/app", approved, live, {1, 2}, pause=lambda _: None)
    assert calls == [1, 2]
    mod.settle_governance("org/app", approved, live, None, pause=lambda _: None)
    assert calls == [1, 2]
    jobs[3][1] = "FAILURE"
    with pytest.raises(ValueError, match="Latest governance run"):
        mod.settle_governance("org/app", approved, live, None, pause=lambda _: None)
    with pytest.raises(ValueError, match="PR changed"):
        mod.settle_governance("org/app", dict(approved, body="stale"), live, None)
    assert calls == [1, 2]


def test_covenant_runs_resolves_short_check_run_url(monkeypatch):
    import refresh_pr_review as mod
    import json

    calls = []

    def fake(*args):
        calls.append(args)
        assert args[:3] == ("gh", "api", "repos/org/app/actions/jobs/555")
        return json.dumps(dict(id=555, run_id=77))

    monkeypatch.setattr(mod, "run", fake)
    snapshot = dict(statusCheckRollup=[
        dict(workflowName="Git governance", name="Git operations covenant", status="IN_PROGRESS",
             conclusion="", detailsUrl="https://github.com/org/app/runs/555?check_suite_focus=true"),
        dict(workflowName="Git governance", name="Git operations covenant", status="COMPLETED",
             conclusion="FAILURE", detailsUrl="https://github.com/org/app/actions/runs/70/job/500"),
    ])
    assert mod.covenant_runs(snapshot, "org/app") == {77: (555, "PENDING"), 70: (500, "FAILURE")}
    assert len(calls) == 1
    snapshot["statusCheckRollup"][0]["detailsUrl"] = "https://github.com/other/app/runs/555"
    with pytest.raises(ValueError, match="Unrecognized covenant check URL"):
        mod.covenant_runs(snapshot, "org/app")


@pytest.mark.parametrize("extra", [
    "- Decision: approve", "  - decision: block", "- Decision: invalid",
    "- Reviewed head SHA: stale", "  ## Changed-file manifest", "<!-- hidden -->",
])
def test_require_one_authoritative_record(extra):
    from refresh_pr_review import review_decision
    sha = "a" * 40
    fields = f"- Reviewed head SHA: {sha}\n- Decision: approve"
    assert review_decision(fields, sha) == "approve"
    with pytest.raises(ValueError):
        review_decision(fields + "\n" + extra, sha)


@pytest.mark.parametrize("separator", ["\n", "\r", "\r\n", "\u2028", "\u2029", "\f", "\v", "\x85"])
def test_review_uses_covenant_line_boundaries(separator):
    from check_git_governance import _field_lines
    from refresh_pr_review import review_decision
    head = "a" * 40
    fields = f"- Evidence references: checked{separator}- Reviewed head SHA: {head}\n- Decision: approve"
    parsed = _field_lines("## Risk and review evidence\n" + fields, "Risk and review evidence")
    if parsed.get("reviewed head sha") == [head]:
        assert review_decision(fields, head) == "approve"
    else:
        with pytest.raises(ValueError, match="Reviewed head SHA"):
            review_decision(fields, head)


@pytest.fixture
def matrix(monkeypatch):
    import json
    from types import SimpleNamespace
    import refresh_pr_review as mod
    from preview_coderabbit import preview

    workflow = preview({"repository": {"slug": "org/app", "integration_branch": "stage",
                                       "release_branch": "main"},
                        "git_governance": {"operator_mode": "multi-human"}})
    template = workflow[".github/workflows/git-governance.yml"].decode()
    head, base = "a" * 40, "b" * 40
    approved = dict(number=9, state="OPEN", body="approved", baseRefOid=base, headRefOid=head)
    job = f"Full covenant validation ({head})"
    assert "name: Full covenant validation (${{ matrix.candidate.head }})" in template
    assert 'for context in "Git operations covenant" "Independent review"' in template
    markers = ["COVENANT_HEAD_SHA=" + head, "COVENANT_BASE_SHA=" + base, "COVENANT_PR_NUMBER=9"]
    assert all("print('" + marker.split("=")[0] + "='" in template for marker in markers)
    metadata = "Resolve live candidate metadata"
    publish = "Publish final explicit head verdict"
    assert f"name: {metadata}" in template and f"name: {publish}" in template
    logs = "".join(f"{job}\t{metadata}\ttime {marker}\n" for marker in markers)
    logs += f"{job}\t{publish}\ttime   RC: 0\n"
    logs += f"{job}\t{publish}\ttime   PROOF_DEADLINE: none\n"
    url = "https://github.com/org/app/actions/runs/21"
    pair = [dict(context=context, state="SUCCESS", targetUrl=url)
            for context in ["Git operations covenant", "Independent review"]]
    check = dict(workflowName="Git governance", name=job, status="COMPLETED",
                 conclusion="SUCCESS", detailsUrl=url + "/job/401")
    data = SimpleNamespace(approved=approved, pair=pair, check=check, logs=logs,
                           detail=dict(id=21, path=".github/workflows/git-governance.yml",
                                       head_sha=base, event="workflow_run", status="completed"),
                           jobs=[dict(name=job, id=401, conclusion="success", status="completed"),
                                 dict(name="other", id=402, conclusion="failure", status="completed")])

    def fake(*args):
        if args[:3] == ("gh", "run", "view"):
            assert args[3] == "21" and "--log" in args
            return data.logs
        assert args[:2] == ("gh", "api")
        if "repos/org/app" in args:
            return json.dumps(dict(default_branch="main"))
        if "repos/org/app/actions/runs/21" in args:
            return json.dumps(data.detail)
        assert any(arg.startswith("repos/org/app/actions/runs/21/jobs") for arg in args)
        assert "--paginate" in args and "--slurp" in args
        return json.dumps([dict(total_count=2, jobs=data.jobs)])

    monkeypatch.setattr(mod, "run", fake)
    return data


def test_matrix_waits_for_both_fresh_statuses_and_exact_head_job(matrix):
    import refresh_pr_review as mod
    approved = matrix.approved

    def snapshot(*checks):
        return dict(approved, statusCheckRollup=list(checks))

    a, b = matrix.pair
    old = dict(b, targetUrl=b["targetUrl"].replace("/21", "/20"))
    final = snapshot(a, b)  # a workflow_run check may be displayed only on the default branch
    assert mod.observed_runs(final, "org/app") == {21}
    assert mod.observed_runs(snapshot(matrix.check, old), "org/app") == {20, 21}
    calls = iter([snapshot(matrix.check), snapshot(a), snapshot(a, old),
                  snapshot(a, dict(b, state="PENDING")), final, final])
    pauses = []
    mod.settle_governance("org/app", approved, lambda: next(calls), {20}, pause=pauses.append)
    assert len(pauses) == 4


@pytest.mark.parametrize("fault", ["old", "other_repo", "host", "wrong_pr", "wrong_base", "wrong_head",
                                   "wrong_workflow", "held", "duplicate", "failed", "moved"])
def test_matrix_rejects_unbound_or_stale_evidence(matrix, fault):
    import refresh_pr_review as mod
    before = {21} if fault == "old" else set()
    if fault in ("other_repo", "host"):
        for status in matrix.pair:
            status["targetUrl"] = status["targetUrl"].replace(
                "org/app" if fault == "other_repo" else "github.com", "other")
    elif fault == "wrong_workflow":
        matrix.detail["path"] = ".github/workflows/unrelated.yml"
    elif fault == "duplicate":
        matrix.pair.append(dict(matrix.pair[1], state="FAILURE"))
    elif fault == "failed":
        matrix.jobs[0]["conclusion"] = "failure"
    elif fault in ("wrong_pr", "wrong_base", "wrong_head", "held"):
        key = dict(wrong_pr="PR_NUMBER=", wrong_base="BASE_SHA=", wrong_head="HEAD_SHA=", held="RC: ")[fault]
        matrix.logs = matrix.logs.replace(key, key + "1")
    current = dict(matrix.approved, statusCheckRollup=matrix.pair)
    second = dict(current, body="changed") if fault == "moved" else current
    calls = iter([current, second])

    def pause(_):
        raise ValueError("held")

    with pytest.raises(ValueError):
        mod.settle_governance("org/app", matrix.approved, lambda: next(calls), before, pause=pause)


@pytest.mark.parametrize("state", ["PENDING", "SUCCESS"])
def test_matrix_finite_proof_requires_live_owner_verification(matrix, state):
    import refresh_pr_review as mod
    for check in matrix.pair:
        check["state"] = state
    matrix.logs = matrix.logs.replace("PROOF_DEADLINE: none", "PROOF_DEADLINE: 123456")
    matrix.logs += (f"{matrix.check['name']}\tPublish final explicit head verdict\ttime "
                    "Finite review proof; live owner verification required\n")
    current = dict(matrix.approved, statusCheckRollup=matrix.pair)
    with pytest.raises(ValueError, match="live owner verification required"):
        mod.settle_governance("org/app", matrix.approved, lambda: current, set(),
                              pause=lambda _: pytest.fail("finite proof must report a hold"))


def test_matrix_newer_job_invalidates_earlier_success(matrix):
    import refresh_pr_review as mod
    new = dict(matrix.check, status="IN_PROGRESS", detailsUrl=matrix.check["detailsUrl"].replace("/21/", "/22/"))
    current = dict(matrix.approved, statusCheckRollup=matrix.pair)
    later = dict(current, statusCheckRollup=[*matrix.pair, new])
    calls = iter([current, later])
    with pytest.raises(ValueError, match="statuses changed"):
        mod.settle_governance("org/app", matrix.approved, lambda: next(calls), set())


def test_manual_refresh_uses_default_branch_only(matrix):
    import refresh_pr_review as mod
    matrix.detail.update(event="workflow_dispatch", head_branch="feature")
    with pytest.raises(ValueError, match="default branch"):
        mod.matrix_verified("org/app", 21, matrix.approved)
    matrix.detail["head_branch"] = "main"
    assert mod.matrix_verified("org/app", 21, matrix.approved)


@pytest.mark.parametrize("code", ["78", "79"])
def test_matrix_pending_job_cannot_authorize_success(matrix, code):
    import refresh_pr_review as mod
    matrix.logs = matrix.logs.replace("RC: 0", "RC: " + code)
    assert not mod.matrix_verified("org/app", 21, matrix.approved)
