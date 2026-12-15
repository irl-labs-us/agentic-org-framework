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


@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("marker", ["````", "~~~~"])
def test_fenced_examples_do_not_replace_the_real_review(marker, ending):
    import check_git_governance as checker
    import governance_preflight
    import create_release_pr
    import sync_pr_manifest

    head = "a" * 40
    wrong = "~~~" if marker[0] == "`" else "```"
    title = "Changed-file manifest"
    lines = [
        "## Outcome", "<!--", "```md", "-->", "   " + marker + "md",
        wrong * 2, marker[:3], marker + " suffix", "    " + marker,
        "## Changed-file manifest", "- `example`", "## Risk and review evidence",
        "- Reviewed head SHA: " + head, "- Decision: approve", "<!--", "  " + marker * 2 + "\t ",
    ]
    example = ending.join(lines) + ending
    veto = ending.join(["## Risk and review evidence", "- Reviewed head SHA: " + head, "- Decision: block"])
    body = example + "## Changed-file manifest\n- `old`\n" + veto
    for edit in (replace_section, governance_preflight.replace_section,
                 create_release_pr.replace_body_section, sync_pr_manifest.replace_section):
        updated = edit(body, title, "- `new`")
        assert updated.startswith(checker._normalized_body(example))
        assert updated.endswith(checker._normalized_body(veto))
        assert checker.declared_manifest(updated) == {"new"}
        assert checker._field_lines(updated, "Risk and review evidence")["decision"] == ["block"]


@pytest.mark.parametrize("marker", ["```", "~~~"])
def test_unclosed_fence_holds_and_prevents_manifest_edits(marker):
    import governance_preflight
    import create_release_pr
    import sync_pr_manifest

    body = "## Changed-file manifest\n- `old`\n" + marker + "sample\n## Risk and review evidence"
    for edit, error in ((replace_section, ValueError), (governance_preflight.replace_section, ValueError),
                        (create_release_pr.replace_body_section, create_release_pr.ReleasePreparationError),
                        (sync_pr_manifest.replace_section, sync_pr_manifest.SyncError)):
        with pytest.raises(error, match="fence"):
            edit(body, "Changed-file manifest", "- `new`")


@pytest.mark.parametrize("opener", ["```py", "   ~~~ python"])
@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
def test_publisher_rejects_fenced_review_fields(opener, ending):
    from refresh_pr_review import review_decision
    head = "a" * 40
    fields = ending.join([opener, "- Reviewed head SHA: " + head, "- Decision: approve"])
    for text in (fields, fields + ending + opener.strip()[:3]):
        with pytest.raises(ValueError, match="fence"):
            review_decision(text, head)


@pytest.mark.parametrize("text", ["literal ```md", "literal\u2028~~~", "```a```", "    ~~~md",
                                  "- Approved path: `p<!--name`",
                                  "- Evidence references: checked handling of `<!--`"])
def test_inline_text_does_not_open_a_fence(text):
    from refresh_pr_review import review_decision
    head = "a" * 40
    assert review_decision(f"{text}\n- Reviewed head SHA: {head}\n- Decision: approve", head) == "approve"


@pytest.mark.parametrize("marker", ["```", "~~~"])
def test_fenced_heading_cannot_end_the_current_review(marker):
    from check_git_governance import _field_lines
    head = "a" * 40
    body = "\n".join([
        "## Risk and review evidence", marker + "md", "## Example",
        "- Reviewed head SHA: " + head, "- Decision: approve", marker,
        "- Reviewed head SHA: " + head, "- Decision: block",
    ])
    assert _field_lines(body, "Risk and review evidence")["decision"] == ["block"]


@pytest.mark.parametrize("boundary", ["    ## Example", "\t## Example", "\u2028## Example", "## Notes"])
def test_ambiguous_record_prevents_rewrites(boundary):
    import governance_preflight
    import create_release_pr
    import sync_pr_manifest

    body = ("## Changed-file manifest\n- `old`\n## Risk and review evidence\n"
            "- Decision: approve\n\n<!-- end list -->\n\n" + boundary + "\n\n- Decision: block\n")
    for edit, error in ((replace_section, ValueError), (governance_preflight.replace_section, ValueError),
                        (create_release_pr.replace_body_section, create_release_pr.ReleasePreparationError),
                        (sync_pr_manifest.replace_section, sync_pr_manifest.SyncError)):
        with pytest.raises(error, match="review field"):
            edit(body, "Changed-file manifest", "- `new`")


@pytest.mark.parametrize("prefix", ["    ", "\t", "   \t", "     "])
@pytest.mark.parametrize("heading", ["Authorized scope", "Other", "Changed-file manifest"])
@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
def test_indented_section_cannot_be_erased_or_duplicated(prefix, heading, ending):
    import governance_preflight
    import create_release_pr
    import sync_pr_manifest

    manifest = "Changed-file manifest"
    start = "## Outcome" if heading == manifest else "## Changed-file manifest\n- `old`"
    body = (start + ending + prefix + "## " + heading + "\r\n"
            "- Approved path: `important`\n## Evidence\rTests passed")
    for edit, error in ((replace_section, ValueError), (governance_preflight.replace_section, ValueError),
                        (create_release_pr.replace_body_section, create_release_pr.ReleasePreparationError),
                        (sync_pr_manifest.replace_section, sync_pr_manifest.SyncError)):
        with pytest.raises(error, match="indented"):
            edit(body, manifest, "- `new`")


@pytest.mark.parametrize("example", ["<!--\n    ## Example\n-->", "~~~md\n\t## Example\n~~~"])
def test_masked_indented_section_allows_rewrite(example):
    body = "## Outcome\n" + example + "\n## Changed-file manifest\n\n- `old`\n\n## Authorized scope\nKeep"
    assert replace_section(body, "Changed-file manifest", "- `new`") == body.replace("`old`", "`new`")


@pytest.fixture(params=["sync_pr_manifest", "create_release_pr", "governance_preflight", "refresh_pr_review"])
def legacy_edit(request):
    import importlib
    tool = importlib.import_module(request.param)
    if request.param == "create_release_pr":
        return tool.replace_body_section, tool.ReleasePreparationError
    return tool.replace_section, getattr(tool, "SyncError", ValueError)


@pytest.mark.parametrize("slashes", [1, 2, 3, 4])
def test_opener_escape_parity(legacy_edit, slashes):
    edit, error = legacy_edit
    prose = "Handle literal " + "\\" * slashes + "<!-- in user text."
    body = f"## Outcome\n{prose}\r## Changed-file manifest\n- `old`\n"
    if slashes % 2:
        assert prose in edit(body, "Changed-file manifest", "- `new`")
    else:
        with pytest.raises(error, match="unclosed"):
            edit(body, "Changed-file manifest", "- `new`")


@pytest.mark.parametrize("opener", ["    <!--", "\t<!--", " \ttext <!--", "    text <!--"])
def test_indented_opener_cannot_mask_a_boundary(legacy_edit, opener):
    edit, error = legacy_edit
    for content in ["## Risk and review evidence\n- Decision: block", "## Authorized scope"]:
        body = f"## Changed-file manifest\r\n{opener}\r{content}\n    -->\n## Evidence"
        with pytest.raises(error, match="indented"):
            edit(body, "Changed-file manifest", "- `new`")


@pytest.mark.parametrize("field", ["- Decision: block", "  + reviewed head SHA: pending"])
def test_comment_cannot_mask_raw_review_fields(legacy_edit, field):
    edit, error = legacy_edit
    body = f"## Changed-file manifest\n<!--\r## Risk and review evidence\r\n{field}\n-->\n## Evidence"
    with pytest.raises(error, match="review field"):
        edit(body, "Changed-file manifest", "- `new`")


def test_escaped_backtick_cannot_hide_a_real_comment_opener():
    from check_git_governance import GovernanceError, visible_sections
    with pytest.raises(GovernanceError, match="unclosed"):
        visible_sections(r"\`<!--`")
    assert visible_sections(r"\\`<!--`") == r"\\`<!--`"


def test_release_mode_cli_reports_malformed_body(monkeypatch, capsys):
    import create_release_pr as release

    def sync(**kwargs):
        assert kwargs["solo_mode"] is None
        return release.infer_release_sync_solo_mode("## Branch integration\n~~~")

    monkeypatch.setattr(sys, "argv", ["create_release_pr.py", "--sync-mechanical"])
    monkeypatch.setattr(release, "sync_release_pr_mechanical_sections", sync)
    with pytest.raises(SystemExit) as exc:
        release.main()
    assert exc.value.code == 1
    assert capsys.readouterr().err.startswith("FAIL: unclosed code fence")
    assert not release.infer_release_sync_solo_mode("## Git-work lease")
    assert release.infer_release_sync_solo_mode("## Branch integration\nsolo-operator mode")


@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r"])
def test_multiline_literal_marker_guidance(legacy_edit, ending):
    edit, error = legacy_edit
    example = "Use `literal\nmarker <!-- here` in prose."
    suffix = "\n## Changed-file manifest\n- `old`\n## Risk and review evidence\n- Decision: block"
    body = "## Outcome\n" + example + suffix
    with pytest.raises(error, match="fence multiline examples"):
        edit(body.replace("\n", ending), "Changed-file manifest", "- `new`")
    fenced = "## Outcome\n~~~text\n" + example + "\n~~~" + suffix
    result = edit(fenced.replace("\n", ending), "Changed-file manifest", "- `new`")
    assert example in result
    assert "- Decision: block" in result
    assert "- `new`" in result
