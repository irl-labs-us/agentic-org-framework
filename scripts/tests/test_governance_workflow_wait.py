"""Exercise the hosted metadata step with an event head and changing GitHub snapshots."""
import json
import os
from pathlib import Path
import subprocess
from textwrap import dedent

import pytest


WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/git-governance.yml"
HEAD = "a" * 40
PREVIOUS = "b" * 40


def snapshot(head, reviewed, decision):
    body = (f"## Risk and review evidence\r\n- Decision: {decision}\r\n"
            f"- Reviewed head SHA: {reviewed}\r\n\r\n## Other notes\r\n"
            f"- Reviewed head SHA: {HEAD}\r\n")
    return {"headRefOid": head, "body": body}


@pytest.mark.parametrize("reviewed,decision,next_head,waits", [
    (PREVIOUS, "approve", HEAD, 1),
    (PREVIOUS, "approve", PREVIOUS, 1),
    (PREVIOUS, "approve", None, 30),  # expiry passes stale evidence to the checker
    (HEAD, "needs-work", None, 0),
    ("missing", "approve", None, 0),
])
def test_review_publication_window(tmp_path, reviewed, decision, next_head, waits):
    step = WORKFLOW.read_text().split("      - name: Collect live pull-request metadata", 1)[1]
    shell = dedent(step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0])
    original = snapshot(HEAD, reviewed, decision)
    later = snapshot(next_head, HEAD, "approve") if next_head else original
    for filename, data in (("current", original), ("later", later)):
        (tmp_path / filename).write_text(json.dumps(data))
    mocks = """
        gh() {
          if [[ $2 == view ]]; then cat current; else echo 0; fi
        }
        sleep() {
          echo wait >> sleeps
          cp later current
          SECONDS=$((SECONDS + $1))
        }
    """
    env = dict(os.environ, EVENT_HEAD_SHA=HEAD, PR_NUMBER="3", HEAD_REF="feature",
               GITHUB_REPOSITORY="test/example", GITHUB_OUTPUT=str(tmp_path / "outputs"),
               RUNNER_TEMP=str(tmp_path))
    subprocess.run(["bash", "-euo", "pipefail", "-c", dedent(mocks) + shell],
                   cwd=tmp_path, env=env, check=True, timeout=15)
    sleeps = tmp_path / "sleeps"
    assert (len(sleeps.read_text().splitlines()) if sleeps.exists() else 0) == waits
    body = tmp_path / "git-governance-pr-body.md"
    if next_head == PREVIOUS:
        assert "superseded=true" in (tmp_path / "outputs").read_text()
        assert not body.exists()
    else:
        assert "superseded=false" in (tmp_path / "outputs").read_text()
        assert body.read_bytes().decode() == later["body"] + "\n"
