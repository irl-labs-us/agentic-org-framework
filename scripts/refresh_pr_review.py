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


# Match a literal path before its delimiters can start an HTML comment.
# Real comments consume all their contents, including apparent path rows.
_BODY_TOKEN = re.compile(
    r"(^[ \t]*-[ \t]+(?:Approved path:[ \t]+)?`[^`\r\n]+`)|<!--.*?(?:-->|\Z)",
    re.I | re.M | re.S,
)


def visible_sections(body: str) -> str:
    return _BODY_TOKEN.sub(lambda m: m[0] if m[1] else re.sub(r"[^\n]", " ", m[0]), body)


def replace_section(body, title, content):
    # Preserve offsets and CRLF while making lone CR a heading boundary.
    body = re.sub(r"\r(?!\n)", "\n", body)
    visible = visible_sections(body)
    boundary = re.compile(r"^[ \t]*## " + re.escape(title) + r"[ \t]*\r?$", re.M | re.I)
    headings = list(boundary.finditer(visible))
    if len(headings) > 1:
        raise ValueError(f"Ambiguous duplicate PR section: {title}")
    if not headings:
        return body.rstrip() + f"\n\n## {title}\n\n{content}\n"
    after = headings[0].end()
    following = re.search(r"^[ \t]*## ", visible[after:], re.M)
    end = after + following.start() if following else len(body)
    # Comments can start on the target heading or end just before the
    # next heading. Cut at visible tokens, never halfway through a comment.
    after = headings[0].start() + len(headings[0].group().rstrip())
    if following:
        end = visible.index("## ", end)
    return body[:after] + "\n\n" + content + "\n\n" + body[end:]


def file_manifest(base, head):
    raw = run("git", "diff", "--name-only", "-z", base, head).split("\0")[:-1]
    if not raw or any(any(c in name for c in "\n\r`") for name in raw):
        raise ValueError("The PR must have a diff representable by the governance manifest")
    # The covenant parses Git's display names, including quoted Unicode paths.
    names = run("git", "-c", "core.quotePath=true", "diff", "--name-only", base, head).splitlines()
    return "\n".join(f"- `{name}`" for name in sorted(names)), len(names)


def matrix_job(head):
    return f"Full covenant validation ({head})"


def status_run(check, repo):
    match = re.fullmatch(r"https://github\.com/" + re.escape(repo) + r"/actions/runs/([1-9][0-9]*)",
                         check.get("targetUrl") or "", re.I)
    if not match:
        raise ValueError("Unrecognized covenant status source")
    return int(match[1])


def matrix_statuses(snapshot, repo):
    """Return None for legacy workflows and an empty mapping for a new matrix job."""
    checks = snapshot["statusCheckRollup"]
    contexts = ("Git operations covenant", "Independent review")
    if not any(check.get("context") == contexts[0] or
               (check.get("workflowName") == "Git governance" and
                check.get("name") == matrix_job(snapshot["headRefOid"])) for check in checks):
        return None
    explicit = {}
    for check in checks:
        context = check.get("context")
        if context not in contexts:
            continue
        if context in explicit:
            raise ValueError("Ambiguous covenant status")
        explicit[context] = (status_run(check, repo), check.get("state"))
    return explicit


def observed_runs(snapshot, repo):
    # Only the statuses may be visible when a wake runs on another branch.
    before = set(covenant_runs(snapshot, repo))
    before.update(rid for rid, _ in (matrix_statuses(snapshot, repo) or {}).values())
    return before


def matrix_verified(repo, rid, approved):
    # A check_run or workflow_run wake may itself be attached to the default
    # branch. Bind the exact candidate job and its trusted metadata instead.
    url = f"repos/{repo}/actions/runs/{rid}"
    detail = json.loads(run("gh", "api", url))
    if (detail["id"] != rid or detail["path"] != ".github/workflows/git-governance.yml"
            or detail["event"] not in {"pull_request_target", "issue_comment", "check_run",
                                       "workflow_run", "workflow_dispatch"}):
        raise ValueError("Unrecognized covenant workflow")
    if detail["event"] == "workflow_dispatch":
        default = json.loads(run("gh", "api", f"repos/{repo}"))["default_branch"]
        if not default or detail["head_branch"] != default:
            raise ValueError("Manual governance refresh must use the default branch")
    if detail["status"] != "completed":
        return False
    pages = json.loads(run("gh", "api", "--paginate", "--slurp", url + "/jobs?per_page=100"))
    jobs = [job for page in pages for job in page["jobs"]]
    candidate = matrix_job(approved["headRefOid"])
    matches = [job for job in jobs if job["name"] == candidate]
    if (len(matches) != 1 or any(page["total_count"] != len(jobs) for page in pages)
            or matches[0]["status"] != "completed" or matches[0]["conclusion"] != "success"):
        raise ValueError("Missing or unsuccessful candidate covenant job")
    logs = run("gh", "run", "view", str(rid), "--repo", repo, "--log")
    metadata = "Resolve live candidate metadata"
    publish = "Publish final explicit head verdict"
    if re.search("^" + re.escape(candidate + "\t" + publish + "\t") +
                 r"\S+[ \t]+Finite review proof; live owner verification required[ \t]*$", logs, re.M):
        raise ValueError("Finite review proof; live owner verification required")
    # The matrix job also succeeds on a pending proof. Only RC 0 authorizes
    # success. Never combine markers emitted by unrelated jobs or steps.
    verdict = re.escape(candidate + "\t" + publish + "\t")
    codes = re.findall("^" + verdict + r"\S+[ \t]+RC: (\S+)[ \t]*$", logs, re.M)
    if codes in (["78"], ["79"]):
        return False
    if codes != ["0"]:
        raise ValueError(f"Missing or invalid covenant verdict for run {rid}")
    for step, key, expected in (
        (metadata, "COVENANT_PR_NUMBER=", str(approved["number"])),
        (metadata, "COVENANT_BASE_SHA=", approved["baseRefOid"]),
        (metadata, "COVENANT_HEAD_SHA=", approved["headRefOid"]),
        (publish, "PROOF_DEADLINE: ", "none"),
    ):
        prefix = re.escape(candidate + "\t" + step + "\t")
        pattern = "^" + prefix + r"\S+[ \t]+" + re.escape(key) + r"(\S+)[ \t]*$"
        if re.findall(pattern, logs, re.M) != [expected]:
            raise ValueError(f"Cannot bind {key} to approved PR in covenant run {rid}")
    return True


def covenant_runs(snapshot, repo):
    """Collect the covenant runs actually displayed on this PR head."""
    runs = {}
    for check in snapshot["statusCheckRollup"]:
        if (check.get("workflowName") != "Git governance" or check.get("name") not in
                {"Git operations covenant", matrix_job(snapshot.get("headRefOid"))}):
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
        statuses = matrix_statuses(snapshot, repo)
        if statuses is not None:
            ids = {rid for rid, _ in statuses.values()}
            if len(statuses) != 2 or len(ids) != 1 or ids.intersection(before_edit or ()):
                pause(4)
                continue
            rid = ids.pop()
            states = {state for _, state in statuses.values()}
            if states & {"FAILURE", "ERROR"}:
                raise ValueError(f"Covenant status failed for run {rid}")
            if (any(other > rid for other in covenant_runs(snapshot, repo))
                    or not matrix_verified(repo, rid, approved) or states != {"SUCCESS"}):
                pause(4)
                continue
            current = live()
            if any(current[key] != approved[key] for key in ("number", "state", "body", "headRefOid", "baseRefOid")):
                raise ValueError("PR changed during matrix verification")
            if (matrix_statuses(current, repo) != statuses or
                    any(other > rid for other in covenant_runs(current, repo))):
                raise ValueError("Covenant statuses changed during verification")
            print(f"Governance statuses passed for {approved['headRefOid']}. Fresh owner verification required.")
            return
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
    # Match check_git_governance._normalized_body. GitHub renders U+2028 and other
    # splitlines() separators inline, so they cannot introduce new fields.
    lines = fields.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if "<!--" in fields or any(line.lstrip().startswith("#") for line in lines):
        raise ValueError("Review fields cannot introduce headings")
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
            before = observed_runs(preflight, repo) if edited else None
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
