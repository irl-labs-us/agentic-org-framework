"""Run the installed read-only verifier against synthetic GitHub responses."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from preview_coderabbit import SOURCE, preview
sys.path.insert(0, str(SOURCE))
import verify_review_attestation as verifier

REPO, HEAD, BASE = "example/project", "a"*40, "b"*40
REF, TARGET = "feature", "release"
ROUTE = f"repos/{REPO}/pulls/7"
COMMENTS = f"repos/{REPO}/issues/7/comments"
CHECKS = f"repos/{REPO}/commits/{HEAD}/check-runs"
REVIEWS = ROUTE + "/reviews"
TRUST = ".github/review-attestation-trust.json"
SCRIPT = "scripts/verify_review_attestation.py"


def config(mode="single-human"):
    return {"repository": {"slug": REPO, "integration_branch": "team/it's-$here",
                           "release_branch": TARGET},
            "git_governance": {"operator_mode": mode}}


@pytest.mark.parametrize("mode", ["single-human", "small-team", "multi-human"])
def test_render_read_only_evidence_only(mode, tmp_path):
    files = preview(config(mode))
    assert set(files) == {TRUST, SCRIPT}
    policy = json.loads(files[TRUST])
    verifier.validate_policy(policy, REPO)
    with pytest.raises(ValueError):
        verifier.validate_policy(policy, "another/project")
    path = tmp_path / "verify.py"
    path.write_bytes(files[SCRIPT])
    cli = subprocess.run([sys.executable, "-I", str(path), "--help"], check=True,
                         capture_output=True, encoding="utf-8")
    assert "--base-ref" in cli.stdout and "--head-ref" in cli.stdout
    assert "--validation-body" not in cli.stdout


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
    assert set(preview(raw)) == {SCRIPT, TRUST}


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_checker_preserves_veto_across_comment_boundary(newline):
    import check_git_governance as checker
    head = "a" * 40
    body = newline.join(["- `path<!--literal`", "## Risk and review evidence<!--",
                         "-->- Reviewed head SHA: " + head, "- Decision: block"])
    assert checker._field_lines(body, "Risk and review evidence")["decision"] == ["block"]


@pytest.mark.parametrize("mode", [None, "single-human", "small-team", "multi-human"])
def test_preview_matches_config_normalization(tmp_path, mode):
    from framework_config import load_framework_config
    from template_quality import matrix_config

    raw = matrix_config("multi", mode or "multi-human", "custom")
    expected = preview(raw)
    if mode:
        raw["git_governance"]["operator_mode"] = " " + mode + "\t"
    else:
        del raw["git_governance"]["operator_mode"]
    raw["profile"] = "\tmulti "
    for key in ("slug", "integration_branch", "release_branch"):
        raw["repository"][key] = " " + raw["repository"][key] + " "
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(raw))
    loaded = load_framework_config(path=cfg)
    assert loaded.git_governance.operator_mode == (mode or "multi-human")
    assert preview(raw) == expected
    assert json.loads(expected[".github/review-attestation-trust.json"])["repository"] == loaded.repository.slug


@pytest.mark.parametrize("branch", [" release ", "  ", " -branch ", " refs/../invalid ", " bad branch "])
def test_preview_still_rejects_invalid_normalized_branches(branch):
    raw = config()
    raw["repository"]["integration_branch"] = branch
    with pytest.raises(ValueError):
        preview(raw)


def test_ambiguous_or_unknown_bindings_block_preview():
    with pytest.raises(ValueError):
        preview(config("unknown"))
    raw = config()
    raw["repository"]["integration_branch"] = "release"
    with pytest.raises(ValueError):
        preview(raw)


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
    for module in (governance_preflight, refresh_pr_review):
        updated = module.replace_section(body, title, "- NEW")
        assert checker.body_section(updated, title)[1].strip() == "- NEW"
        assert "- Approved path: OLD" in checker.body_section(updated, "Authorized scope")
        assert_block(updated)



@pytest.fixture(params=["sync_pr_manifest", "create_release_pr", "governance_preflight", "refresh_pr_review"])
def writer(request):
    import importlib
    tool = importlib.import_module(request.param)
    if request.param == "create_release_pr":
        return tool.replace_body_section, tool.ReleasePreparationError
    return tool.replace_section, getattr(tool, "SyncError", ValueError)


MANIFEST = "Changed-file manifest"
SCOPE = "## Authorized scope\n- Scope reference: task\n- Approved path: `new`"
VETO = f"## Risk and review evidence\n- Reviewed head SHA: {HEAD}\n- Decision: block"


def assert_block(body):
    import check_git_governance as checker
    assert checker._field_lines(body, "Risk and review evidence")["decision"] == ["block"]


@pytest.mark.parametrize("literal", ["`<!--`", "``a`<!--b``"])
def test_literal_comment_in_prose_does_not_hide_review(literal):
    assert_block(f"## Outcome\nHandle literal {literal} in paths.\n\n" + VETO)


@pytest.mark.parametrize("separator", ["\n", "\r", "\r\n"])
@pytest.mark.parametrize("prefix", ["", "\u00a0", "\u2028"])
def test_every_writer_preserves_non_target_sections(writer, prefix, separator):
    import check_git_governance as checker
    replace, _ = writer
    suffix = prefix + SCOPE + "\n" + prefix + VETO
    body = ("## Changed-file manifest\n- `old`\n\nNote: preserve literal `<!--` markers.\n\n"
            + suffix.replace("\n", separator))
    updated = replace(body, MANIFEST, "- `new`")
    assert checker._normalized_body(updated).endswith(suffix)
    assert checker.declared_manifest(updated) == {"new"}
    assert checker.declared_authorized_scope(updated) == ("new",)
    assert_block(updated)
    assert replace(updated, MANIFEST, "- `new`") == updated


@pytest.mark.parametrize("prefix", ["\u00a0", "\u2028"])
def test_inline_separator_is_not_a_heading_but_leading_whitespace_is(writer, prefix):
    replace, _ = writer
    body = "## Changed-file manifest\n- `old`\u2028## Not a heading\n" + prefix + VETO
    updated = replace(body, MANIFEST, "- `new`")
    assert "Not a heading" not in updated
    assert updated.endswith(prefix + VETO)
    assert_block(updated)


@pytest.mark.parametrize("ambiguity", ["<!-- unfinished", "\u00a0## Changed-file manifest"])
def test_ambiguous_edit_does_not_replace_sections(writer, ambiguity):
    replace, error = writer
    body = "## Changed-file manifest\n- `old`\n" + ambiguity + "\n" + VETO
    with pytest.raises(error):
        replace(body, MANIFEST, "- `new`")


class GitHub:
    def __init__(self):
        base = dict(sha=BASE, ref=TARGET, repo=dict(full_name=REPO))
        head = dict(sha=HEAD, ref=REF, repo=dict(full_name=REPO))
        self.pr = dict(number=7, state="open", user=dict(id=99), body="café", changed_files=1,
                       commits=1, head=head, base=base, additions=2, deletions=4)
        self.reviews = [dict(id=10, user=dict(id=verifier.BOT_ID, type="Bot", login=verifier.LOGIN),
                             state="APPROVED", commit_id=HEAD, submitted_at="2026-12-11T16:00:00Z",
                             html_url=f"https://github.com/{REPO}/pull/7#pullrequestreview-10")]
        association = dict(number=7, head=deepcopy(head), base=deepcopy(base))
        self.checks = [dict(id=20, name="CodeRabbit", app=dict(id=verifier.APP_ID, slug=verifier.SLUG),
                            head_sha=HEAD, status="completed", conclusion="success", pull_requests=[association])]
        self.files = [dict(filename="readme", status="modified")]
        self.commits = [dict(sha=HEAD)]
        self.comments = []
        self.calls = Counter()
        self.on_second = {}
        self.policy = json.loads(preview(config())[TRUST])
        self.deadline = float("inf")

    def get(self, path):
        route = path.partition("?")[0].lower()
        self.calls[route] += 1
        if self.calls[route] == 2 and route in self.on_second:
            self.on_second[route]()
        rows = {ROUTE: self.pr, ROUTE+"/files": self.files, ROUTE+"/commits": self.commits,
                REVIEWS: self.reviews, COMMENTS: self.comments,
                CHECKS: dict(total_count=len(self.checks), check_runs=self.checks)}
        if route == ROUTE + "/commits":
            page = int(path.rsplit("page=", 1)[1])
            return deepcopy(self.commits[(page-1)*100:page*100])
        return deepcopy(rows[route])

    def verify(self, repository=REPO):
        return verifier.guard(self, self.policy, repository, 7, HEAD, BASE, REF, TARGET)


@pytest.fixture
def api():
    return GitHub()


@pytest.mark.parametrize("prefix", ["", "    ## Example", "\t## Example", "\u00a0## Example",
                                     "\u2028## Example", "<div>\n## Example\n</div>"])
def test_legacy_markdown_never_authorizes(api, prefix):
    api.pr["body"] = (f"## Risk and review evidence\n- Reviewed head SHA: {HEAD}\n"
                      f"- Decision: approve\n\n<!-- end list -->\n\n{prefix}\n\n- Decision: block\n")
    code, result = api.verify()
    assert code == 1 and result["independent_holds"] and not result["evidence_verified"]


@pytest.mark.parametrize("legacy", ["- Independent review, when high risk: blocked",
                                    "- Decision: approve", "## Risk and review evidence",
                                    "Reviewed head SHA: pending", "<!-- rolewise-governance-record:v1 -->"])
def test_legacy_records_require_reconciliation_even_if_positive(api, legacy):
    api.pr["body"] = legacy
    code, result = api.verify()
    assert code == 1 and result["independent_holds"]
    assert result["native_code_approved"] and not result["evidence_verified"]


def test_verified_evidence_names_exact_branch_pair_and_reviews(api):
    code, result = api.verify(REPO.upper())
    assert code == 0 and result["native_code_approved"] and not result["evidence_verified"]
    assert result["native_state"] == "approved"
    assert result["schema"] == "review-evidence/v1" and result["provider"] == "coderabbit"
    assert (result["repository"], result["pr"]) == (REPO.upper(), 7)
    assert (result["base_ref"], result["head_ref"], result["base"], result["head"]) == (TARGET, REF, BASE, HEAD)
    assert (result["review_id"], result["check_id"]) == (10, 20)
    assert result["scope_sha256"] == hashlib.sha256("café".encode()).hexdigest()
    assert "approved" not in result
    assert all(api.calls[path] == 2 for path in (ROUTE, REVIEWS, COMMENTS, CHECKS))


@pytest.mark.parametrize("field", ["head", "base"])
@pytest.mark.parametrize("key", ["ref", "sha", "repo"])
def test_moved_revision_invalidates_evidence(api, field, key):
    change = {"ref": "team/it's-$here", "sha": "c"*40, "repo": {"full_name": "other/project"}}[key]
    api.on_second[ROUTE] = lambda: api.pr[field].update({key: change})
    with pytest.raises(ValueError, match="mismatch"):
        api.verify()


@pytest.mark.parametrize("side", ["head", "base"])
@pytest.mark.parametrize("key", ["ref", "sha"])
def test_previously_reviewed_association_does_not_cover_new_target(api, side, key):
    api.checks[0]["pull_requests"][0][side][key] = "c"*40
    assert api.verify()[0] == 78


def test_same_head_on_another_pr_cannot_authorize_this_pr(api):
    api.checks[0]["pull_requests"][0]["number"] = 8
    with pytest.raises(ValueError, match="binding"):
        api.verify()
    api.checks[0]["pull_requests"] = []
    assert api.verify()[0] == 78
    api.checks[0]["pull_requests"] = [dict(number=7, head=api.pr["head"], base=api.pr["base"])]
    api.reviews[0]["html_url"] = api.reviews[0]["html_url"].replace("/7#", "/8#")
    with pytest.raises(ValueError, match="inconsistent"):
        api.verify()


@pytest.mark.parametrize("change", ["null_user", "null_app", "wrong_login", "wrong_type",
                                    "wrong_slug", "wrong_name", "wrong_head", "pending_check"])
def test_unrelated_rows_never_grant_approval(api, change):
    review, check = api.reviews[0], api.checks[0]
    if change == "null_user":
        review["user"] = None
    elif change == "null_app":
        check["app"] = None
    elif change in ("wrong_login", "wrong_type"):
        review["user"][change[6:]] = "different"
    elif change == "wrong_slug":
        check["app"]["slug"] = "different"
    elif change == "wrong_name":
        check["name"] = "different"
    elif change == "wrong_head":
        review["commit_id"] = "d"*40
    else:
        check["status"] = "in_progress"
    assert api.verify()[0] == 78


@pytest.mark.parametrize("field", ["user", "app"])
def test_unrelated_null_identities_do_not_hide_native_evidence(api, field):
    rows = api.reviews if field == "user" else api.checks
    rows.append(dict(rows[0], id=34, **{field: None}))
    code, result = api.verify()
    assert code == 0 and (result["review_id"], result["check_id"]) == (10, 20)


@pytest.mark.parametrize("state,expected", [("CHANGES_REQUESTED", 1), ("DISMISSED", 1),
                                           ("PENDING", 78), ("COMMENTED", 78)])
def test_latest_native_review_controls_approval(api, state, expected):
    api.reviews.append(dict(api.reviews[0], id=11, state=state, submitted_at="2026-12-12T16:00:00Z"))
    assert api.verify()[0] == expected


def test_conflicting_simultaneous_reviews_deny(api):
    api.reviews.append(dict(api.reviews[0], id=11, state="COMMENTED"))
    assert api.verify()[0] == 1


def test_native_human_veto_requires_same_reviewer_to_withdraw(api):
    user = dict(id=77, type="User", login="reviewer")
    veto = dict(id=11, user=user, state="CHANGES_REQUESTED", submitted_at="2026-12-11T15:00:00Z")
    api.reviews.append(veto)
    assert api.verify()[0] == 1
    later = dict(veto, id=12, user=dict(id=78), state="APPROVED", commit_id=HEAD,
                 submitted_at="2026-12-12T00:00:00Z")
    api.reviews.append(later)
    assert api.verify()[0] == 1
    later["user"] = user
    later["commit_id"] = "c"*40
    assert api.verify()[0] == 1
    later["commit_id"] = HEAD
    assert api.verify()[0] == 0


@pytest.mark.parametrize("approval_id", [10_001, 9_999])
def test_same_second_withdrawal_requires_unambiguous_submission_order(api, approval_id):
    user = dict(id=77, type="User", login="reviewer")
    veto = dict(id=10_000, user=user, state="CHANGES_REQUESTED", submitted_at="2026-12-11T15:00:00Z")
    approval = dict(veto, id=approval_id, state="APPROVED", commit_id=HEAD)
    api.reviews.extend([veto, approval])
    assert api.verify()[0] == 1
    api.reviews[-2:] = [approval, veto]
    assert api.verify()[0] == 1
    approval["submitted_at"] = "2026-12-11T15:00:01Z"
    assert api.verify()[0] == 0


@pytest.mark.parametrize("count", [1, 10])
def test_legacy_scan_stops_at_deadline(api, monkeypatch, count):
    api.deadline = 90
    api.comments.extend(dict(record("approve"), id=i) for i in range(42, 42 + count))
    clock = Mock(monotonic=Mock(return_value=89))
    monkeypatch.setattr(verifier, "time", clock)
    parse = verifier.legacy_signal
    parsed = []

    def delayed(text):
        parsed.append(text)
        if len(parsed) == 2:
            clock.monotonic.return_value = api.deadline
        return parse(text)

    monkeypatch.setattr(verifier, "legacy_signal", delayed)
    with pytest.raises(ValueError, match="deadline"):
        api.verify()
    assert len(parsed) == 2


def record(decision="block", base=BASE, ending="\n", expiry="None"):
    fields = f"- Reviewed head SHA: {HEAD}\n- Decision: {decision}\n- Decision expiry: {expiry}"
    payload = dict(repository=REPO, pr=7, head=HEAD, base=base, review_evidence=fields)
    return dict(id=42, user=dict(id=99), body="<!-- rolewise-governance-record:v1 -->" + ending
                + json.dumps(payload))


@pytest.mark.parametrize("ending", ["\n", "\r\n", "\r", "\u2028"])
def test_record_marker_line_boundary(api, ending):
    api.comments.append(record(ending=ending))
    assert api.verify(REPO.upper())[0] == 1


@pytest.mark.parametrize("decision", ["block", "needs-work", "approve"])
def test_old_records_require_reconciliation_even_if_expired(api, decision):
    api.comments.extend([record(decision, base="c"*40, expiry="2000-01-01T00:00:00Z"),
                         dict(record("approve"), id=43)])
    assert api.verify()[0] == 1
    api.comments[0] = record("approve", expiry="2000-01-01T00:00:00Z")
    assert api.verify()[0] == 1


@pytest.mark.parametrize("change", ["check", "human", "dismiss", "scope", "veto", "expiry"])
def test_final_read_detects_movement(api, change):
    route, act = {
        "check": (CHECKS, lambda: api.checks[0].update(conclusion="failure")),
        "human": (REVIEWS, lambda: api.reviews.append(dict(id=11, user={"id": 31}, state="CHANGES_REQUESTED"))),
        "dismiss": (REVIEWS, lambda: api.reviews[0].update(state="DISMISSED")),
        "scope": (ROUTE, lambda: api.pr.update(body="changed scope")),
        "veto": (COMMENTS, lambda: api.comments.append(record())),
        "expiry": (COMMENTS, lambda: api.comments.append(record("approve", expiry="2099-01-01T00:00:00Z"))),
    }[change]
    api.on_second[route] = act
    with pytest.raises(ValueError, match="changed"):
        api.verify()


@pytest.mark.parametrize("key", ["additions", "deletions"])
@pytest.mark.parametrize("value", [False, -1, 2.0, "one", None])
def test_invalid_diff_counts_fail_closed(api, key, value):
    if value is None:
        del api.pr[key]
    else:
        api.pr[key] = value
    with pytest.raises(ValueError, match="coverage"):
        api.verify()


def test_diff_counts_cannot_change_during_lookup(api):
    api.on_second[ROUTE] = lambda: api.pr.update(additions=3)
    with pytest.raises(ValueError, match="changed"):
        api.verify()


def test_all_paths_and_diff_size_reported(api):
    api.files = [dict(filename="z", status="renamed", previous_filename="a"),
                 dict(filename="a", status="added")]
    api.pr["changed_files"] = 2
    code, result = api.verify()
    assert code == 0 and result["changed_paths"] == ["a", "z"] and result["changed_lines"] == 6


@pytest.mark.parametrize("path", [".coderabbit.config.ts", ".coderabbit/file.md", ".coderabbit.yaml",
                                  "scripts/verify_review_attestation.py", "scripts/review_policy.py", TRUST, ".agentic-org-scaffold/a"])
@pytest.mark.parametrize("field", ["filename", "previous_filename"])
def test_protected_control_changes_hold_on_either_side_of_rename(api, path, field):
    api.files[0][field] = path
    code, result = api.verify()
    assert code == 78 and not result["evidence_verified"] and result["protected_changes"] == [path]


@pytest.mark.parametrize("field", ["author", "committer"])
def test_reviewer_authorship_blocks_independent_approval(api, field):
    api.commits[0][field] = dict(id=verifier.BOT_ID)
    with pytest.raises(ValueError, match="authored"):
        api.verify()


@pytest.mark.parametrize("collection", ["files", "reviews", "comments", "checks", "commits"])
def test_incomplete_or_overlapping_pages_fail_closed(api, collection):
    if collection == "comments":
        api.comments.append(record())
    rows = getattr(api, collection)
    rows.append(rows[0])
    with pytest.raises(ValueError, match="overlapping"):
        api.verify()


def test_pagination_requires_stable_check_totals():
    api = Mock()
    api.get.side_effect = [dict(check_runs=[{}]*100, total_count=102), dict(check_runs=[{}], total_count=101)]
    with pytest.raises(ValueError, match="changed"):
        verifier.pages(api, CHECKS, "check_runs")


@pytest.mark.parametrize("case", ["clean", "veto", "protected", "oversized", "commented"])
def test_absence_requires_an_unobstructed_observation(api, case):
    api.checks.clear()
    if case == "commented":
        api.reviews[0]["state"] = "COMMENTED"
    else:
        api.reviews.clear()
    if case == "veto":
        api.comments.append(record("block"))
    if case == "protected":
        api.files[0]["filename"] = TRUST
    if case == "oversized":
        api.pr["commits"] = 251
    code, result = api.verify()
    assert code == (1 if case == "veto" else 78)
    assert result["native_state"] == ("absent" if case == "clean" else "unavailable")
    assert not result["native_code_approved"] and not result["evidence_verified"]


def test_author_coverage_bound(api):
    api.pr["commits"] = 251
    code, result = api.verify()
    assert code == 78 and result["native_state"] == "unavailable" and "review_id" not in result
    api.pr["commits"] = 250
    with pytest.raises(ValueError, match="coverage"):
        api.verify()
    api.commits.extend(dict(sha=f"{index:040x}") for index in range(249))
    assert api.verify()[0] == 0
    api.commits[-1].update(committer=dict(id=verifier.BOT_ID))
    with pytest.raises(ValueError, match="authored"):
        api.verify()


def test_github_transport_is_utf8_read_only(monkeypatch):
    def run(command, **kwargs):
        assert command == ["gh", "api", "--hostname", "github.com", "--method", "GET", ROUTE]
        assert kwargs["encoding"] == "utf-8" and kwargs["timeout"] <= 30
        return Mock(stdout='{"body":"café"}')
    monkeypatch.setattr(subprocess, "run", run)
    assert verifier.GitHub().get(ROUTE)["body"] == "café"


@pytest.mark.parametrize("event", ["valid", "encoding", "flush"])
def test_cli_requires_completed_success_even_if_stdout_blocks(api, tmp_path, monkeypatch, capsys, event):
    policy = tmp_path / "trust.json"
    policy.write_text(json.dumps(api.policy), encoding="utf-8")
    api.deadline = 90
    monkeypatch.setattr(verifier, "GitHub", lambda: api)
    monkeypatch.setattr(sys, "argv", ["verify", "--trust", str(policy), "--pr", "7", "--repository", REPO,
                                    "--head", HEAD, "--head-ref", REF, "--base", BASE, "--base-ref", TARGET])
    clock = Mock(time=Mock(return_value=0), monotonic=Mock(return_value=0))
    monkeypatch.setattr(verifier, "time", clock)
    dumps = json.dumps
    def encode(value, **kwargs):
        if event == "encoding":
            clock.monotonic.return_value = api.deadline
        return dumps(value, **kwargs)
    def output(value, **kwargs):
        if kwargs.get("file") is sys.stderr:
            return print(value, **kwargs)
        assert kwargs.get("flush")
        print(value)
        if event == "flush":
            clock.monotonic.return_value = api.deadline
    monkeypatch.setattr(json, "dumps", encode)
    monkeypatch.setattr(verifier, "print", output, raising=False)
    assert verifier.main() == (0 if event == "valid" else 1)
    result = json.loads(capsys.readouterr().out)
    assert result["evidence_verified"] is False
    assert list(tmp_path.iterdir()) == [policy]


@pytest.mark.parametrize("field", ["app_id", "bot_id", "login", "check_name", "repository", "base_branches"])
def test_policy_drift_never_reaches_api(api, field):
    api.policy[field] = "other"
    with pytest.raises(ValueError, match="Trusted policy"):
        api.verify()
    assert not api.calls


def test_current_head_veto_cannot_disappear_by_changing_base(api):
    api.comments = [record("block", base="c"*40)]
    assert api.verify()[0] == 1
    api.comments[0]["body"] = api.comments[0]["body"].replace("review_evidence", "omitted")
    assert api.verify()[0] == 1


def test_next_newer_check_with_failed_result_revokes_success(api):
    api.checks.append(dict(api.checks[0], id=21, conclusion="failure"))
    assert api.verify()[0] == 78


def test_embedded_parsers_match_checker_byte_for_byte():
    from sync_review_parser import parser_copies
    for path, actual, expected in parser_copies():
        assert actual == expected, f"{path}: run python scripts/sync_review_parser.py"


def test_sync_parser_without_site_packages(tmp_path):
    from shutil import copyfile
    for name in ("sync_review_parser.py", "check_git_governance.py", "refresh_pr_review.py", "governance_preflight.py"):
        copyfile(SCRIPTS / name, tmp_path / name)
    target = tmp_path / "refresh_pr_review.py"
    original = target.read_bytes()
    target.write_bytes(original.replace(b"def visible_sections(", b"def stale("))
    assert target.read_bytes() != original
    command = [sys.executable, "-I", "-S", str(tmp_path / "sync_review_parser.py")]
    subprocess.run(command, check=True, timeout=10)
    assert target.read_bytes() == original
    target.write_bytes(b"no markers")
    assert subprocess.run(command, timeout=10).returncode != 0
    assert target.read_bytes() == b"no markers"
