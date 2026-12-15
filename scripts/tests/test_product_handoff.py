"""Exercise the optional handoff using only local fixtures."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_product_handoff.py"
SAMPLE = ROOT / "templates" / "product-handoff.example.json"
sys.path.insert(0, str(SCRIPT.parent))
from validate_product_handoff import validate


@pytest.fixture
def snapshot():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def run_cli(path):
    return subprocess.run([sys.executable, "-ISB", str(SCRIPT), str(path)],
                          capture_output=True, text=True, timeout=10)


def test_sample_includes_failure_and_has_no_authority():
    result = run_cli(SAMPLE)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {
        "observations": {"pass": 1, "fail": 1, "unknown": 0}, "authorization": False}


def test_local_mission_works_without_product_tools(snapshot):
    snapshot["source"] = "mission:demo-1"
    del snapshot["brief"], snapshot["prototype"]
    snapshot["criteria"][0]["result"] = "unknown"
    assert validate(snapshot)["unknown"] == 1


@pytest.mark.parametrize("key,value", [
    ("owner", " "), ("outcome", None), ("criteria", []), ("criteria", [None]),
    ("source", "linear:DEMO-42,DEMO-43"), ("source", "linear:DEMO-42\n"),
    ("pull_request", "#14"), ("pull_request", "example/demo#14#15"),
    ("head", "abc123"), ("prototype", False), ("brief", []), ("second_source", "mission:other"),
])
def test_ambiguous_or_invalid_snapshot(snapshot, key, value):
    snapshot[key] = value
    with pytest.raises(ValueError):
        validate(snapshot)


@pytest.mark.parametrize("key,value", [
    ("evidence", ""), ("evidence", ["first", "second"]), ("id", "AC-2"),
    ("revision", "b"*40), ("expected", None), ("result", True), ("result", "approved"),
])
def test_invalid_observation(snapshot, key, value):
    snapshot["criteria"][0][key] = value
    with pytest.raises(ValueError):
        validate(snapshot)


def test_duplicate_fields_are_not_overwritten(tmp_path):
    path = tmp_path / "double.json"
    path.write_text('{"criteria":[{"id":"AC-1","id":"AC-2"}]}', encoding="utf-8")
    result = run_cli(path)
    assert result.returncode == 2 and "duplicate JSON field" in result.stderr
    assert not result.stdout
