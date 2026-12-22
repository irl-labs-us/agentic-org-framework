#!/usr/bin/env python3
"""Read-only native review evidence for one pull request.

Exit 0 reports diagnostic native evidence only. Never use it as a merge gate.
The owner separately verifies the Low threshold, policy, scope and CI.
"""
from __future__ import annotations
import argparse
from datetime import datetime
import sys
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

BOT_ID = 136622811
APP_ID = 347564
LOGIN = "coderabbitai[bot]"
SLUG = "coderabbitai"
PROTECTED = (".coderabbit.yaml", ".coderabbit.yml", ".coderabbit.config.ts", ".coderabbit/",
             ".github/review-attestation-trust.json",
             ".agentic-org.json", "scripts/check_git_governance.py", "scripts/framework_config.py",
             "scripts/verify_review_attestation.py", "scripts/review_policy.py",
             "scripts/revalidate_covenant.py", ".github/workflows/ai-review-guard.yml",
             ".github/workflows/ai-review-events.yml", ".github/workflows/git-governance.yml",
             ".agentic-org-scaffold/")


SCHEMA = "review-evidence/v1"
PROVIDER = "coderabbit"


class GitHub:
    def __init__(self, timeout=90):
        self.deadline = time.monotonic() + timeout

    def get(self, endpoint):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError("GitHub approval lookup exceeded its deadline")
        # Pin public GitHub, bypass GH_HOST and never accept URLs supplied by a
        # comment/review body. Existing gh/GITHUB_TOKEN auth stays within GitHub.
        result = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint],
                                encoding="utf-8", capture_output=True, check=True, timeout=min(30, remaining))
        if len(result.stdout.encode()) > 4_000_000:
            raise ValueError("GitHub response exceeded its bound")
        return json.loads(result.stdout)


def pages(api, endpoint, key=None):
    result = []
    total = None
    for page in range(1, 31):
        value = api.get(endpoint + ("&" if "?" in endpoint else "?") + f"per_page=100&page={page}")
        if key and (not isinstance(value, dict) or type(value.get("total_count")) is not int or value["total_count"] < 0):
            raise ValueError("Missing GitHub check-run total coverage")
        if key:
            if total is not None and value["total_count"] != total:
                raise ValueError("GitHub result changed during pagination")
            total = value["total_count"]
        items = value.get(key) if key else value
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError("Incomplete GitHub pagination response")
        result.extend(items)
        if len(items) < 100:
            if key and len(result) != total:
                raise ValueError("GitHub result changed during pagination")
            return result
    raise ValueError("GitHub pagination limit reached; no approval verdict")


def same_repository(value, repository):
    return isinstance(value, str) and value.isascii() and value.lower() == repository.lower()


def validate_policy(policy, repository):
    if (policy.get("schema") != 1 or policy.get("provider") != "github-coderabbit"
            or not same_repository(policy.get("repository"), repository) or policy.get("bot_id") != BOT_ID
            or policy.get("app_id") != APP_ID or policy.get("login") != LOGIN
            or policy.get("app_slug") != SLUG or policy.get("check_name") != "CodeRabbit"
            or not isinstance(policy.get("base_branches"), list) or not policy["base_branches"]
            or any(not isinstance(x,str) or not x for x in policy["base_branches"])):
        raise ValueError("Trusted policy must pin this repository and the authenticated CodeRabbit App/bot")


def bind_pr(meta, repository, pr, head, base, head_ref, base_ref):
    if (meta["state"] != "open" or type(meta["number"]) is not int or meta["number"] != pr
            or type(meta["user"]["id"]) is not int or meta["user"]["id"] == BOT_ID):
        raise ValueError("Invalid PR or author")
    for side, sha, ref in (("head", head, head_ref), ("base", base, base_ref)):
        part = meta[side]
        if (part["sha"] != sha or part["ref"] != ref
                or not same_repository(part["repo"]["full_name"], repository)):
            raise ValueError("PR revision, branch or repository mismatch")
    for key in ("additions", "deletions"):
        if type(meta.get(key)) is not int or meta[key] < 0:
            raise ValueError("Invalid PR coverage")
    for key in ("commits", "changed_files"):
        if type(meta[key]) is not int or meta[key] < 1:
            raise ValueError("Invalid PR coverage")


def unique(items, field):
    values = [item.get(field) for item in items if isinstance(item,dict)]
    if (len(values) != len(items) or any(value is None or isinstance(value,(dict,list)) for value in values)
            or len(set(values)) != len(values)):
        raise ValueError("Incomplete or overlapping GitHub collection")


def submission(review):
    value = review.get("submitted_at")
    if not isinstance(value,str):
        raise ValueError("Missing native review submission timestamp")
    stamp = datetime.fromisoformat(value.replace("Z","+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Native review timestamp must be timezone-aware")
    return stamp.timestamp(),review["id"]


def human_holds(reviews, head):
    """A later exact-head approval by the same reviewer can clear their request."""
    holds = []
    for row in reviews:
        if row["state"] != "CHANGES_REQUESTED" or is_native(row):
            continue
        actor = (row.get("user") or {}).get("id")
        # IDs can exist while a review is still pending. A same-second
        # tie cannot establish that the approval was submitted later.
        if type(actor) is int and any(
            (other.get("user") or {}).get("id") == actor
            and other["state"] == "APPROVED" and other.get("commit_id") == head
            and submission(other)[0] > submission(row)[0] for other in reviews
        ):
            continue
        holds.append(f"Native change request {row['id']}")
    return holds


def app_checks(checks):
    return [c for c in checks if isinstance(c.get("app"), dict) and c["app"].get("id") == APP_ID
            and c["app"].get("slug") == SLUG and c.get("name") == "CodeRabbit"]


def is_native(review):
    user = review.get("user") or {}
    return user.get("id") == BOT_ID and user.get("type") == "Bot" and user.get("login") == LOGIN


def native_reviews(reviews):
    return [r for r in reviews if is_native(r)]


def native_decision(reviews, checks, head, pr, repository, head_ref, base, base_ref):
    native = native_reviews(reviews)
    if not native:
        return 78, "No authenticated CodeRabbit native review"
    if any(type(r.get("id")) is not int for r in native):
        raise ValueError("Invalid native review identity")
    # A later COMMENTED review is conservatively pending, not an invitation to
    # resurrect an earlier approval. DISMISSED/CHANGES_REQUESTED revoke it.
    if any(r.get("state") == "PENDING" for r in native):
        return 78, "CodeRabbit has an unfinished native review"
    latest = max(native, key=submission)
    newest_time = submission(latest)[0]
    simultaneous = [r for r in native if submission(r)[0] == newest_time]
    if len({(r.get("state"),r.get("commit_id")) for r in simultaneous}) > 1:
        return 1, "Conflicting latest native review decisions"
    state = latest.get("state")
    if state in {"DISMISSED", "CHANGES_REQUESTED"}:
        return 1, "Latest CodeRabbit native decision is " + state
    if state != "APPROVED" or latest.get("commit_id") != head or not latest.get("submitted_at"):
        return 78, "Latest CodeRabbit review does not approve this exact head"
    owned = app_checks(checks)
    if not owned:
        return 78, "No authenticated CodeRabbit App check for this head"
    if any(type(c.get("id")) is not int for c in owned):
        raise ValueError("Invalid CodeRabbit check identity")
    check = max(owned, key=lambda c: c["id"])
    if check.get("head_sha") != head or check.get("status") != "completed" or check.get("conclusion") != "success":
        return 78, "Latest CodeRabbit App check is incomplete, stale or unsuccessful"
    bound = check.get("pull_requests") or []
    if not bound:
        return 78, "No confirmed PR association on the CodeRabbit App check"
    matches = [x for x in bound if x.get("number") == pr]
    if len(matches) != 1:
        raise ValueError("CodeRabbit App check lacks an unambiguous PR binding")
    for side, sha, ref in (("head", head, head_ref), ("base", base, base_ref)):
        part = matches[0][side]
        if part["sha"] != sha or part["ref"] != ref:
            return 78, "CodeRabbit check references an earlier revision or branch"
    expected_url = f"https://github.com/{repository}/pull/{pr}#pullrequestreview-{latest['id']}"
    # Only the owner and repository are case-insensitive.
    match = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/pull/" + str(pr)
                         + "#pullrequestreview-" + str(latest["id"]), latest.get("html_url") or "")
    if not match or not same_repository(match[1], repository):
        raise ValueError("Native review repository/PR binding is inconsistent")
    return 0, expected_url


def legacy_signal(text):
    """Flag possible legacy records for reconciliation. Never interpret their values."""
    compact = "".join(text.casefold().split())
    return any(key in compact for key in (
        "rolewise-governance-record:", "riskandreviewevidence", "reviewedheadsha:",
        "decision:", "independentreview,whenhighrisk:",
    ))


def legacy_holds(body, comments, deadline):
    """Positive and negative legacy records both require owner reconciliation."""
    def check_time():
        if time.monotonic() >= deadline:
            raise ValueError("Legacy evidence scan exceeded its deadline")

    check_time()
    holds = ["Legacy review in PR body"] if legacy_signal(body) else []
    for comment in comments:
        check_time()
        if legacy_signal(comment["body"]):
            holds.append(f"Legacy review in comment {comment['id']}")
    check_time()
    return holds


def guard(api, policy, repository, pr, head, base, head_ref, base_ref):
    validate_policy(policy, repository)
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repository)
            or type(pr) is not int or pr <= 0 or base_ref not in policy["base_branches"]
            or not head_ref or head_ref == base_ref):
        raise ValueError("Invalid repository, PR or branch")
    if not all(re.fullmatch(r"[0-9a-f]{40}", x) for x in (head, base)):
        raise ValueError("Exact full base/head commits required")
    prefix = f"repos/{repository}"
    route = f"{prefix}/pulls/{pr}"

    def live_pr():
        meta = api.get(route)
        bind_pr(meta, repository, pr, head, base, head_ref, base_ref)
        return meta

    meta = live_pr()
    files = pages(api, route + "/files")
    unique(files, "filename")
    if len(files) != meta["changed_files"]:
        raise ValueError("Changed-file coverage is incomplete")
    protected = set()
    changed_paths = set()
    for item in files:
        names = [item["filename"]]
        if not isinstance(item.get("status"), str) or not item["status"]:
            raise ValueError("Incomplete changed-file status")
        if item["status"] == "renamed" or "previous_filename" in item:
            names.append(item["previous_filename"])
        for name in names:
            if not isinstance(name, str) or not name:
                raise ValueError("Incomplete changed-file paths")
            changed_paths.add(name)
            if any(name == path or (path.endswith("/") and name.startswith(path)) for path in PROTECTED):
                protected.add(name)

    # The PR commit list stops at 250. Never approve truncated author coverage.
    oversized = meta["commits"] > 250
    if not oversized:
        commits = pages(api, route + "/commits")
        unique(commits, "sha")
        if (len(commits) != meta["commits"] or not any(c["sha"] == head for c in commits)
                or not all(re.fullmatch(r"[0-9a-f]{40}", c["sha"]) for c in commits)):
            raise ValueError("Candidate commit coverage is incomplete")
        if any((c.get(k) or {}).get("id") == BOT_ID for c in commits for k in ("author", "committer")):
            raise ValueError("CodeRabbit cannot independently approve code it authored or committed")

    def evidence():
        comments = pages(api, f"{prefix}/issues/{pr}/comments")
        checks = pages(api, f"{prefix}/commits/{head}/check-runs?filter=all", "check_runs")
        reviews = pages(api, route + "/reviews")
        for collection in (comments, checks, reviews):
            unique(collection, "id")
        holds = legacy_holds(meta["body"] or "", comments, api.deadline)
        return reviews, app_checks(checks), holds + human_holds(reviews, head), comments

    # Finish slow coverage reads first. Two samples detect movement but
    # cannot lock GitHub. The consumer must discard evidence on any change.
    first = evidence()
    second = evidence()
    current = live_pr()
    if (first != second or meta["user"]["id"] != current["user"]["id"]
            or any(meta.get(k) != current.get(k) for k in ("body", "commits", "changed_files", "additions", "deletions"))):
        raise ValueError("Review, scope or coverage changed during validation")
    reviews, checks, holds, _ = second
    native, reason = native_decision(reviews, checks, head, pr, repository, head_ref, base, base_ref)
    code = native
    if holds:
        code, reason = 1, "Outstanding independent review hold"
    elif native != 1 and (protected or oversized):
        code = 78
        reason = ("Protected controls require separate owner review" if protected
                  else "Cannot verify authorship above GitHub's 250-commit limit")
    native_state = "unavailable"
    if native == 0 and not oversized:
        native_state = "approved"
    elif code == 78 and not (checks or protected or oversized or holds or native_reviews(reviews)):
        native_state = "absent"
    result = dict(schema=SCHEMA, provider=PROVIDER, repository=repository, pr=pr, base=base, head=head,
                  base_ref=base_ref, head_ref=head_ref, native_state=native_state, observed_at=int(time.time()),
                  native_code_approved=native_state == "approved",
                  evidence_verified=False, independent_holds=holds,
                  reason=reason, protected_changes=sorted(protected),
                  changed_paths=sorted(changed_paths), changed_lines=meta["additions"] + meta["deletions"],
                  scope_sha256=hashlib.sha256((meta.get("body") or "").encode("utf-8")).hexdigest(),
                  authority="Diagnostic only. No release or trust authorization.")
    if native_state == "approved":
        latest = max(native_reviews(reviews), key=submission)
        result.update(review_id=latest["id"], review_submitted_at=latest["submitted_at"],
                      check_id=max(c["id"] for c in checks))
    return code, result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trust", type=Path, required=True, help="Independently reviewed trusted base policy")
    ap.add_argument("--pr", type=int, required=True)
    for name in ("repository", "head", "base", "head-ref", "base-ref"):
        ap.add_argument("--" + name, required=True)
    args = ap.parse_args()
    api = GitHub()
    policy = json.loads(args.trust.read_text(encoding="utf-8"))
    code, result = guard(api, policy, args.repository, args.pr, args.head, args.base,
                         args.head_ref, args.base_ref)
    encoded = json.dumps(result, sort_keys=True)
    if time.monotonic() >= api.deadline:
        result.update(evidence_verified=False, reason="Evidence expired before output")
        print(json.dumps(result, sort_keys=True), flush=True)
        return 1
    print(encoded, flush=True)
    # stdout can block. A successful JSON payload is unusable without exit 0.
    if time.monotonic() >= api.deadline:
        print("Evidence expired during output. Discard the result.", file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"schema": SCHEMA, "provider": PROVIDER, "evidence_verified": False, "error": type(exc).__name__,
                          "reason": "Approval lookup failed or evidence changed"}))
        raise SystemExit(1) from exc
