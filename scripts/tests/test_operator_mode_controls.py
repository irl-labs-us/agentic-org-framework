from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_evidence_gate as gate  # noqa: E402

NOW = "Current gate: G1\n"


def scaffold(tmp_path: Path, operator_mode: str) -> Path:
    raw = json.loads((ROOT / ".agentic-org.example.json").read_text(encoding="utf-8"))
    raw["profile"] = "lightweight"
    raw["git_governance"]["operator_mode"] = operator_mode
    raw["git_governance"].pop("high_risk_paths", None)
    if operator_mode == "small-team":
        raw["git_governance"]["operators"] = ["Your Name", "Peer"]
        raw["git_governance"]["operators_approver"] = "Your Name"
    target = tmp_path / operator_mode
    target.mkdir()
    (target / ".agentic-org.json").write_text(json.dumps(raw), encoding="utf-8")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target), "--apply"],
        check=True,
        capture_output=True,
    )
    return target


def doctor(target: Path) -> str:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts/framework_doctor.py"), "--repo", str(target)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    ).stdout


def test_single_human_gets_short_checklist_without_publisher(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Before opening or updating a pull request" in agents
    assert "refresh_pr_review" not in agents
    assert "governance_preflight" not in agents
    assert not (target / "scripts/refresh_pr_review.py").exists()
    assert (target / ".github/workflows/product-checks.yml").is_file()
    assert "[unconfigured] product checks" in doctor(target)


def test_small_team_keeps_covenant_ritual(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "small-team")
    agents = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "## After every agent push to a feature PR" in agents
    assert (target / "scripts/refresh_pr_review.py").is_file()
    assert (target / ".github/workflows/product-checks.yml").is_file()


def test_configured_product_checks_are_kept_on_rerun(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    workflow = target / ".github/workflows/product-checks.yml"
    workflow.write_text("name: Product checks\n# configured by the owner\n", encoding="utf-8")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target), "--apply"],
        check=True,
        capture_output=True,
    )
    assert "configured by the owner" in workflow.read_text(encoding="utf-8")
    assert "[unconfigured] product checks" not in doctor(target)


def test_doctor_reports_missing_checker_instead_of_crashing(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    (target / "scripts/check_evidence_gate.py").unlink()
    output = doctor(target)
    assert "Traceback" not in output
    assert "missing required file: scripts/check_evidence_gate.py" in output


def test_comment_opener_inside_inline_code_fails_closed() -> None:
    body = "## Evidence gate\n\n- Serves gate: G1\n\nThe checker fails on an unclosed `<!--`.\n"
    with pytest.raises(gate.GateError, match="unclosed"):
        gate.check(NOW, body)


def test_unclosed_comment_outside_code_still_fails() -> None:
    with pytest.raises(gate.GateError, match="unclosed"):
        gate.check(NOW, "## Evidence gate\n<!--\n- Serves gate: G1\n")


def test_gate_id_with_trailing_underscore_can_be_served() -> None:
    assert gate.check("Current gate: G_\n", "## Evidence gate\n- Serves gate: G_\n").gate == "G_"


def test_italic_value_is_unwrapped_and_lone_underscore_is_empty() -> None:
    assert gate.check(NOW, "## Evidence gate\n- Serves gate: _G1_\n").gate == "G1"
    with pytest.raises(gate.GateError, match="names no gate"):
        gate.check(NOW, "## Evidence gate\n- Serves gate: _\n")


def test_triple_backticks_cannot_hide_an_override() -> None:
    body = (
        "## Evidence gate\n\n- Serves gate: G9\nsee ```x\n<!--\n- Override reason: hidden\n"
        "- Override approved by: Owner\n- Override date: 2026-12-11\n```\n"
    )
    with pytest.raises(gate.GateError, match="unclosed"):
        gate.check(NOW, body, principal="Owner")


OVERRIDE = "- Override reason: hidden\n- Override approved by: Owner\n- Override date: 2026-12-11\n"
HIDING_BODIES = [
    "## Evidence gate\n\n- Serves gate: G9\n-   note\n    <!--\n" + "".join("    " + line + "\n" for line in OVERRIDE.splitlines()),
    "## Evidence gate\n\n- Serves gate: G9\n1.  note\n    <!--\n" + "".join("    " + line + "\n" for line in OVERRIDE.splitlines()),
    "## Evidence gate\n\n- Serves gate: G9\n-\tnote\n\t<!--\n" + "".join("\t" + line + "\n" for line in OVERRIDE.splitlines()),
    "## Evidence gate\n\n- Serves gate: G9\n```x`y\n<!--\n" + OVERRIDE,
    "## Evidence gate\n\n- Serves gate: G9\n```\n<!--\n```\n" + OVERRIDE,
    "## Evidence gate\n\n- Serves gate: G9\nsee <!-- here\n" + OVERRIDE,
]


@pytest.mark.parametrize("body", HIDING_BODIES)
def test_any_unclosed_comment_opener_fails_closed(body: str) -> None:
    with pytest.raises(gate.GateError, match="unclosed"):
        gate.check(NOW, body, principal="Owner")


def test_doctor_warns_when_product_checks_job_is_misnamed(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    (target / ".github/workflows/product-checks.yml").write_text(
        "name: CI\njobs:\n  test:\n    runs-on: ubuntu-latest\n", encoding="utf-8"
    )
    assert "no job in .github/workflows/product-checks.yml is named" in doctor(target)


def test_doctor_warns_when_only_the_workflow_is_named_product_checks(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    (target / ".github/workflows/product-checks.yml").write_text(
        "name: Product checks\njobs:\n  test:\n    runs-on: ubuntu-latest\n", encoding="utf-8"
    )
    assert "no job in .github/workflows/product-checks.yml is named" in doctor(target)


def _required_part(target: Path) -> str:
    startup = (target / "docs/coordination/AGENT_STARTUP.md").read_text(encoding="utf-8")
    assert "## Read when the task needs it" in startup
    return startup.split("## Read when the task needs it")[0]


def test_scaffold_contribution_to_single_human_startup_reading(tmp_path: Path) -> None:
    """Guards what the scaffold itself adds; adopters' filled-in strategy and context add more."""

    target = scaffold(tmp_path, "single-human")
    required_part = _required_part(target)
    assert "FRAMEWORK.md` (canonical" not in required_part
    required = ["AGENTS.md", "docs/coordination/AGENT_STARTUP.md"] + [
        line.split("`")[1] for line in required_part.splitlines() if line.startswith("- `")
    ]
    total = sum((target / path).stat().st_size for path in required)
    assert "AGENT_GOVERNANCE.md`" not in required_part
    assert total < 15_000, (total, required)


def test_safety_obligations_stay_in_required_reading(tmp_path: Path) -> None:
    for mode in ("single-human", "small-team"):
        required_part = _required_part(scaffold(tmp_path, mode))
        assert "docs/governance/AGENT_GOVERNANCE_SUMMARY.md" in required_part
        assert "at 100% the phase stops" in required_part
        assert "Appendix E" in required_part
        assert "Appendix B" in required_part
        assert "§II.2" in required_part


def test_governed_modes_require_the_covenant_before_work(tmp_path: Path) -> None:
    assert "GIT_OPERATIONS_COVENANT.md" in _required_part(scaffold(tmp_path, "small-team"))
    assert "GIT_OPERATIONS_COVENANT.md" not in _required_part(scaffold(tmp_path, "single-human"))


def test_plugin_skills_match_framework() -> None:
    import build_plugin_skills

    assert build_plugin_skills.main(["--check"]) == 0


def test_skill_sections_are_complete_and_skip_fenced_headings() -> None:
    import build_plugin_skills

    text = (ROOT / "FRAMEWORK.md").read_text(encoding="utf-8")
    git = build_plugin_skills.extract(text, "### III.8 ")
    assert git.startswith("### III.8 ") and "### III.9 " not in git
    strategy = build_plugin_skills.extract(text, "## Part I ")
    assert "## Vision" in strategy and "## Part II " not in strategy


def test_full_charter_is_indexed_for_production_and_high_risk(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    startup = (target / "docs/coordination/AGENT_STARTUP.md").read_text(encoding="utf-8")
    index = startup.split("## Read when the task needs it")[1]
    assert "`docs/governance/AGENT_GOVERNANCE.md`" in index
    assert "high-risk change" in index
    assert (target / "docs/governance/AGENT_GOVERNANCE_SUMMARY.md").is_file()


def test_skill_frontmatter_is_strict_yaml_compatible() -> None:
    import json as _json

    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        lines = path.read_text(encoding="utf-8").split("\n")
        assert lines[0] == "---" and lines[3] == "---", path
        assert lines[1].startswith("name: ") and ":" not in lines[1][len("name: "):], path
        key, value = lines[2].split(": ", 1)
        assert key == "description" and isinstance(_json.loads(value), str), path


def test_handshake_matches_the_summary_policy() -> None:
    for name in ("FRAMEWORK.md", "templates/MISSION_PACKET_TEMPLATE.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "I have read the current Agent Governance Charter" not in text, name
        assert "agent governance summary" in text, name


def test_summary_keeps_every_baseline_prohibition() -> None:
    summary = (ROOT / "templates/AGENT_GOVERNANCE_SUMMARY_TEMPLATE.md").read_text(encoding="utf-8")
    for phrase in ("sensitive", "manipulate a person", "high-impact", "fine-tune",
                   "privacy, security and legal review", "formal policy amendment",
                   "Missing evidence never counts as a pass"):
        assert phrase in summary, phrase


def test_skills_are_portable_across_agents(tmp_path: Path) -> None:
    import install_skills

    names = install_skills.install(tmp_path / "skills")
    assert len(names) == 11 and all(name.startswith("agentic-org-") for name in names)
    for name in names:
        text = (tmp_path / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert f"\nname: {name}\n" in text
        assert "](../" not in text and "](OPERATIONS" not in text
    assert install_skills.install(tmp_path / "skills") == names
    (tmp_path / "skills/agentic-org-git/SKILL.md").write_text("---\nname: mine\n---\n")
    with pytest.raises(SystemExit):
        install_skills.install(tmp_path / "skills")


def test_plugin_manifests_agree() -> None:
    import json as _json

    claude = _json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    codex = _json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    assert claude["name"] == codex["name"] == "agentic-org"
    assert claude["version"] == codex["version"] and claude["license"] == codex["license"] == "MIT"
    assert codex["skills"] == "./skills/"
    for path in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
        entries = _json.loads((ROOT / path).read_text(encoding="utf-8"))["plugins"]
        assert [entry["name"] for entry in entries] == ["agentic-org"], path


def test_installer_checks_everything_before_writing(tmp_path: Path) -> None:
    import install_skills

    dest = tmp_path / "skills"
    (dest / "agentic-org-git").mkdir(parents=True)
    (dest / "agentic-org-git/SKILL.md").write_text("---\nname: mine\n---\n")
    (dest / "agentic-org-adopt").symlink_to(tmp_path)
    with pytest.raises(SystemExit):
        install_skills.install(dest)
    assert sorted(path.name for path in dest.iterdir()) == ["agentic-org-adopt", "agentic-org-git"]


def test_installer_removes_its_own_stale_skills(tmp_path: Path) -> None:
    import install_skills

    dest = tmp_path / "skills"
    install_skills.install(dest)
    stale = dest / "agentic-org-old"
    stale.mkdir()
    (stale / "SKILL.md").write_text(f"---\nname: agentic-org-old\n---\n{install_skills.MARKER}\n")
    install_skills.install(dest)
    assert not stale.exists()


def test_startup_rules_are_complete_without_the_specification(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    startup = (target / "docs/coordination/AGENT_STARTUP.md").read_text(encoding="utf-8")
    head, rest = startup.split("Read these before substantive work", 1)
    assert "is not copied into this repository" in head
    required = rest.split("## Read when the task needs it")[0]
    for phrase in ("who will accept and use the result", "risk tier", "escalation owner",
                   "hypotheses tried in order", "smallest safe handoff"):
        assert phrase in required, phrase
    assert not (target / "FRAMEWORK.md").exists()
    manifest = json.loads((target / ".agentic-org.generated.json").read_text(encoding="utf-8"))
    assert manifest["source"]["version"]
    assert manifest["source"]["revision"] is None or len(manifest["source"]["revision"]) == 40


def test_doctor_notes_a_repository_generated_from_another_version(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    path = target / ".agentic-org.generated.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["source"]["version"] = "0.0.1"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert "[differs] generated from framework 0.0.1" in doctor(target)


def test_inline_startup_rules_still_match_the_specification() -> None:
    spec = (ROOT / "FRAMEWORK.md").read_text(encoding="utf-8")
    for phrase in ("will accept and use the result", "escalate proposed strategy changes rather than adopting them",
                   "Hypotheses tried, in order", "prefer the smallest sufficient solution and justify any added complexity",
                   "will not hide problems or avoid required review to improve a metric", "smallest safe handoff", "Spend consumed across every agent"):
        assert phrase in spec, phrase


def test_revision_is_not_taken_from_an_enclosing_repository(tmp_path: Path) -> None:
    import scaffold_framework

    outer = tmp_path / "product"
    copy = outer / "tools/framework"
    copy.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(outer)], check=True)
    (copy / "FRAMEWORK.md").write_text("spec\n", encoding="utf-8")
    assert scaffold_framework.specification_source(copy, outer)["revision"] is None


def _set_budget(target: Path, allocation: str, spent: str) -> None:
    import re as _re

    now = target / "docs/operations/NOW.md"
    text = now.read_text(encoding="utf-8")
    text = _re.sub(r"^- Allocation:.*$", f"- Allocation: {allocation}", text, flags=_re.M)
    text = _re.sub(r"^- Spent to date:.*$", f"- Spent to date: {spent}", text, flags=_re.M)
    now.write_text(text, encoding="utf-8")


def test_doctor_reports_the_dollar_checkpoint_from_entered_spend(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    assert "[unconfigured] budget: set a dollar allocation" in doctor(target)
    _set_budget(target, "$400", "not yet entered")
    assert "$400.00 allocated; no spend entered yet" in doctor(target)
    _set_budget(target, "$400", "$310 (from the usage report)")
    assert "(77%): freeze scope" in doctor(target)
    _set_budget(target, "$1,200.50", "$600")
    out = doctor(target)
    assert "(49%)" in out and "report progress" not in out
    _set_budget(target, "$400", "$1,000")
    out = doctor(target)
    assert "[stop] budget" in out and "phase has stopped" in out and "PASS" in out


@pytest.mark.parametrize("value", ["400k", "USD 400", "about $100", "$1.200,50", "$300 then $50 more", "-50"])
def test_doctor_refuses_to_guess_unreadable_amounts(tmp_path: Path, value: str) -> None:
    target = scaffold(tmp_path, "single-human")
    _set_budget(target, value, "not yet entered")
    assert "could not read Allocation" in doctor(target)


def test_budget_is_read_only_from_its_own_section(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    _set_budget(target, "$100", "$40")
    now = target / "docs/operations/NOW.md"
    now.write_text(now.read_text(encoding="utf-8") + "\n## Elsewhere\n\n- Allocation: $5000\n", encoding="utf-8")
    assert "$40.00 of $100.00 entered (40%)" in doctor(target)
    now.write_text(now.read_text(encoding="utf-8").replace("## Budget", "## Spending"), encoding="utf-8")
    assert "add the ## Budget block" in doctor(target)


def _ledger_row(target: Path, row: str) -> None:
    ledger = target / "docs/operations/EVIDENCE_LEDGER.md"
    ledger.write_text(ledger.read_text(encoding="utf-8") + row + "\n", encoding="utf-8")


def test_ledger_checks_format_and_flags_obvious_non_customers(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    for row in (
        "| 2026-12-10 | Customer A, owner-operator | Compared two sites by rent | Shortlist | Keep rent sort | Add rent filter |",
        "| 2026-12-09 | Customer D, real estate agent | Said \\| is confusing | Share | Keep share | None needed |",
        "| 2026-12-08 | Claude's cafe owner | Asked for parking data | Search | Add parking | Scope it |",
    ):
        _ledger_row(target, row)
    out = doctor(target)
    # A label screen cannot tell a cafe named Claude's from the assistant: it asks a person to review.
    assert "2 customer observation(s) passed" in out and "ERROR: evidence ledger" not in out
    assert "[review] evidence ledger row 3: source \"Claude's cafe owner\"" in out
    for row in (
        "| 2026-12-11 | Build chat with the principal | Asked for a map | Map | Build it | Ship |",
        "| 2026-13-45 | Customer B | Said x@y.com | Map | None | None |",
        "| 2026-12-11 | Customer C | | Map | x | y |",
    ):
        _ledger_row(target, row)
    out = doctor(target)
    assert "[review] evidence ledger row 4: source 'Build chat with the principal'" in out
    assert "row 5: date must be a real YYYY-MM-DD date" in out and "row 5: contains an email address" in out
    assert "row 6: needs all six fields" in out


def test_ledger_ignores_other_tables(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    ledger = target / "docs/operations/EVIDENCE_LEDGER.md"
    ledger.write_text(ledger.read_text(encoding="utf-8") + "\n## Glossary\n\n| Term | Meaning |\n| --- | --- |\n| Journey | A path |\n", encoding="utf-8")
    out = doctor(target)
    assert "evidence ledger row" not in out and "0 customer observation(s)" in out


@pytest.mark.parametrize("allocation,spent,expected", [
    ("$9", "$8.10", "[stop] budget: $8.10 of $9.00 entered (90%)"),
    ("$100", "$29", "(29%)"),
    ("$100", "$57", "(57%): report progress"),
])
def test_budget_checkpoints_compare_exact_cents(tmp_path: Path, allocation: str, spent: str, expected: str) -> None:
    target = scaffold(tmp_path, "single-human")
    _set_budget(target, allocation, spent)
    assert expected in doctor(target)


def test_ledger_rejects_compact_dates_and_split_tables(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    _ledger_row(target, "| 20261210 | Customer A | Compared sites | Map | Keep | None |")
    ledger = target / "docs/operations/EVIDENCE_LEDGER.md"
    ledger.write_text(ledger.read_text(encoding="utf-8") + "\n| 2026-12-11 | Customer B | Shared | Map | Keep | None |\n", encoding="utf-8")
    out = doctor(target)
    assert "row 1: date must be a real YYYY-MM-DD date" in out
    assert "[review] evidence ledger: table rows after the ledger table are not checked" in out
    assert "ERROR: evidence ledger: table rows" not in out


def _with_modules(tmp_path: Path, **modules: bool) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    target = scaffold(tmp_path, "single-human")
    config_path = target / ".agentic-org.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["modules"].update(modules)
    config_path.write_text(json.dumps(config), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target), "--apply"],
                   check=True, capture_output=True, text=True)
    return target


def test_optional_modules_are_off_by_default_and_install_when_enabled(tmp_path: Path) -> None:
    (tmp_path / "default").mkdir()
    target = scaffold(tmp_path / "default", "single-human")
    for name in ("scripts/operating_records.py", "docs/operations/records.json", "scripts/conformance",
                 "examples", "templates/assessment", "scripts/eval_reminders.py",
                 "templates/github-workflows/customer-evals.yml"):
        assert not (target / name).exists(), name
    enabled = _with_modules(tmp_path / "enabled", operating_records=True, conformance=True)
    for name in ("scripts/operating_records.py", "docs/operations/records.json", "scripts/conformance/protocol.py",
                 "scripts/tests/test_conformance.py", "scripts/eval_reminders.py",
                 "templates/github-workflows/customer-evals.yml"):
        assert (enabled / name).exists(), name
    assert not (enabled / ".github/workflows/customer-evals.yml").exists()
    assert not (enabled / "docs/operations/eval-review-config.json").exists()
    result = subprocess.run(
        [sys.executable, "scripts/operating_review.py", "--eval-config",
         str(ROOT / "examples/operations/eval-review-config.json")],
        cwd=enabled, check=True, capture_output=True, text=True,
    )
    assert json.loads(result.stdout)["status"] == "disabled"
    assert not (enabled / "docs/operations/eval-review-state.json").exists()
    assert "PASS" in doctor(enabled)


def test_doctor_blocks_an_upgrade_that_would_break_ci(tmp_path: Path) -> None:
    target = scaffold(tmp_path, "single-human")
    workflow = target / ".github/workflows/operating.yml"
    workflow.write_text("jobs:\n  r:\n    steps:\n      - run: python scripts/operating_review.py\n", encoding="utf-8")
    # The module is off, so nothing installed it; once installed and then disabled, the doctor warns.
    assert "still in use" not in doctor(target)


def test_scaffold_refuses_to_remove_a_script_ci_still_runs(tmp_path: Path) -> None:
    target = _with_modules(tmp_path, operating_records=True)
    workflow = target / ".github/workflows/operating.yml"
    workflow.write_text("jobs:\n  r:\n    steps:\n      - run: python scripts/operating_review.py\n", encoding="utf-8")
    config_path = target / ".agentic-org.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["modules"]["operating_records"] = False
    config_path.write_text(json.dumps(config), encoding="utf-8")
    result = subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target), "--apply"],
                            capture_output=True, text=True)
    assert result.returncode == 1 and "refusing to remove file(s) still in use" in result.stderr
    assert "set modules.operating_records to true" in result.stderr
    assert "upgrade would remove scripts/operating_review.py" in doctor(target)
    dry = subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target)],
                         capture_output=True, text=True)
    assert "BLOCKED   scripts/operating_review.py" in dry.stdout
    assert (target / "scripts/operating_review.py").exists()


@pytest.mark.parametrize("use", [
    ("scripts/tests/test_mine.py", "from operating_records import load\n"),
    ("scripts/tests/test_mine.py", "import scripts.operating_records\n"),
    (".github/workflows/x.yml", "run: python -m scripts.operating_review\n"),
    (".github/workflows/x.yml", "run: cd scripts && python operating_review.py\n"),
    (".github/workflows/x.yml", "run: python3 -I trusted-policy/scripts/operating_review.py\n"),
    ("tools/run.sh", "python scripts/operating_review.py\n"),
])
def test_guard_sees_indirect_uses(tmp_path: Path, use: tuple[str, str]) -> None:
    import scaffold_framework

    target = _with_modules(tmp_path, operating_records=True)
    where, text = use
    (target / where).parent.mkdir(parents=True, exist_ok=True)
    (target / where).write_text(text, encoding="utf-8")
    changes = [scaffold_framework.PlannedChange("remove", path) for path in
               ("scripts/operating_records.py", "scripts/operating_review.py")]
    assert scaffold_framework.blocked_removals(target, changes), use


@pytest.mark.parametrize("text", ["# run: python scripts/operating_review.py\n", "cp scripts/operating_review.py.bak x\n"])
def test_guard_ignores_comments_and_lookalikes(tmp_path: Path, text: str) -> None:
    import scaffold_framework

    target = _with_modules(tmp_path, operating_records=True)
    (target / ".github/workflows/x.yml").write_text(text, encoding="utf-8")
    changes = [scaffold_framework.PlannedChange("remove", path) for path in scaffold_framework.OPERATING_RECORDS]
    assert scaffold_framework.blocked_removals(target, changes) == []


@pytest.mark.parametrize("use", [
    ("backend/tests/test_x.py", "from fixtures.synthetic_personas import P\n"),
    (".github/workflows/x.yml", "paths-ignore: [README.md]\n"),
    (".github/workflows/x.yml", "run: echo hi  # was python scripts/operating_review.py\n"),
    (".venv/lib/site-packages/x/fixtures.py", "import fixtures\n"),
])
def test_guard_ignores_unrelated_names_and_virtualenvs(tmp_path: Path, use: tuple[str, str]) -> None:
    import scaffold_framework

    target = _with_modules(tmp_path, operating_records=True, conformance=True)
    where, text = use
    (target / where).parent.mkdir(parents=True, exist_ok=True)
    (target / where).write_text(text, encoding="utf-8")
    removing = [*scaffold_framework.CONFORMANCE, *scaffold_framework.OPERATING_RECORDS,
                "scripts/tests/test_conformance.py"]
    changes = [scaffold_framework.PlannedChange("remove", path) for path in removing]
    assert scaffold_framework.blocked_removals(target, changes) == [], use


def test_guard_sees_qualified_package_imports(tmp_path: Path) -> None:
    import scaffold_framework

    target = _with_modules(tmp_path, conformance=True)
    (target / "tests").mkdir()
    changes = [scaffold_framework.PlannedChange("remove", "scripts/conformance/fixtures.py")]
    for text in ("from conformance.fixtures import X\n", "from conformance import protocol, fixtures\n"):
        (target / "tests/test_x.py").write_text(text, encoding="utf-8")
        assert scaffold_framework.blocked_removals(target, changes), text


def test_guard_blocks_removing_an_active_workflow_and_its_scripts(tmp_path: Path) -> None:
    import scaffold_framework

    target = _with_modules(tmp_path, operating_records=True)
    (target / ".github/workflows/guard.yml").write_text("run: python scripts/verify_x.py\n", encoding="utf-8")
    (target / "scripts/verify_x.py").write_text("print(1)\n", encoding="utf-8")
    changes = [scaffold_framework.PlannedChange("remove", path)
               for path in (".github/workflows/guard.yml", "scripts/verify_x.py")]
    blocked = dict(scaffold_framework.blocked_removals(target, changes))
    assert set(blocked) == {".github/workflows/guard.yml", "scripts/verify_x.py"}
    assert "--allow-remove" in blocked[".github/workflows/guard.yml"]
    framework_owned = [scaffold_framework.PlannedChange("remove", ".github/workflows/template-quality.yml")]
    assert scaffold_framework.blocked_removals(target, framework_owned) == []
    # Allowing the workflow's removal also frees the script only it ran.
    assert scaffold_framework.blocked_removals(target, changes, {".github/workflows/guard.yml"}) == []


def test_single_human_covenant_opt_in_installs_the_covenant(tmp_path: Path) -> None:
    from framework_config import FrameworkConfigError, load_framework_config

    target = scaffold(tmp_path, "single-human")
    assert not (target / ".github/workflows/git-governance.yml").exists()
    config_path = target / ".agentic-org.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["git_governance"]["covenant_workflow"] = True
    config_path.write_text(json.dumps(config), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_framework.py"), "--target", str(target), "--apply"],
                   check=True, capture_output=True, text=True)
    for name in (".github/workflows/git-governance.yml", "scripts/check_git_governance.py",
                 "docs/coordination/GIT_OPERATIONS_COVENANT.md"):
        assert (target / name).exists(), name
    template = (target / ".github/pull_request_template.md").read_text(encoding="utf-8")
    assert "## Risk and review evidence" in template and "single-human mode" in template
    report = doctor(target)
    assert "PASS" in report and "must not install coordination workflow" not in report
    assert "| git-governance |" in (target / "docs/CONTROL_MATRIX.md").read_text(encoding="utf-8")

    config["git_governance"]["operator_mode"] = "small-team"
    config["git_governance"]["operators"] = ["A", "B"]
    config["git_governance"]["operators_approver"] = "A"
    config["git_governance"]["covenant_workflow"] = False
    config_path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(FrameworkConfigError, match="cannot be false"):
        load_framework_config(repo=target, required=True)


def test_github_check_keeps_product_checks_for_single_human_covenant(tmp_path: Path, monkeypatch) -> None:
    import framework_doctor
    from framework_config import load_framework_config

    target = scaffold(tmp_path, "single-human")
    config_path = target / ".agentic-org.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["git_governance"]["covenant_workflow"] = True
    config_path.write_text(json.dumps(config), encoding="utf-8")
    calls = []
    monkeypatch.setattr(framework_doctor, "_require_checks",
                        lambda cfg, branch, required, errors, notes: calls.append((branch, tuple(required))))
    monkeypatch.setattr(framework_doctor.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "stubbed"))
    framework_doctor.diagnose_github(load_framework_config(repo=target, required=True))
    assert any("Product checks" in required for _, required in calls)
