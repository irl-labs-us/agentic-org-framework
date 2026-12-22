#!/usr/bin/env python3
"""Run the hosted Git operations covenant locally, before GitHub does.

Every non-review covenant failure in the framework's pilots was knowable before
the push or PR edit that caused it: merge commits in a feature branch, a PR
body that lacked a required section or field, a manifest or scope that did not
match the diff, or an undeclared high-risk change. This preflight runs the
*trusted base's* checker (the same file the hosted workflow runs) against the
exact commit and PR body GitHub will evaluate, and stops the publication when
the checker reports a covenant failure.

Subcommands:

  pre-push      Git pre-push hook. Reads Git's ref lines from stdin. For each
                feature branch pushed to the configured remote, checks the new
                head with the open PR's body (manifest refreshed, as the review
                publisher does after a push) or, before a PR exists, with a
                synthetic body so that branch-shape problems (merge commits,
                stale base, forbidden files, reused branch) are caught.
  check-body    Check a PR body file before `gh pr create` or `gh pr edit`.
                For an open PR it is checked against the PR's pushed head, the
                commit GitHub will evaluate when the body changes.
  claude-hook   Claude Code PreToolUse hook for Bash. Checks the body of
                `gh pr create` / `gh pr edit` commands and blocks them (exit 2)
                when the covenant would fail.
  install       Point this clone at the tracked hooks (core.hooksPath). It
                never replaces a different hooks path that is already set.

Only a definite covenant failure blocks: the checker exits 1 with a `FAIL:`
line. A pending review (exit 78) passes. Anything else (no network, no `gh`,
no policy on the base yet, a checker that crashes or predates a flag) warns
and allows, because the hosted check remains the enforcement point.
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
SEPARATORS = set(";&|()\n")
UNKNOWN_DIR = "\0unknown"
UNAVAILABLE_MARKERS = ("auth", "logged in", "log in", "token", "credentials", "could not resolve host",
                       "connection", "network", "timeout", "timed out", "unable to connect")
# The checker compares Git's path lists, so it must see them as the hosted runner
# does. The settings that change `git diff --name-only` are pinned to Git's
# defaults as command-line parameters, which outrank system, global and
# repository config. The caller's own `git -c` / GIT_CONFIG_COUNT entries are
# dropped, except safe.directory, which Git reads only from those places and
# the user's system/global config (both still read). The old 'key=value'
# parameter format is used because every Git version accepts it.
PINNED_GIT_CONFIG = (("core.quotepath", "true"), ("diff.renames", "true"), ("diff.relative", "false"),
                     ("diff.noprefix", "false"))
_CALLER_OVERRIDES = ("GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")


def _sq(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"


def runner_git_env() -> dict[str, str]:
    # System and global values are already read by the child. Replaying
    # repository-local configuration as command options would promote trust.
    result = subprocess.run(
        ["git", "config", "--show-scope", "-z", "--get-all", "safe.directory"],
        capture_output=True,
    )
    if result.returncode not in (0, 1) or result.stderr:
        raise Skip("unable to read scoped Git directory trust")
    parts = result.stdout.split(b"\0")
    if parts.pop() or len(parts) % 2:
        raise Skip("incomplete scoped Git configuration")
    caller_safe = [os.fsdecode(value) for scope, value in zip(parts[::2], parts[1::2])
                   if scope == b"command"]
    env = {key: value for key, value in os.environ.items()
           if key not in _CALLER_OVERRIDES and not re.match(r"GIT_CONFIG_(KEY|VALUE)_\d+$", key)}
    entries = [f"{key}={value}" for key, value in PINNED_GIT_CONFIG]
    entries += [f"safe.directory={value}" for value in caller_safe]
    env["GIT_CONFIG_PARAMETERS"] = " ".join(_sq(entry) for entry in entries)
    return env


class Skip(Exception):
    """The preflight cannot reach a verdict here; the hosted check stays authoritative."""


def run(*args: str, cwd: Path | None = None, check: bool = True, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, env=env)
    if check and result.returncode:
        raise subprocess.CalledProcessError(result.returncode, args, result.stdout, result.stderr)
    return result.stdout


def git(repo: Path, *args: str, check: bool = True, env: dict[str, str] | None = None) -> str:
    return run("git", "-C", str(repo), *args, check=check, env=env).strip()


def warn(message: str) -> None:
    print(f"governance preflight: {message}", file=sys.stderr)


def repo_root(start: Path | None = None) -> Path:
    try:
        return Path(git(start or Path.cwd(), "rev-parse", "--show-toplevel"))
    except (subprocess.CalledProcessError, OSError) as exc:
        raise Skip("not inside a Git repository") from exc


def load_config(repo: Path) -> dict:
    path = repo / ".agentic-org.json"
    if not path.exists() or not (repo / WORKFLOW).exists():
        raise Skip("this repository does not run the Git operations covenant")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Skip(f"cannot read .agentic-org.json: {exc}") from exc


def branches(config: dict) -> tuple[str, str, str]:
    repository = config.get("repository") or {}
    return (
        repository.get("remote") or "origin",
        repository.get("integration_branch") or "staging",
        repository.get("release_branch") or "main",
    )


def is_archive_branch(branch: str) -> bool:
    """Archive and frozen-evidence branches are never PR heads (see the checker)."""
    for segment in branch.casefold().split("/"):
        if segment in {"archive", "frozen"} or segment.startswith(
            ("archive-", "archive_", "frozen-", "frozen_")
        ):
            return True
    return False


def remote_sha(repo: Path, remote: str, branch: str) -> str:
    git(repo, "fetch", "--quiet", "--no-tags", remote, branch, check=False)
    try:
        return git(repo, "rev-parse", "--verify", f"refs/remotes/{remote}/{branch}^{{commit}}")
    except subprocess.CalledProcessError as exc:
        raise Skip(f"cannot resolve {remote}/{branch}; fetch it and retry") from exc


def trusted_policy(repo: Path, base_sha: str, workdir: Path) -> Path:
    """Extract the base commit's checker and configuration, as the workflow does."""
    for relative in POLICY_FILES:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", f"{base_sha}:{relative}"], capture_output=True
        )
        if result.returncode:
            raise Skip(
                f"the base commit {base_sha[:12]} has no {relative}. The hosted covenant will fail "
                "until the governance policy lands on the base branch (first adoption is a "
                "two-stage bootstrap; see GIT_OPERATIONS_COVENANT.md)."
            )
        (workdir / Path(relative).name).write_bytes(result.stdout)
    return workdir


def diff_files(repo: Path, base_sha: str, head_sha: str) -> list[str]:
    output = git(repo, "diff", "--name-only", f"{base_sha}..{head_sha}", env=runner_git_env())
    return sorted(line for line in output.splitlines() if line)


_BodyError = ValueError


# BEGIN shared PR section parser
# Edit check_git_governance.py, then run python scripts/sync_review_parser.py.
def _normalized_body(text: str) -> str:
    # GitHub renders other splitlines() separators inline.
    return text.replace("\r\n", "\n").replace("\r", "\n")


# Only real line starts can open fences. Match the full run before checking
# the info string. Inside inline code, literal comment markers remain visible.
_BODY_TOKEN = re.compile(
    r"^ {0,3}(?P<fence>`{3,}(?!`)(?=[^`\n]*$)|~{3,}(?!~))[^\n]*$"
    r"|(?P<escaped>\\[\\<`])"
    r"|(?<!`)(?P<inline>`+)(?!`)[^\n]*?(?<!`)(?P=inline)(?!`)|<!--",
    re.M,
)


_REVIEW_FIELD = re.compile(r"^[^\S\n]*[-+*][^\S\n]+(decision|reviewed head sha)[^\S\n]*:", re.M | re.I)


def visible_sections(body: str) -> str:
    """Mask comments and code blocks without moving any heading or newline."""
    pieces = []
    start = cursor = 0
    while token := _BODY_TOKEN.search(body, cursor):
        cursor = token.end()
        # Consume escape pairs left-to-right so only odd runs escape an opener.
        if token["inline"] or token["escaped"]:
            continue
        if fence := token["fence"]:
            # Skip the entire block at once. Neither apparent headings nor
            # comment markers inside it can affect the rest of the body.
            end = re.compile(r"^ {0,3}" + fence[0] + "{" + str(len(fence)) + r",}[ \t]*$", re.M)
            closing = end.search(body, cursor)
            if not closing:
                raise _BodyError("unclosed code fence in pull-request body")
            cursor = closing.end()
        else:
            # Indented code can contain prose before the delimiter. Do not
            # treat that delimiter as authority to hide later sections.
            line = body.rfind("\n", 0, token.start()) + 1
            if re.match(r" {4}| {0,3}\t", body[line:line + 4]):
                raise _BodyError("ambiguous indented HTML comment: fence the example")
            close = body.find("-->", cursor)
            if close < 0 or body.find("<!--", cursor, close) >= 0:
                # Legacy automation only recognizes inline literals on one
                # line. Never guess across a potential review boundary.
                raise _BodyError(
                    "ambiguous or unclosed HTML comment in pull-request body. "
                    "Close real comments, or fence multiline examples with ~~~ on separate lines."
                )
            if _REVIEW_FIELD.search(body, cursor, close):
                raise _BodyError("ambiguous review field in HTML comment: fence the example")
            cursor = close + 3
        pieces.append(body[start:token.start()])
        pieces.append(re.sub(r"[^\n]", " ", body[token.start():cursor]))
        start = cursor
    pieces.append(body[start:])
    return "".join(pieces)


def _guard_review_fields(visible: str, headings) -> None:
    """Keep a boundary in legacy prose from dropping a decision during reads or edits."""
    # Reserve these labels throughout the body. Examples belong in fences.
    # A second decision, even after an apparent heading, requires reconciliation.
    review = [i for i, row in enumerate(headings)
              if row[0].strip().casefold() == "## risk and review evidence"]
    if len(review) > 1:
        raise _BodyError("duplicate section: Risk and review evidence")
    seen = set()
    for field in _REVIEW_FIELD.finditer(visible):
        key = field[1].casefold()
        if not review:
            raise _BodyError("pull-request body is missing '## Risk and review evidence'")
        if key in seen:
            raise _BodyError(f"ambiguous review field: {key}")
        index = review[0]
        if field.start() < headings[index].end() or (
            index + 1 < len(headings) and field.start() >= headings[index + 1].start()
        ):
            raise _BodyError(f"misplaced review field: {key}")
        seen.add(key)


def _section(body: str, heading: str, *, required=True):
    """Return visible text and edit offsets in the newline-normalized body."""
    visible = visible_sections(body)
    # Preserve legacy Unicode prefixes and masked comments. A raw leading
    # tab stop or four spaces starts indented code, never a heading.
    candidates = list(re.finditer(r"^[^\S\n]*## [^\n]*", visible, re.M))
    headings = [row for row in candidates
                if not re.match(r" {4}| {0,3}\t", body[row.start():row.start() + 4])]
    _guard_review_fields(visible, headings)
    # Older writers treated indented lines as boundaries. Ignoring one could
    # erase its contents or append a duplicate. Require unambiguous markup.
    if len(headings) != len(candidates):
        raise _BodyError("ambiguous indented heading: unindent the section or fence the example")
    matches = [i for i, row in enumerate(headings)
               if row[0].strip().casefold() == f"## {heading}".casefold()]
    if not matches:
        if required:
            raise _BodyError(f"pull-request body is missing '## {heading}'")
        return None
    if len(matches) != 1:
        raise _BodyError(f"duplicate section: {heading}")
    index = matches[0]
    row = headings[index]
    # Cut before any trailing comment. Preserve the next heading's indentation
    # without leaving a dangling comment closure in front of it.
    start = row.start() + len(row[0].rstrip())
    end = len(body)
    if index + 1 < len(headings):
        following = headings[index + 1]
        marker = visible.index("## ", following.start(), following.end())
        end = following.start() + len(body[following.start():marker].rstrip())
    return visible, start, end
# END shared PR section parser


def replace_section(body: str, title: str, content: str) -> str:
    body = _normalized_body(body)
    section = _section(body, title, required=False)
    if section is None:
        return body.rstrip() + f"\n\n## {title}\n\n{content}\n"
    _, start, end = section
    return body[:start] + "\n\n" + content.strip("\n") + "\n\n" + body[end:]


def manifest(files: list[str]) -> str:
    return "\n".join(f"- `{name}`" for name in files)


def synthetic_body(files: list[str]) -> str:
    """A body that satisfies every body rule, so only branch-shape rules can fail."""
    approved = "\n".join(f"- Approved path: `{name}`" for name in files)
    return (
        "## Outcome\n\nLocal governance preflight.\n\n"
        "## Coordination and scope\n\nLocal governance preflight.\n\n"
        "## Evidence\n\nLocal governance preflight.\n\n"
        f"## Authorized scope\n\n- Scope reference: local preflight\n{approved}\n\n"
        f"## Changed-file manifest\n\n{manifest(files)}\n\n"
        "## Risk and review evidence\n\n- Risk class: high\n- Reviewed head SHA: pending\n"
    )


class GitHub:
    """Minimal `gh` access. `available` is False when gh is missing or unauthenticated."""

    def __init__(self, repo: Path):
        self.repo = repo
        self.available = bool(shutil.which("gh"))
        self.warned = False

    def json(self, *args: str):
        if not self.available:
            return None
        result = subprocess.run(["gh", *args], cwd=self.repo, text=True, capture_output=True)
        if result.returncode:
            # "no pull requests found" or an unknown PR number is an answer. Only an
            # authentication or connection problem means gh cannot help at all.
            message = (result.stderr + result.stdout).casefold()
            if "no pull requests found" in message or "could not resolve to a pullrequest" in message:
                return None
            if any(marker in message for marker in UNAVAILABLE_MARKERS):
                self.available = False
            return None
        try:
            return json.loads(result.stdout)
        except ValueError:
            return None

    def note_unavailable(self, what: str) -> None:
        if not self.available and not self.warned:
            warn(f"`gh` is unavailable or not signed in, so {what} could not be checked; "
                 "branch-shape checks still ran.")
            self.warned = True

    def prior_prs(self, branch: str, exclude: int | None) -> int:
        prs = self.json("pr", "list", "--state", "all", "--head", branch, "--limit", "100", "--json", "number")
        return sum(1 for pr in prs or [] if pr.get("number") != exclude)


def run_checker(
    repo: Path, *, base_ref: str, head_ref: str, base_sha: str, head_sha: str, body: str,
    prior_prs: int = 0, solo_mode: bool | None = None,
) -> tuple[str, str]:
    """Return ("pass" | "fail", output). Anything indeterminate raises Skip."""
    with tempfile.TemporaryDirectory(prefix="governance-preflight-") as tmp:
        policy = trusted_policy(repo, base_sha, Path(tmp))
        body_file = Path(tmp) / "body.md"
        body_file.write_text(body, encoding="utf-8")
        command = [
            sys.executable, "-s", "-E", str(policy / "check_git_governance.py"),
            "--repo", str(repo), "--config", str(policy / ".agentic-org.json"),
            "--base-ref", base_ref, "--head-ref", head_ref,
            "--base-sha", base_sha, "--head-sha", head_sha, "--body-file", str(body_file),
        ]
        if prior_prs:
            command += ["--prior-pr-count", str(prior_prs)]
        if solo_mode is not None:
            command.append("--solo-mode" if solo_mode else "--no-solo-mode")
        # The script's own directory (the trusted extraction) supplies framework_config.
        result = subprocess.run(command, cwd=tmp, text=True, capture_output=True,
                                env=runner_git_env())
    output = (result.stderr + result.stdout).strip()
    if result.returncode in (0, EXIT_REVIEW_PENDING):
        return "pass", output
    fails = re.findall(r"^FAIL: (.*)$", output, re.M)
    # A FAIL that only reports a Git error (ownership, old Git, missing object) is
    # about this machine, not about the branch or body.
    if result.returncode == 1 and fails and not all(re.match(r"git .* failed: ", f) for f in fails):
        return "fail", output
    # A crash, an argparse error from an older checker, an old Python: not a verdict.
    last = output.splitlines()[-1] if output else f"exit {result.returncode}"
    raise Skip(f"the base's checker did not run cleanly here ({last}); the hosted check will decide")


def failure_lines(output: str) -> str:
    return "\n".join(line for line in output.splitlines() if line.startswith("FAIL:")) or output


# --------------------------------------------------------------------------- pre-push

def check_push(repo: Path, config: dict, github: GitHub, branch: str, head_sha: str) -> str | None:
    """Return a failure message, or None when the push is acceptable."""
    remote, integration, release = branches(config)
    if branch in {integration, release} or is_archive_branch(branch):
        return None
    pr = github.json("pr", "view", branch, "--json", "number,state,body,baseRefName")
    if pr and pr.get("state") == "OPEN" and pr.get("baseRefName"):
        base_ref = pr["baseRefName"]
        base_sha = remote_sha(repo, remote, base_ref)
        files = diff_files(repo, base_sha, head_sha)
        try:
            body = replace_section(pr.get("body") or "", "Changed-file manifest", manifest(files))
        except _BodyError as exc:
            return f"Cannot safely refresh the PR manifest: {exc}"
        verdict, output = run_checker(
            repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
            body=body, prior_prs=github.prior_prs(branch, pr.get("number")),
        )
        where = f"PR #{pr['number']}"
    else:
        github.note_unavailable("the open PR's scope and risk class")
        base_ref = integration
        base_sha = remote_sha(repo, remote, base_ref)
        files = diff_files(repo, base_sha, head_sha)
        if not files:
            return None
        verdict, output = run_checker(
            repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
            body=synthetic_body(files), prior_prs=github.prior_prs(branch, None), solo_mode=True,
        )
        where = "the branch (no open PR found)"
    if verdict == "pass":
        return None
    return (
        f"The Git operations covenant would fail for {where} at {head_sha[:12]}:\n"
        f"{failure_lines(output)}\n"
        "Fix the branch, or fix the PR body with `gh pr edit` (its manifest must match the head "
        "GitHub currently has), then push."
    )


def cmd_pre_push(args: argparse.Namespace) -> int:
    repo = repo_root()
    config = load_config(repo)
    remote, integration, release = branches(config)
    if args.remote_name and args.remote_name != remote:
        return 0  # backups and forks are not governed PR remotes
    github = GitHub(repo)
    failures, checked = [], []
    for line in sys.stdin:
        parts = line.split()
        if len(parts) != 4:
            continue
        _local_ref, local_sha, remote_ref, _remote_sha = parts
        if local_sha == ZERO or not remote_ref.startswith("refs/heads/"):
            continue
        branch = remote_ref[len("refs/heads/"):]
        try:
            failure = check_push(repo, config, github, branch, local_sha)
        except Skip as exc:
            warn(f"{branch}: {exc}")
            continue
        except Exception as exc:  # noqa: BLE001 - keep other refs' verdicts
            warn(f"{branch}: skipped after an unexpected error: {type(exc).__name__}: {exc}")
            continue
        if failure:
            failures.append(failure)
        elif branch not in {integration, release} and not is_archive_branch(branch):
            checked.append((branch, local_sha))
    if failures:
        for failure in failures:
            print(f"\nBLOCKED by governance preflight. {failure}", file=sys.stderr)
        print("\n(The hosted check runs the same rules; pushing now would only produce a red check.)",
              file=sys.stderr)
        return 1
    for branch, sha in checked:
        warn(
            f"{branch} @ {sha[:12]} passes the covenant's structure and scope checks. Agent handoff: "
            "refresh the PR and publish the independent review of this exact SHA "
            "(AGENTS.md, 'After every agent push to a feature PR')."
        )
    return 0


# --------------------------------------------------------------------------- PR body checks

def check_body_text(
    repo: Path, config: dict, body: str, *, base_ref: str | None = None,
    pr_ref: str | None = None, head_branch: str | None = None,
) -> str | None:
    """Check `body` against the commit GitHub will evaluate.

    For an existing PR (`pr_ref`, or the PR of `head_branch`/the current branch)
    that is the PR's pushed head, not the local HEAD. For a new PR it is the
    pushed branch tip when there is one, otherwise the local HEAD.
    """
    remote, integration, release = branches(config)
    github = GitHub(repo)
    branch = head_branch or git(repo, "branch", "--show-current")
    pr = github.json("pr", "view", *( [pr_ref] if pr_ref else [branch] if branch else [] ),
                     "--json", "number,state,headRefName,headRefOid,baseRefName")
    if pr_ref and not pr:
        if not github.available:
            github.note_unavailable("the PR named in the command")
        raise Skip("cannot identify the requested PR")
    if pr and pr.get("state") != "OPEN":
        raise Skip("PR is closed or merged")
    if pr:
        branch = pr["headRefName"]
        base_ref = base_ref or pr["baseRefName"]
        head_sha = pr["headRefOid"]
        git(repo, "fetch", "--quiet", "--no-tags", remote, branch, check=False)
        if git(repo, "cat-file", "-t", head_sha, check=False) != "commit":
            raise Skip(f"PR head {head_sha[:12]} is not available locally")
        exclude = pr.get("number")
    else:
        if not branch or branch in {integration, release}:
            raise Skip("no open PR or feature branch to check")
        # A new PR's head is the pushed branch tip; fall back to the local HEAD only
        # for the current branch (gh pushes it when creating the PR).
        git(repo, "fetch", "--quiet", "--no-tags", remote, branch, check=False)
        try:
            head_sha = git(repo, "rev-parse", "--verify", f"refs/remotes/{remote}/{branch}^{{commit}}")
        except subprocess.CalledProcessError:
            if branch != git(repo, "branch", "--show-current"):
                raise Skip(f"{remote}/{branch} is not available locally") from None
            head_sha = git(repo, "rev-parse", "HEAD")
        exclude = None
    base_ref = base_ref or integration
    base_sha = remote_sha(repo, remote, base_ref)
    verdict, output = run_checker(
        repo, base_ref=base_ref, head_ref=branch, base_sha=base_sha, head_sha=head_sha,
        body=body, prior_prs=github.prior_prs(branch, exclude),
    )
    if verdict == "pass":
        return None
    return (
        f"This PR body would fail the Git operations covenant for {branch} @ {head_sha[:12]} "
        "(the commit GitHub evaluates):\n"
        f"{failure_lines(output)}\n"
        "Fix the body (start from .github/pull_request_template.md; keep every ## heading and only "
        "'- Field: value' lines in field sections; list the manifest for the pushed head) or the "
        "branch, then retry."
    )


def read_body(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Skip(f"cannot read PR body {path}: {exc}") from exc


def cmd_check_body(args: argparse.Namespace) -> int:
    repo = repo_root()
    config = load_config(repo)
    failure = check_body_text(repo, config, read_body(Path(args.body_file)), base_ref=args.base,
                              pr_ref=args.pr, head_branch=args.head)
    if failure:
        print(failure, file=sys.stderr)
        return 1
    print("governance preflight: PR body passes the covenant's structure and scope checks.")
    return 0


PREFIXES = {"command", "env", "exec", "noglob", "builtin"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def gh_pr_invocations(command: str) -> list[list[str]]:
    """Split a shell command into `gh pr create|edit ...` argument lists."""
    return [words for words, _cwd in gh_pr_invocations_with_cwd(command)]


def gh_pr_invocations_with_cwd(command: str) -> list[tuple[list[str], str | None]]:
    """Like gh_pr_invocations, also returning the directory of a preceding `cd`.

    Invocations aimed at another repository (GH_REPO=...) are left out.
    """
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    found, current, directory, exported_other_repo = [], [], None, False
    for token in tokens + [";"]:
        if token and set(token) <= SEPARATORS:
            words = list(current)
            other_repo = False
            while words and (words[0] in PREFIXES or ASSIGNMENT.match(words[0])):
                other_repo = other_repo or words[0].startswith(("GH_REPO=", "GH_HOST="))
                words.pop(0)
            if words[:1] == ["export"] and any(w.startswith(("GH_REPO=", "GH_HOST=")) for w in words[1:]):
                exported_other_repo = True
            if words[:1] == ["cd"]:
                target = words[1] if len(words) == 2 else None
                if target is None or target == "-" or target.startswith("~"):
                    directory = UNKNOWN_DIR  # cannot resolve; skip later invocations
                elif directory != UNKNOWN_DIR:
                    directory = target if os.path.isabs(target) or directory is None else os.path.join(directory, target)
            elif (len(words) >= 3 and Path(words[0]).name == "gh" and words[1] == "pr"
                    and words[2] in {"create", "edit"} and not other_repo and not exported_other_repo
                    and directory != UNKNOWN_DIR):
                found.append((words, directory))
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


def edit_target(args: list[str]) -> str | None:
    """The PR argument of `gh pr edit [<number> | <url> | <branch>]`, if any."""
    takes_value = {"-b", "--body", "-F", "--body-file", "-B", "--base", "-t", "--title", "-R", "--repo",
                   "--add-label", "--remove-label", "--add-reviewer", "--remove-reviewer",
                   "--add-assignee", "--remove-assignee", "--add-project", "--remove-project",
                   "-m", "--milestone"}
    skip = False
    for token in args[3:]:
        if skip:
            skip = False
            continue
        if token in takes_value:
            skip = True
            continue
        if token.startswith("-"):
            continue
        return token
    return None


def cmd_claude_hook(_args: argparse.Namespace) -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if event.get("tool_name") != "Bash":
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    if "gh" not in command or "pr" not in command:
        return 0
    invocations = gh_pr_invocations_with_cwd(command)
    if not invocations:
        return 0
    event_cwd = Path(event.get("cwd") or os.getcwd())
    for args, directory in invocations:
        cwd = event_cwd / directory if directory else event_cwd
        try:
            repo = repo_root(cwd)
            config = load_config(repo)
        except Skip:
            continue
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
        try:
            if body_file is not None:
                if body_file == "-":
                    warn("cannot check a PR body read from stdin; write it to a file and use --body-file")
                    continue
                path = Path(body_file) if os.path.isabs(body_file) else cwd / body_file
                if not path.exists():
                    continue  # the command will fail on its own
                body = read_body(path)
            else:
                if "$(" in inline:
                    print(
                        "Blocked: pass the PR body with --body-file so the governance preflight can "
                        "check it before GitHub does (a body built by shell substitution cannot be "
                        "checked).",
                        file=sys.stderr,
                    )
                    return 2
                body = inline
            failure = check_body_text(
                repo, config, body, base_ref=option(args, "--base", "-B"),
                pr_ref=edit_target(args) if args[2] == "edit" else None,
                head_branch=option(args, "--head", "-H") if args[2] == "create" else None,
            )
        except Skip as exc:
            warn(str(exc))
            continue
        except (subprocess.CalledProcessError, OSError) as exc:
            warn(f"skipped after a tool error: {exc}")
            continue
        if failure:
            print(failure, file=sys.stderr)
            return 2
    return 0


# --------------------------------------------------------------------------- install

def install(repo: Path, *, quiet: bool = False) -> int:
    hook = repo / HOOKS_DIR / "pre-push"
    if not hook.exists():
        return 0
    if not os.access(hook, os.X_OK):
        hook.chmod(hook.stat().st_mode | 0o111)
    current = git(repo, "config", "--get", "core.hooksPath", check=False)
    if current == HOOKS_DIR:
        return 0
    if current:
        # Never silently disable another hook manager (husky, lefthook, pre-commit, ...).
        warn(f"core.hooksPath is already {current!r}; not replacing it. Call "
             f"`python3 scripts/governance_preflight.py pre-push \"$@\"` from that pre-push hook instead.")
        return 0
    git(repo, "config", "core.hooksPath", HOOKS_DIR)
    if not quiet:
        print(f"governance preflight: core.hooksPath set to {HOOKS_DIR}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    try:
        repo = repo_root()
    except Skip:
        return 0
    return install(repo, quiet=args.quiet)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    push = sub.add_parser("pre-push")
    push.add_argument("remote_name", nargs="?")
    push.add_argument("remote_url", nargs="?")
    push.set_defaults(func=cmd_pre_push)
    body = sub.add_parser("check-body")
    body.add_argument("--body-file", required=True)
    body.add_argument("--pr", help="PR number or branch to check against (default: the current branch's PR)")
    body.add_argument("--head", help="head branch of a PR not yet created (default: the current branch)")
    body.add_argument("--base", help="PR base branch (default: the PR's base, else the integration branch)")
    body.set_defaults(func=cmd_check_body)
    sub.add_parser("claude-hook").set_defaults(func=cmd_claude_hook)
    install_parser = sub.add_parser("install")
    install_parser.add_argument("--quiet", action="store_true")
    install_parser.set_defaults(func=cmd_install)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Skip as exc:
        if args.command == "check-body":
            warn(f"unchecked: {exc}")
            return 2
        warn(str(exc))
        return 0
    except Exception as exc:  # noqa: BLE001 - hooks remain best effort
        if args.command == "check-body":
            warn(f"unchecked: {type(exc).__name__}")
            return 2
        warn(f"skipped after an unexpected error: {type(exc).__name__}: {exc}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
