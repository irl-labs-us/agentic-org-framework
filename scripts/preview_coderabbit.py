"""Render optional review controls in memory. Print digests only, never install."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

SOURCE = Path(__file__).resolve().parents[1] / "templates/coderabbit"
TOKEN = "'__TRUSTED_BASE_BRANCHES_JSON__'"


def preview(config):
    """Read repository bindings and resolve the operator mode from its profile default."""
    repo = config["repository"]
    slug = repo["slug"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", slug):
        raise ValueError("Expected a configured GitHub owner/repository")
    branches = [repo["integration_branch"], repo["release_branch"]]
    if branches[0] == branches[1]:
        raise ValueError("Integration and release branches must differ")
    for branch in branches:
        if not isinstance(branch, str) or not branch or branch.startswith("-"):
            raise ValueError("Missing or invalid branch")
        subprocess.run(["git", "check-ref-format", "refs/heads/" + branch], check=True)
    mode = config["git_governance"].get("operator_mode")
    if mode is None:
        profile = config.get("profile")
        if profile not in {"lightweight", "solo", "multi"}:
            raise ValueError("Expected a configured framework profile")
        mode = "multi-human" if profile == "multi" else "single-human"
    if mode not in {"single-human", "small-team", "multi-human"}:
        raise ValueError("Unknown operator mode")
    policy = json.loads((SOURCE / "review-attestation-trust.json").read_text())
    policy.update(repository=slug, base_branches=branches)
    files = {".github/review-attestation-trust.json": (json.dumps(policy, indent=2) + "\n").encode()}
    scripts = ["verify_review_attestation.py"]
    guards = ["ai-review-guard.yml"]
    if mode != "single-human":
        scripts.append("revalidate_covenant.py")
        guards.append("git-governance.yml")
    for name in scripts:
        files["scripts/" + name] = (SOURCE / name).read_bytes()
    files[".github/workflows/ai-review-events.yml"] = (SOURCE / "ai-review-events.yml").read_bytes()
    # Serialize once. Never interpolate a branch as a shell or Actions expression.
    payload = json.dumps(branches).replace("$", r"\u0024").replace("'", "''")
    for name in guards:
        workflow = (SOURCE / name).read_text()
        if workflow.count(TOKEN) != 1:
            raise ValueError(f"Expected one trusted branch binding in {name}")
        files[".github/workflows/" + name] = workflow.replace(TOKEN, "'" + payload + "'").encode()
    return files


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
