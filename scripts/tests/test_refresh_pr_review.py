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
