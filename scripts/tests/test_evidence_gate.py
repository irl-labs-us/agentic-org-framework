from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_evidence_gate as gate  # noqa: E402

NOW = "# Now\n\nCurrent gate: G1\n\n- Gate evidence: one recorded customer session\n"


def body(serves: str = "", reason: str = "", approver: str = "", date: str = "", tail: str = "") -> str:
    return (
        "## Outcome\n\nDid a thing.\n\n"
        "## Evidence gate\n\n"
        "<!-- Name the gate this work serves. -->\n"
        f"- Serves gate: {serves}\n"
        f"- Override reason: {reason}\n"
        f"- Override approved by: {approver}\n"
        f"- Override date: {date}\n"
        f"{tail}"
    )


def test_matching_gate_passes() -> None:
    result = gate.check(NOW, body(serves="G1"))
    assert not result.override
    assert "G1" in result.message


def test_gate_match_ignores_case() -> None:
    assert gate.check(NOW, body(serves="g1")).gate == "G1"


def test_wrong_gate_fails_with_guidance() -> None:
    with pytest.raises(gate.GateError, match="current gate is 'G1'"):
        gate.check(NOW, body(serves="G2"))


def test_empty_section_fails() -> None:
    with pytest.raises(gate.GateError, match="names no gate"):
        gate.check(NOW, body())


def test_placeholder_counts_as_empty() -> None:
    with pytest.raises(gate.GateError, match="names no gate"):
        gate.check(NOW, body(serves="<gate id>"))


def test_missing_section_fails() -> None:
    with pytest.raises(gate.GateError, match="missing '## Evidence gate'"):
        gate.check(NOW, "## Outcome\n\nNothing else.\n")


def test_complete_override_passes_and_is_labelled() -> None:
    result = gate.check(
        NOW,
        body(serves="G2", reason="Security fix", approver="Pat Owner", date="2026-12-11"),
        principal="Pat Owner",
    )
    assert result.override
    assert "Security fix" in result.message


def test_partial_override_fails() -> None:
    with pytest.raises(gate.GateError, match="Override date"):
        gate.check(NOW, body(reason="Urgent", approver="Pat Owner"), principal="Pat Owner")


def test_override_by_someone_else_fails() -> None:
    with pytest.raises(gate.GateError, match="does not match the principal"):
        gate.check(
            NOW,
            body(reason="Urgent", approver="An Agent", date="2026-12-11"),
            principal="Pat Owner",
        )


def test_override_date_must_be_iso() -> None:
    with pytest.raises(gate.GateError, match="YYYY-MM-DD"):
        gate.check(NOW, body(reason="Urgent", approver="Pat Owner", date="Dec 11"))


def test_unset_gate_fails_without_override() -> None:
    with pytest.raises(gate.GateError, match="names no current gate"):
        gate.check("Current gate: unset\n", body(serves="G1"))


def test_unset_gate_passes_with_override() -> None:
    result = gate.check(
        "Current gate: unset\n",
        body(reason="Adopting the framework", approver="Pat Owner", date="2026-12-11"),
        principal="Pat Owner",
    )
    assert result.override


def test_now_must_have_exactly_one_gate_line() -> None:
    with pytest.raises(gate.GateError, match="exactly one"):
        gate.current_gate("Current gate: G1\nCurrent gate: G2\n")


def test_gate_id_must_be_short() -> None:
    with pytest.raises(gate.GateError, match="short id"):
        gate.current_gate("Current gate: one recorded owner session please\n")


def test_repeated_field_fails() -> None:
    with pytest.raises(gate.GateError, match="repeats"):
        gate.check(NOW, body(serves="G1", tail="- Serves gate: G1\n"))


def test_later_sections_and_footer_are_ignored() -> None:
    text = body(serves="G1", tail="\n## Evidence\n\n- Serves gate: G9\n\nGenerated with a tool\n")
    assert gate.check(NOW, text).gate == "G1"


def test_cli_reads_principal_from_config(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "NOW.md").write_text(NOW, encoding="utf-8")
    (tmp_path / "body.md").write_text(
        body(reason="Hotfix", approver="Pat Owner", date="2026-12-11"), encoding="utf-8"
    )
    (tmp_path / "config.json").write_text(
        json.dumps({"leadership": {"principal": "Pat Owner"}}), encoding="utf-8"
    )
    code = gate.main(
        [
            "--now", str(tmp_path / "NOW.md"),
            "--body-file", str(tmp_path / "body.md"),
            "--config", str(tmp_path / "config.json"),
        ]
    )
    assert code == 0
    assert "PASS (override)" in capsys.readouterr().out


def test_cli_fails_when_now_is_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "body.md").write_text(body(serves="G1"), encoding="utf-8")
    code = gate.main(
        ["--now", str(tmp_path / "missing.md"), "--body-file", str(tmp_path / "body.md"),
         "--config", str(tmp_path / "none.json")]
    )
    assert code == 1
    assert "missing" in capsys.readouterr().out


def test_scaffold_keeps_or_drops_the_template_block() -> None:
    import scaffold_framework

    text = "## Outcome\n\n<!-- evidence-gate:start -->\n## Evidence gate\n\n- Serves gate:\n\n<!-- evidence-gate:end -->\n\n## Scope\n"
    kept = scaffold_framework._module_blocks(text, "evidence-gate", True)
    dropped = scaffold_framework._module_blocks(text, "evidence-gate", False)
    assert "## Evidence gate" in kept and "evidence-gate:" not in kept
    assert "Evidence gate" not in dropped and "## Scope" in dropped


def test_unclosed_comment_fails() -> None:
    with pytest.raises(gate.GateError, match="unclosed"):
        gate.check(NOW, "## Evidence gate\n<!--\n- Serves gate: G1\n")


def test_markdown_decoration_and_bare_cr_are_accepted() -> None:
    assert gate.check(NOW, "## Evidence gate\r- **Serves gate:** `G1`\r").gate == "G1"


def test_checker_script_is_high_risk() -> None:
    import framework_config

    assert "scripts/check_evidence_gate.py" in framework_config.MANDATORY_HIGH_RISK_PATHS
