"""Check the report kit as a reader and as an installed skill."""

import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path("agentic-org-evaluation")
KIT = ROOT / "skills" / SKILL / "report"
render = runpy.run_path(str(KIT / "render.py"))["render"]


@pytest.fixture
def sample():
    return json.loads((KIT / "shortlist.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("markdown", [False, True])
def test_reading_order_and_prompt(sample, markdown):
    result = render(sample, markdown)
    headings = [sample["question"], sample["verdict"], sample["journey"],
                sample["comparison"], "Your call", "Fix this first", "How to check",
                "What I checked", sample["priorities"][0]["prompt"], sample["followup"]]
    for heading in headings:
        if not markdown:
            heading = heading.replace("Not yet.", "Not yet<i>.</i>")
        assert heading in result
        result = result.split(heading, 1)[1]


def test_offline_print_and_untrusted_text(sample):
    sample["question"] = '<img src="https://example.org/tracker">'
    sample["limits"] = "</p><script>alert(1)</script>"
    sample["priorities"][0]["prompt"] = "![remote](https://example.org/pixel)"
    html = render(sample)
    assert "<script" not in html and "<img" not in html
    assert "&lt;script&gt;" in html and "@media print" in html
    assert html.count("url(data:font/woff2;base64,") == 2
    assert "url(http" not in html and "SIL OPEN FONT LICENSE" in html
    md = render(sample, True)
    assert "<script>" not in md and "![remote]" not in md


def test_clean_review_without_a_task(sample):
    sample.update(state="supported", verdict="Yes.", priorities=[],
                  steps=[dict(title="Save", detail="The message matches the result.")])
    html = render(sample)
    assert "What to keep" in html and "Fix this first" not in html
    assert "<blockquote>" not in html


def test_reassessment_preserves_prior_id(sample):
    sample.update(state="supported", verdict="Improved.", comparison="Before and after")
    item = sample["priorities"][0]
    item.update(kind="preserve", title="F1 now checks the response")
    del item["prompt"]
    html = render(sample)
    assert "Before and after" in html and "F1 now checks" in html
    assert "repair F1" not in html


def test_missing_evidence_gets_investigation(sample):
    sample.update(state="undetermined", verdict="I can’t tell yet.")
    item = sample["priorities"][0]
    item.update(kind="investigate", prompt="Request the response contract. Stop without edits.")
    html = render(sample)
    assert "Investigate F1" in html and "What to find out" in html
    assert "Fix this first" not in html


def test_multiple_priorities_and_human_decision(sample):
    sample["decisions"].append(dict(title="Who may accept an exception?", detail="Ask the owner."))
    sample["priorities"].append(dict(sample["priorities"][0], id="F2", kind="investigate"))
    del sample["priorities"][1]["prompt"]
    md = render(sample, True)
    assert "Ask the owner." in md and "F2" in md
    assert md.count("\n> ") == 1


@pytest.mark.parametrize("bad", ["ref", "duplicate", "unknown", "missing", "repair", "sides",
                                  "unexpected", "empty", "status"])
def test_reject_incomplete_or_inconsistent_report(sample, bad):
    if bad == "ref":
        sample["steps"][0]["ref"] = "F99"
    elif bad == "duplicate":
        sample["sources"][1]["id"] = "E1"
    elif bad == "unknown":
        sample["priorities"][0]["evidence"] = ["E99"]
    elif bad == "missing":
        sample["priorities"][0]["evidence"] = []
    elif bad == "repair":
        sample["state"] = "undetermined"
    elif bad == "sides":
        sample["sides"].pop()
    elif bad == "unexpected":
        sample["privateNotes"] = "exclude"
    elif bad == "empty":
        sample["checks"] = []
    else:
        sample["state"] = "scored"
    with pytest.raises(ValueError):
        render(sample)


def test_installed_renderer_is_portable_and_preserves_baseline(tmp_path):
    dest = tmp_path / "skills"
    subprocess.run([sys.executable, str(ROOT / "scripts/install_skills.py"), "--dest", str(dest)],
                   cwd=tmp_path, check=True)
    bundle = dest / SKILL / "report"
    assert "report/GUIDE.md" in (bundle.parent / "SKILL.md").read_text(encoding="utf-8")
    assert (bundle / "GUIDE.md").is_file()
    for extension in ("html", "md"):
        output = tmp_path / f"review.{extension}"
        cmd = [sys.executable, str(bundle / "render.py"), str(bundle / "shortlist.json"), str(output)]
        subprocess.run(cmd, cwd=tmp_path, check=True)
        assert "Fictional sample" in output.read_text(encoding="utf-8")
        output.write_text("prior report", encoding="utf-8")
        assert subprocess.run(cmd, cwd=tmp_path, capture_output=True).returncode != 0
        assert output.read_text(encoding="utf-8") == "prior report"


def test_organization_review_has_no_software_assumptions():
    data = json.loads((ROOT / "examples/assessments/handoff.json").read_text(encoding="utf-8"))
    for markdown in (True, False):
        result = render(data, markdown)
        assert "What to find out" in result
        assert "Trace one late return" in result and "Q1" in result
        assert "with your agent" not in result
        assert "Shortlist" not in result and "Fix this first" not in result


@pytest.mark.parametrize("stdin", [True, False])
def test_pair_from_restricted_session_or_file(sample, tmp_path, stdin):
    source = tmp_path / "approved input.json"
    source.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
    folder = tmp_path / "private delivery"
    cmd = [sys.executable, str(KIT / "render.py"), "--both", "-" if stdin else str(source), str(folder)]
    result = subprocess.run(cmd, cwd=tmp_path, input=source.read_bytes(), capture_output=True, check=True)
    assert set(folder.iterdir()) == {folder / "report.html", folder / "report.md"}
    for path in folder.iterdir():
        assert str(path) in result.stdout.decode()
        assert path.read_bytes() == render(sample, path.suffix == ".md").encode()
        if sys.platform != "win32":
            assert (path.stat().st_mode | folder.stat().st_mode) & 0o077 == 0
    baseline = folder / "report.md"
    baseline.write_text("keep this", encoding="utf-8")
    retry = subprocess.run(cmd, input=source.read_bytes(), capture_output=True)
    assert retry.returncode and baseline.read_text(encoding="utf-8") == "keep this"


@pytest.mark.parametrize("payload", [b"", b"draft: {}", b"{}", b"{} {}", b"[]"])
def test_invalid_handoff_creates_no_delivery(tmp_path, payload):
    folder = tmp_path / "delivery"
    result = subprocess.run([sys.executable, str(KIT / "render.py"), "--both", "-", str(folder)],
                            input=payload, capture_output=True)
    assert result.returncode and not result.stdout and not folder.exists()


def test_failed_second_file_removes_incomplete_pair(tmp_path, sample, monkeypatch):
    pair = runpy.run_path(str(KIT / "render.py"))["render_pair"]
    original = pair.__globals__["write_private"]

    def fail_markdown(path, content):
        if path.suffix == ".md":
            raise PermissionError("denied")
        original(path, content)

    monkeypatch.setitem(pair.__globals__, "write_private", fail_markdown)
    folder = tmp_path / "delivery"
    with pytest.raises(PermissionError):
        pair(sample, folder)
    assert not folder.exists()


def test_print_flow_keeps_content_and_avoids_forced_priority_pages(sample):
    # A short owner decision used to occupy a page by itself.
    sample["decisions"] = [{"title": "Send it?", "detail": "Wait until the save works."}]
    sample["priorities"][0]["prompt"] = "Check each saved item. " * 120 + "Stop on disagreement."
    html = render(sample)
    css = html.split("<style>", 1)[1].split("</style>", 1)[0]
    print_css = css.split("@media print", 1)[1]
    assert "break-before:page" not in print_css
    assert "counter(page)" in css and "counter(pages)" in css
    assert "break-after:avoid" in print_css and "break-before:avoid" in print_css
    assert ".evidence" in print_css and '<section class="evidence">' in html
    for result in (html, render(sample, True)):
        assert result.count("Check each saved item.") == 120
        assert "Stop on disagreement." in result and sample["followup"] in result


def test_installed_writing_and_print_guidance(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "scripts/install_skills.py"), "--dest", str(tmp_path)],
                   check=True)
    skill = tmp_path / SKILL
    instructions = (skill / "SKILL.md").read_text(encoding="utf-8")
    guide = (skill / "report/GUIDE.md").read_text(encoding="utf-8")
    assert "whole report" in instructions and "print preview" in instructions
    assert "US Letter" in guide and "A4" in guide
    assert "Yes, for this introduction." not in guide
    assert "concrete answer" in guide and "stop conditions" in guide


def test_print_spacing_uses_content_without_changing_report_text(sample):
    assert '<body class="open brief">' in render(sample)
    sample["sources"][0]["detail"] = "We checked the retry. " * 65
    assert '<body class="open regular">' in render(sample)
    sample["sides"][0]["detail"] = "The message stayed visible. " * 70
    assert '<body class="compact regular">' in render(sample)
    sample["limits"] = "Only the fictional test was in scope. " * 80
    html = render(sample)
    assert '<body class="compact dense">' in html
    for output in (html, render(sample, True)):
        assert sample["limits"].strip() in output
        assert sample["sides"][0]["detail"].strip() in output
        assert sample["sources"][0]["detail"].strip() in output
