#!/usr/bin/env python3
"""Run the hosted Git operations covenant locally, before GitHub does.

Every covenant failure in the framework's pilots was knowable before the push
or PR edit that caused it: merge commits in a feature branch, a PR body that
lacked a required section or field, a manifest or scope that did not match the
diff, or an undeclared high-risk change. This preflight runs the *trusted
base's* checker (the same file the hosted workflow runs) against the exact
commit and PR body that are about to be published, and stops the publication
when the checker would fail.

Subcommands:

  pre-push      Git pre-push hook. Reads Git's ref lines from stdin. For each
                pushed feature branch, checks the new head with the PR's body
                (manifest refreshed, as the review publisher does after a push)
                or, before a PR exists, with a synthetic body so that branch
                shape problems (merge commits, stale base, forbidden files,
                reused branch) are caught.
  check-body    Check a PR body file against the current HEAD before running
                `gh pr create` or `gh pr edit`.
  claude-hook   Claude Code PreToolUse hook for Bash. Checks the body of
                `gh pr create` / `gh pr edit` commands and blocks them (exit 2)
                when the covenant would fail.
  install       Point this clone at the tracked hooks (core.hooksPath).

A pending review (checker exit 78) is not a failure. Infrastructure problems
(no network, no `gh`, no policy on the base yet) warn and allow, because the
hosted check remains the enforcement point; only a definite covenant failure
blocks.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXIT_REVIEW_PENDING = 78
POLICY_FILES = ("scripts/check_git_governance.py", "scripts/framework_config.py", ".agentic-org.json")
WORKFLOW = ".github/workflows/git-governance.yml"
HOOKS_DIR = ".githooks"
ZERO = "0" * 40


class Skip(Exception):
    """The preflight cannot run here; the hosted check stays authoritative."""


def run(*args: str, cwd: Path | None = None, check: bool = True, input: str | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, input=input)
    if check and result.returncode:
        raise subprocess.CalledProcessError(result.returncode, args, result.stdout, result.stderr)
    return result.stdout


def git(repo: Path, *args: str, check: bool = True) -> str:
    return run("git", "-C", str(repo), *args, check=check).strip()


def warn(message: str) -> None:
    print(f"governance preflight: {message}", file=sys.stderr)


def repo_root(start: Path | None = None) -> Path:
    try:
        return Path(git(start or Path.cwd(), "rev-parse", "--show-toplevel"))
    except subprocess.CalledProcessError as exc:
        raise Skip("not inside a Git repository") from exc


def load_config(repo: Path) -> dict:
    path = repo / ".agentic-org.json"
    if not path.exists() or not (repo / WORKFLOW).exists():
        raise Skip("this repository does not run the Git operations covenant")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Skip(f"cannot read .agentic-org.json: {exc}") from exc


def branches(config: dict) -> tuple[str, str, str]:
    repository = config.get("repository") or {}
    return (
        repository.get("remote") or "origin",
        repository.get("integration_branch") or "staging",
        repository.get("release_branch") or "main",
    )


def fetch_base(repo: Path, remote: str, base_ref: str) -> str:
    try:
        return git(repo, "rev-parse", "--verify", f"refs/remotes/{remote}/{base_ref}^{{commit}}")
    except subprocess.CalledProcessError as exc:
        raise Skip(f"cannot resolve {remote}/{base_ref}; fetch it and retry") from exc


def trusted_policy(repo: Path, base_sha: str, workdir: Path) -> Path:
    """Extract the base commit's checker and configuration, as the workflow does."""
    for relative in POLICY_FILES:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", f"{base_sha}:{relative}"],
            capture_output=True,
        )
        if result.returncode:
            raise Skip(
                f"the base commit {base_sha[:12]} has no {relative}. The hosted covenant will fail "
                "until the governance policy lands on the base branch (first adoption is a "
                "two-stage bootstrap; see GIT_OPERATIONS_COVENANT.md)."
            )
        target = workdir / Path(relative).name
        target.write_bytes(result.stdout)
    return workdir


def diff_files(repo: Path, base_sha: str, head_sha: str) -> list[str]:
    output = git(repo, "-c", "core.quotePath=true", "diff", "--name-only", f"{base_sha}..{head_sha}")
    return sorted(line for line in output.splitlines() if line)


def replace_section(body: str, title: str, content: str) -> str:
    """Same rewrite the review publisher applies after a push."""
    boundary = re.compile(r"^## " + re.escape(title) + r"[ \t]*\r?$", re.M | re.I)
    headings = list(boundary.finditer(body))
    if len(headings) != 1:
        return body
    after = headings[0].end()
    following = re.search(r"^## ", body[after:], re.M)
    end = after + following.start() if following else len(body)
    return body[:after] + "\n\n" + content + "\n\n" + body[end:]


def manifest(files: list[str]) -> str:
    return "\n".join(f"- `{name}`" for name in files)


def synthetic_body(files: list[str]) -> str:
    """A body that satisfies every body rule, so only branch-shape rules can fail."""
    listed = manifest(files) or "- `(no changes)`"
    approved = "\n".join(f"- Approved path: `{name}`" for name in files) or "- Approved path: `(none)`"
    return (
        "## Outcome\n\nLocal governance preflight.\n\n"
        "## Coordination and scope\n\nLocal governance preflight.\n\n"
        "## Evidence\n\nLocal governance preflight.\n\n"
        f"## Authorized scope\n\n- Scope reference: local preflight\n{approved}\n\n"
        f"## Changed-file manifest\n\n{listed}\n\n"
        "## Risk and review evidence\n\n- Risk class: high\n- Reviewed head SHA: pending\n"
    )


def gh_json(repo: Path, *args: str):
    if not shutil.which("gh"):
        return None
    result = subprocess.run(["gh", *args], cwd=repo, text=True, capture_output=True)
    if result.returncode:
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return None


def prior_pr_count(repo: Path, branch: str, exclude: int | None) -> int:
    prs = gh_json(repo, "pr", "list", "--state", "all", "--head", branch, "--limit", "100", "--json", "number")
    if prs is None:
        return 0
    return sum(1 for pr in prs if pr.get("number") != exclude)


def run_checker(
    repo: Path,
    *,
    base_ref: str,
    head_ref: str,
    base_sha: str,
    head_sha: str,
    body: str,
    prior_prs: int = 0,
    solo_mode: bool | None = None,
) -> tuple[int, str]:
    with tempfile.TemporaryDirectory(prefix="governance-preflight-") as tmp:
        policy = trusted_policy(repo, base_sha, Path(tmp))
        body_file = Path(tmp) / "body.md"
        body_file.write_text(body, encoding="utf-8")
        command = [
            sys.executable, "-s", "-E", str(policy / "check_git_governance.py"),
            "--repo", str(repo), "--config", str(policy / ".agentic-org.json"),
            "--base-ref", base_ref, "--head-ref", head_ref,
            "--base-sha", base_sha, "--head-sha", head_sha,
            "--body-file", str(body_file), "--prior-pr-count", str(prior_prs),
        ]
        if solo_mode is not None:
            command.append("--solo-mode" if solo_mode else "--no-solo-mode")
        # The script's own directory (the trusted extraction) supplies framework_config.
        result = subprocess.run(command, cwd=tmp, text=True, capture_output=True)
        return result.returncode, (result.stderr + result.stdout).strip()


def failure_lines(output: str) -> str:
    lines = [line for line in output.splitlines() if line.startswith("FAIL:")]
    return "\n".join(lines) or output


# --------------------------------------------------------------------------- pre-push

def check_push(repo: Path, config: dict, branch: str, head_sha: str) -> str | None:
    """Return a failure message, or None when the push is acceptable."""
    remote, integration, release = branches(config)
    if branch in {integration, release}:
        return None
    pr = gh_json(repo, "pr", "view", branch, "--json", "number,state,body,baseRefName")
    if pr and pr.get("state") == "OPEN":
        base_ref = pr["baseRefName"]
        git(repo, "fetch", "--quiet", "--no-tags", remote, base_ref, check=False)
        base_sha = fetch_base(repo, remote, base_ref)
        files = diff_files(repo, base_sha, head_sha)
        body = replace_section(pr.get("body") or "", "Changed-file manifest", manifest(files))
        code, output = run_checker(
            repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
            body=body, prior_prs=prior_pr_count(repo, branch, pr["number"]),
        )
        where = f"PR #{pr['number']}"
    else:
        base_ref = integration
        git(repo, "fetch", "--quiet", "--no-tags", remote, base_ref, check=False)
        base_sha = fetch_base(repo, remote, base_ref)
        files = diff_files(repo, base_sha, head_sha)
        if not files:
            return None
        code, output = run_checker(
            repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
            body=synthetic_body(files), prior_prs=prior_pr_count(repo, branch, None), solo_mode=True,
        )
        where = "the branch (no open PR yet)"
    if code in (0, EXIT_REVIEW_PENDING):
        return None
    return (
        f"The Git operations covenant would fail for {where} at {head_sha[:12]}:\n"
        f"{failure_lines(output)}\n"
        "Fix this before pushing. If the PR body is wrong (scope, risk class, a missing "
        "section), update it with `gh pr edit <N> --body-file <file>` first, then push."
    )


def cmd_pre_push(_args: argparse.Namespace) -> int:
    repo = repo_root()
    config = load_config(repo)
    failures = []
    pushed = []
    for line in sys.stdin:
        parts = line.split()
        if len(parts) != 4:
            continue
        _local_ref, local_sha, remote_ref, _remote_sha = parts
        if local_sha == ZERO or not remote_ref.startswith("refs/heads/"):
            continue
        branch = remote_ref[len("refs/heads/"):]
        try:
            failure = check_push(repo, config, branch, local_sha)
        except Skip as exc:
            warn(f"{branch}: {exc}")
            continue
        if failure:
            failures.append(failure)
        else:
            pushed.append((branch, local_sha))
    if failures:
        for failure in failures:
            print(f"\nBLOCKED by governance preflight. {failure}", file=sys.stderr)
        print("\n(The hosted check runs the same rules; pushing now would only produce a red check.)",
              file=sys.stderr)
        return 1
    _remote, integration, release = branches(config)
    for branch, sha in pushed:
        if branch not in {integration, release}:
            warn(
                f"{branch} @ {sha[:12]} passes the covenant's structure and scope checks. Agent handoff: "
                "refresh the PR, obtain an independent review of this exact SHA and publish it "
                "(AGENTS.md, 'After every agent push to a feature PR')."
            )
    return 0


# --------------------------------------------------------------------------- PR body checks

def check_body_text(repo: Path, config: dict, body: str, base_ref: str | None) -> str | None:
    remote, integration, release = branches(config)
    branch = git(repo, "branch", "--show-current")
    if not branch or branch in {integration, release}:
        return None
    base_ref = base_ref or integration
    git(repo, "fetch", "--quiet", "--no-tags", remote, base_ref, check=False)
    base_sha = fetch_base(repo, remote, base_ref)
    head_sha = git(repo, "rev-parse", "HEAD")
    pr = gh_json(repo, "pr", "view", branch, "--json", "number,state")
    exclude = pr["number"] if pr and pr.get("state") == "OPEN" else None
    code, output = run_checker(
        repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
        body=body, prior_prs=prior_pr_count(repo, branch, exclude),
    )
    if code in (0, EXIT_REVIEW_PENDING):
        return None
    return (
        f"This PR body would fail the Git operations covenant for {branch} @ {head_sha[:12]}:\n"
        f"{failure_lines(output)}\n"
        "Fix the body (start from .github/pull_request_template.md; keep every ## heading and "
        "'- Field: value' lines in field sections) or the branch, then retry."
    )


def cmd_check_body(args: argparse.Namespace) -> int:
    repo = repo_root()
    config = load_config(repo)
    body = Path(args.body_file).read_text(encoding="utf-8")
    failure = check_body_text(repo, config, body, args.base)
    if failure:
        print(failure, file=sys.stderr)
        return 1
    print("governance preflight: PR body passes the covenant's structure and scope checks.")
    return 0


def gh_pr_invocations(command: str) -> list[list[str]]:
    """Split a shell command into `gh pr create|edit ...` argument lists."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    found, current = [], []
    for token in tokens + [";"]:
        if token and set(token) <= set(";&|()"):
            if len(current) >= 3 and current[0] == "gh" and current[1] == "pr" and current[2] in {"create", "edit"}:
                found.append(current)
            current = []
        else:
            current.append(token)
    return found


def option(args: list[str], *names: str) -> str | None:
    for index, token in enumerate(args):
        for name in names:
            if token == name and index + 1 < len(args):
                return args[index + 1]
            if name.startswith("--") and token.startswith(name + "="):
                return token[len(name) + 1:]
    return None


def cmd_claude_hook(_args: argparse.Namespace) -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if event.get("tool_name") != "Bash":
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    if "gh" not in command or "pr" not in command:
        return 0
    invocations = gh_pr_invocations(command)
    if not invocations:
        return 0
    cwd = Path(event.get("cwd") or os.getcwd())
    try:
        repo = repo_root(cwd)
        config = load_config(repo)
    except Skip:
        return 0
    for args in invocations:
        if option(args, "--repo", "-R"):
            continue  # another repository; its own hooks apply
        body_file = option(args, "--body-file", "-F")
        inline = option(args, "--body", "-b")
        if body_file is None and inline is None:
            if args[2] == "create":
                print(
                    "Blocked: create the PR with --body-file built from .github/pull_request_template.md. "
                    "An empty or --fill body fails the Git operations covenant.",
                    file=sys.stderr,
                )
                return 2
            continue  # editing a title or labels leaves the body unchanged
        if body_file is not None:
            if body_file == "-":
                warn("cannot check a PR body read from stdin; write it to a file and use --body-file")
                continue
            path = Path(body_file) if os.path.isabs(body_file) else cwd / body_file
            try:
                body = path.read_text(encoding="utf-8")
            except OSError:
                continue  # the command will fail on its own
        else:
            if "$(" in inline:
                print(
                    "Blocked: pass the PR body with --body-file so the governance preflight can check "
                    "it before GitHub does (a body built by shell substitution cannot be checked).",
                    file=sys.stderr,
                )
                return 2
            body = inline
        try:
            failure = check_body_text(repo, config, body, option(args, "--base", "-B"))
        except Skip as exc:
            warn(str(exc))
            continue
        if failure:
            print(failure, file=sys.stderr)
            return 2
    return 0


# --------------------------------------------------------------------------- install

def cmd_install(args: argparse.Namespace) -> int:
    try:
        repo = repo_root()
    except Skip:
        return 0
    hook = repo / HOOKS_DIR / "pre-push"
    if not hook.exists():
        return 0
    if not os.access(hook, os.X_OK):
        hook.chmod(hook.stat().st_mode | 0o111)
    if git(repo, "config", "--get", "core.hooksPath", check=False) != HOOKS_DIR:
        git(repo, "config", "core.hooksPath", HOOKS_DIR)
        if not args.quiet:
            print(f"governance preflight: core.hooksPath set to {HOOKS_DIR}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    push = sub.add_parser("pre-push")
    push.add_argument("remote_name", nargs="?")
    push.add_argument("remote_url", nargs="?")
    push.set_defaults(func=cmd_pre_push)
    body = sub.add_parser("check-body")
    body.add_argument("--body-file", required=True)
    body.add_argument("--base", help="PR base branch (default: the integration branch)")
    body.set_defaults(func=cmd_check_body)
    sub.add_parser("claude-hook").set_defaults(func=cmd_claude_hook)
    install = sub.add_parser("install")
    install.add_argument("--quiet", action="store_true")
    install.set_defaults(func=cmd_install)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Skip as exc:
        warn(str(exc))
        return 0
    except subprocess.CalledProcessError as exc:
        warn(f"skipped after a tool error: {(exc.stderr or '').strip() or exc}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
