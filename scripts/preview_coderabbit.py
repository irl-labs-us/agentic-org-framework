"""Render optional review controls in memory. Print digests only, never install."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

# Also support isolated execution with python -I.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from framework_config import _branch, _string, resolve_operator_mode

SOURCE = Path(__file__).resolve().parents[1] / "templates/coderabbit"


def preview(config):
    """Read repository bindings and resolve the operator mode from its profile default."""
    repo = config["repository"]
    slug = _string(repo["slug"], "repository.slug")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", slug):
        raise ValueError("Expected a configured GitHub owner/repository")
    branches = [_branch(repo[key], f"repository.{key}")
                for key in ("integration_branch", "release_branch")]
    if branches[0] == branches[1]:
        raise ValueError("Integration and release branches must differ")
    for branch in branches:
        subprocess.run(["git", "check-ref-format", "refs/heads/" + branch], check=True)
    resolve_operator_mode(config["git_governance"].get("operator_mode"), config.get("profile"))
    policy = json.loads((SOURCE / "review-attestation-trust.json").read_text())
    policy.update(repository=slug, base_branches=branches)
    # Both operator modes use the same read-only evidence collector.
    return {
        ".github/review-attestation-trust.json": (json.dumps(policy, indent=2) + "\n").encode(),
        "scripts/verify_review_attestation.py": (SOURCE / "verify_review_attestation.py").read_bytes(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    try:
        rendered = preview(json.loads(args.config.read_text(encoding="utf-8")))
    except (KeyError, ValueError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(f"cannot preview review controls: {exc}")
    for path, data in sorted(rendered.items()):
        print(hashlib.sha256(data).hexdigest(), path)
