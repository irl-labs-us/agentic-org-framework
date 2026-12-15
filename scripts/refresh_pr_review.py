#!/usr/bin/env python3
"""Refresh a feature PR after an agent push, then publish its independent review."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlsplit


def run(*args, **kwargs):
    return subprocess.run(args, text=True, check=True, capture_output=True, **kwargs).stdout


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


def file_manifest(base, head):
    raw = run("git", "diff", "--name-only", "-z", base, head).split("\0")[:-1]
    if not raw or any(any(c in name for c in "\n\r`") for name in raw):
        raise ValueError("The PR must have a diff representable by the governance manifest")
    # The covenant parses Git's display names, including quoted Unicode paths.
    names = run("git", "-c", "core.quotePath=true", "diff", "--name-only", base, head).splitlines()
    return "\n".join(f"- `{name}`" for name in sorted(names)), len(names)


def covenant_runs(snapshot, repo):
    """Collect the covenant runs actually displayed on this PR head."""
    runs = {}
    for check in snapshot["statusCheckRollup"]:
        if (check.get("workflowName"), check.get("name")) != ("Git governance", "Git operations covenant"):
            continue
        path = urlsplit(check["detailsUrl"]).path
        match = re.fullmatch(r"/" + re.escape(repo) + r"/actions/runs/(\d+)/job/(\d+)/?", path, re.I)
        if match:
            run_id, job_id = map(int, match.groups())
        else:
            # GitHub sometimes links a new check run as /<repo>/runs/<job id>
            # before the Actions job URL is available. Resolve its run id.
            short = re.fullmatch(r"/" + re.escape(repo) + r"/runs/(\d+)/?", path, re.I)
            if not short:
                raise ValueError("Unrecognized covenant check URL: " + check["detailsUrl"])
            job_id = int(short.group(1))
            run_id = int(json.loads(run("gh", "api", f"repos/{repo}/actions/jobs/{job_id}"))["run_id"])
        # GitHub may briefly return jobs from two attempts of the same run.
        if run_id not in runs or runs[run_id][0] < job_id:
            runs[run_id] = (job_id, check["conclusion"] if check["status"] == "COMPLETED" else "PENDING")
    return runs


def belongs_to_review(repo, rid, approved):
    detail = json.loads(run("gh", "api", f"repos/{repo}/actions/runs/{rid}"))
    if (detail["head_sha"] != approved["headRefOid"] or detail["event"] != "pull_request_target"
            or detail["path"] != ".github/workflows/git-governance.yml"):
        return False
    # GitHub's pull_requests array may be empty for pull_request_target. The
    # trusted workflow emits event bindings before enforcement in named steps.
    logs = run("gh", "run", "view", str(rid), "--repo", repo, "--log")
    for step, key, value in (
        ("Collect live pull-request metadata and branch history", "PR_NUMBER", str(approved["number"])),
        ("Prepare trusted policy and candidate history", "BASE_SHA", approved["baseRefOid"]),
    ):
        pattern = r"^Git operations covenant\t" + re.escape(step) + r"\t\S+[ \t]+" + key + r": (\S+)[ \t]*$"
        found = set(re.findall(pattern, logs, re.M))
        if not found:
            raise ValueError(f"Cannot verify {key} for governance run {rid}; inspect the run")
        if found != {value}:
            return False
    return True


def settle_governance(repo, approved, live, before_edit, *, timeout=600, pause=time.sleep):
    """Wait for current approval validation, then clear earlier same-head failures."""
    deadline = time.monotonic() + timeout
    retried = {}
    bindings = {}
    while time.monotonic() < deadline:
        snapshot = live()
        if any(snapshot[key] != approved[key] for key in ("state", "body", "headRefOid", "baseRefOid")):
            raise ValueError("PR changed during governance checks; reconcile the new candidate")
        runs = covenant_runs(snapshot, repo)
        # A body edit triggers an asynchronous run. An earlier green result is
        # insufficient evidence that the newly published review was accepted.
        if not runs or (before_edit is not None and not runs.keys() - before_edit):
            pause(4)
            continue
        if any(result == "PENDING" for _, result in runs.values()):
            pause(4)
            continue
        if repo.casefold() == "irl-labs-us/agentic-org-framework" and all(
                result == "SKIPPED" for _, result in runs.values()):
            print("GitHub skipped the covenant for the framework source repository.")
            return
        relevant = {}
        for rid, (job, result) in runs.items():
            if result in {"CANCELLED", "SKIPPED"}:
                continue
            if (rid, job) not in bindings:
                bindings[rid, job] = belongs_to_review(repo, rid, approved)
            if bindings[rid, job]:
                relevant[rid] = (job, result)
        runs = relevant
        if not runs or (before_edit is not None and not runs.keys() - before_edit):
            pause(4)
            continue
        latest = max(runs)
        if runs[latest][1] != "SUCCESS":
            raise ValueError(f"Latest governance run {latest} concluded {runs[latest][1]}; inspect its findings")
        # Observe a fresh job id before accepting a requested retry. Otherwise
        # the API may still be serving the previous failed attempt.
        if any(rid not in runs or runs[rid][0] == job for rid, job in retried.items()):
            pause(4)
            continue
        unexpected = {rid: result for rid, (_, result) in runs.items()
                      if result not in {"SUCCESS", "FAILURE", "CANCELLED", "SKIPPED"}}
        if unexpected:
            raise ValueError(f"Governance needs investigation: {unexpected}")
        failures = sorted(rid for rid, (_, result) in runs.items() if result == "FAILURE")
        # A covenant run also passes while review is pending; the separate
        # "Independent review" status says whether this head is approved.
        review = [check.get("state") for check in snapshot["statusCheckRollup"]
                  if check.get("context") == "Independent review"]
        if not failures and (not review or review[-1] != "SUCCESS"):
            if review and review[-1] in {"FAILURE", "ERROR"}:
                raise ValueError(f"Independent review status is {review[-1]}; inspect the covenant run")
            pause(4)
            continue
        if not failures:
            print(f"Governance passed for {approved['headRefOid']}; verified {len(runs)} run(s).")
            return
        rid = failures[0]
        if rid in retried:
            raise ValueError(f"Governance run {rid} still fails after retry; inspect its findings")
        print(f"Rerunning superseded governance failure {rid}.", flush=True)
        run("gh", "run", "rerun", str(rid), "--repo", repo, "--failed")
        retried[rid] = runs[rid][0]
        pause(4)
    raise ValueError("Timed out waiting for GitHub governance; inspect runs and resume with the same review")


def review_decision(fields: str, head: str) -> str:
    """Validate the same single record we are about to publish."""
    normalized = _normalized_body(fields)
    lines = normalized.split("\n")
    if visible_sections(normalized) != normalized or any(line.lstrip().startswith("#") for line in lines):
        raise ValueError("Review fields cannot introduce headings, comments or code fences")
    decisions = ("approve", "block", "needs-work")
    for label, choices in (("Reviewed head SHA", (head,)), ("Decision", decisions)):
        pattern = re.compile(r"\s*[-*+]\s*" + r"\s+".join(label.split()) + r"\s*:", re.I)
        matches = [line for line in lines if pattern.match(line)]
        if len(matches) != 1 or matches[0] not in {f"- {label}: {item}" for item in choices}:
            raise ValueError(f"Supply exactly one canonical {label} for the pushed head")
    return next(choice for choice in decisions if f"- Decision: {choice}" in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", type=int)
    parser.add_argument("--head", required=True, help="Exact pushed commit")
    parser.add_argument("--review", type=Path, help="Independent review section fields in Markdown")
    parser.add_argument("--base", help="Expected trusted base SHA; required when publishing a review")
    parser.add_argument("--remote", default="origin")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.head):
        raise ValueError("Supply the full pushed commit SHA")
    # Use the authenticated CLI's repository selection for both reads and writes.
    repo = json.loads(run("gh", "repo", "view", "--json", "nameWithOwner"))["nameWithOwner"]

    def live():
        return json.loads(run("gh", "pr", "view", str(args.pr), "--repo", repo, "--json",
                              "number,state,isCrossRepository,headRefOid,baseRefOid,body,statusCheckRollup"))

    pr = live()
    if pr["state"] != "OPEN" or pr["isCrossRepository"] or pr["headRefOid"] != args.head:
        raise ValueError("Expected an open same-repository PR at the supplied head")
    base = pr["baseRefOid"]
    if (args.base or args.review) and args.base != base:
        raise ValueError("Review must use the current PR base SHA")
    run("git", "fetch", "--quiet", "--no-tags", args.remote, base, args.head)
    run("git", "merge-base", "--is-ancestor", base, args.head)
    manifest, count = file_manifest(base, args.head)
    body = replace_section(pr["body"], "Changed-file manifest", manifest)
    if args.review:
        fields = args.review.read_text().strip()
        decision = review_decision(fields, args.head)
        body = replace_section(body, "Risk and review evidence", fields)
    preflight = live()
    if any(preflight[key] != pr[key] for key in pr if key != "statusCheckRollup"):
        raise ValueError("PR changed during preparation; retry from the latest state")
    if body.strip() != pr["body"].strip():
        run("gh", "pr", "edit", str(args.pr), "--repo", repo, "--body-file", "-", input=body)
    current = live()
    if current["headRefOid"] != args.head or current["baseRefOid"] != base or current["body"].strip() != body.strip():
        raise ValueError("PR changed during publication; reconcile the live record")
    print(f"{repo}#{args.pr}: {count} files; base {base}; head {args.head}")
    if args.review and decision == "approve":
        # Some scaffold profiles have no hosted covenant. Consult GitHub's
        # registered workflows, including installations active from main.
        workflow_paths = run("gh", "api", "--paginate", f"repos/{repo}/actions/workflows?per_page=100",
                             "--jq", '.workflows[] | select(.state == "active") | .path').splitlines()
        if ".github/workflows/git-governance.yml" in workflow_paths:
            edited = body.strip() != pr["body"].strip()
            before = set(covenant_runs(preflight, repo)) if edited else None
            settle_governance(repo, current, live, before)
        else:
            print("No active hosted Git governance workflow.")
    print("Verify other hosted checks." if args.review else "Dispatch an independent reviewer for this exact base and head now.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr.strip() or f"Command failed: {exc.cmd[0]}")
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
