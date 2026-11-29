import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_git_governance import GovernanceError, declared_authorized_scope


def test_scope_paragraph_cannot_grant_paths():
    body = ("## Authorized scope\n- Scope reference: Owner request\n"
            "Angela requested private worksheet saves. This includes `server/**`.\n")
    with pytest.raises(GovernanceError, match="Approved path"):
        declared_authorized_scope(body)
    assert declared_authorized_scope(body + "- Approved path: `ui.js`\n") == ("ui.js",)
    with pytest.raises(GovernanceError, match="malformed"):
        declared_authorized_scope(body + "- Approved path `server/**`\n")
