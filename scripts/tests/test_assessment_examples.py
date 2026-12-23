"""Keep the fictional reading packets and their citations usable offline."""

from pathlib import Path
import re

import pytest

CASES = Path(__file__).resolve().parents[2] / "examples" / "assessments"


@pytest.mark.parametrize(
    ("packet", "brief", "evidence"),
    [
        ("S1", "gap", {"Store.txt": 3, "Save.txt": 4}),
        ("U1", "incomplete", {"Save.txt": 3}),
        ("C1", "clean", {"Store.txt": 3, "Save.txt": 5}),
        ("S2", "reassessment", {"Store.txt": 3, "Save.txt": 5}),
    ],
)
def test_offline_references(packet, brief, evidence):
    root = CASES / packet
    report = (CASES / "expected" / f"{brief}.md").read_text(encoding="utf-8")
    # Each packet stands alone, including U1 where the contract is missing.
    assert {path.name for path in root.iterdir()} == set(evidence)
    for filename, length in evidence.items():
        assert len((root / filename).read_text(encoding="utf-8").splitlines()) == length
        reference = f"[{filename}](../{packet}/{filename})"
        # The public sample uses portable plain-text references.
        if brief == "gap":
            reference = f"{filename},"
        assert f"{reference} lines 1 to {length}" in report
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", report):
        assert (CASES / "expected" / target).is_file()


def test_same_contract_for_the_recheck():
    before = CASES / "S1"
    after = CASES / "S2"
    assert (before / "Store.txt").read_bytes() == (after / "Store.txt").read_bytes()
    assert (before / "Save.txt").read_bytes() != (after / "Save.txt").read_bytes()
    assert (CASES / "expected" / "gap.md").read_text(encoding="utf-8").count("\n> ") == 1
    assert "\n> " not in (CASES / "expected" / "clean.md").read_text(encoding="utf-8")
