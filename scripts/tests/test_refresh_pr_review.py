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
