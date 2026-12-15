#!/usr/bin/env python3
"""Read-only native review evidence for one pull request.

Only exit 0 with a matching result establishes current native evidence.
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
             "scripts/verify_review_attestation.py", "scripts/revalidate_covenant.py", ".github/workflows/ai-review-guard.yml",
             ".github/workflows/ai-review-events.yml", ".github/workflows/git-governance.yml",
             ".agentic-org-scaffold/")


_BodyError = ValueError


# BEGIN shared PR section parser
# Edit check_git_governance.py, then run python scripts/tests/test_review_preview.py --sync-parser.
def _normalized_body(text: str) -> str:
    # GitHub renders other splitlines() separators inline.
    return text.replace("\r\n", "\n").replace("\r", "\n")


# Only real line starts can open fences. Match the full run before checking
# the info string. Inside inline code, literal comment markers remain visible.
_BODY_TOKEN = re.compile(
    r"^ {0,3}(?P<fence>`{3,}(?!`)(?=[^`\n]*$)|~{3,}(?!~))[^\n]*$"
    r"|(?<!`)(?P<inline>`+)(?!`)[^\n]*?(?<!`)(?P=inline)(?!`)|<!--",
    re.M,
)


def visible_sections(body: str) -> str:
    """Mask comments and code blocks without moving any heading or newline."""
    pieces = []
    start = cursor = 0
    while token := _BODY_TOKEN.search(body, cursor):
        cursor = token.end()
        if token["inline"]:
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
            close = body.find("-->", cursor)
            if close < 0 or body.find("<!--", cursor, close) >= 0:
                raise _BodyError("ambiguous or unclosed HTML comment in pull-request body")
            cursor = close + 3
        pieces.append(body[start:token.start()])
        pieces.append(re.sub(r"[^\n]", " ", body[token.start():cursor]))
        start = cursor
    pieces.append(body[start:])
    return "".join(pieces)


def _section(body: str, heading: str, *, required=True):
    """Return visible text and edit offsets in the newline-normalized body."""
    visible = visible_sections(body)
    headings = list(re.finditer(r"^[^\S\n]*## [^\n]*", visible, re.M))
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


def independent_holds(meta, comments, repository, pr, head, base, *, deadline=float("inf")):
    """Human records can deny, never authenticate an approval or clear a hold."""
    def check_time():
        if time.monotonic() >= deadline:
            raise ValueError("Review record parsing exceeded its deadline")

    sources = [("body",meta.get("body") or "",True)]
    for comment in comments:
        check_time()
        actor = comment.get("user") or {}
        if actor.get("id") != meta["user"]["id"] and comment.get("author_association") not in {"OWNER","MEMBER","COLLABORATOR"}:
            continue
        text = comment.get("body") or ""
        marker = "<!-- rolewise-governance-record:v1 -->\n"
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text.startswith(marker):
            continue
        payload=text[len(marker):]
        record = json.loads(payload)
        if not isinstance(record, dict):
            raise ValueError("Malformed independent record")
        if (not same_repository(record.get("repository"), repository)
                or record.get("pr") != pr or record.get("head") != head):
            continue
        # A same-PR/head authorized record cannot disappear merely because its
        # evidence payload is missing or has the wrong type. It is a partial hold.
        evidence = record.get("review_evidence")
        sources.append((str(comment.get("id")),evidence if isinstance(evidence,str) else "",record.get("base")==base))
    holds,expiries = [],[]
    for source,text,current_base in sources:
        check_time()
        text = _normalized_body(text)
        try:
            if source == "body":
                section = _section(text, "Risk and review evidence", required=False)
                if section is None:
                    continue
                visible, start, end = section
                lines = visible[start:end].split("\n")[1:]
            else:
                lines = visible_sections(text).split("\n")
        except _BodyError as exc:
            holds.append(f"{source}: {exc}")
            continue
        fields = {}
        for line in lines:
            match = re.fullmatch(r"\s*-\s+([^:]+):\s*(.*?)\s*",line)
            if match:fields.setdefault(match[1].strip().casefold(),[]).append(match[2].strip())
        recorded = fields.get("reviewed head sha",[])
        decisions=[value.casefold() for value in fields.get("decision",[])]
        if source != "body" and (len(decisions)!=1 or decisions[0] not in {"approve","block","needs-work"}):
            holds.append(source+": partial or invalid independent review decision")
            continue
        if source != "body" and recorded != [head]:
            holds.append(source+": partial or inconsistent current-head review record")
            continue
        placeholders = {"", "pending", "none", "n/a", "tbd", "not-yet-reviewed"}
        if any(value.casefold() not in placeholders and not re.fullmatch(r"[0-9a-f]{40}",value) for value in recorded):
            holds.append(source+": malformed independent review binding")
            continue
        if head not in recorded:
            continue
        if recorded != [head]:
            holds.append(source+": ambiguous current-head review binding")
            continue
        if len(decisions)!=1 or decisions[0] not in {"approve","block","needs-work"}:
            holds.append(source+": partial or invalid current-head review decision")
            continue
        if decisions[0] in {"block", "needs-work"}:
            holds.append(source+": independent review hold")
            continue
        # A veto survives a base move. A superseded positive record cannot
        # constrain the expiry of evidence for the new base.
        if not current_base:
            continue
        values = fields.get("decision expiry",[])
        if len(values) > 1:
            holds.append(source+": ambiguous expiry")
        decision_time=None
        supplied=fields.get("decision timestamp",[])
        if supplied:
            try:
                if len(supplied)!=1:raise ValueError("ambiguous timestamp")
                decision_time=datetime.fromisoformat(supplied[0].replace("Z","+00:00"))
                if decision_time.tzinfo is None:raise ValueError("missing timezone")
            except ValueError:
                holds.append(source+": invalid or ambiguous original decision timestamp")
                continue
        for value in values:
            if value.casefold() in {"none","n/a"}:continue
            try:
                stamp = datetime.fromisoformat(value.replace("Z","+00:00"))
                if stamp.tzinfo is None:raise ValueError("missing timezone")
                if decision_time is not None and stamp <= decision_time:
                    holds.append(source+": expiry is not later than original decision timestamp")
                if stamp.timestamp() <= time.time():holds.append(source+": expired review record")
                expiries.append((stamp.timestamp(),value))
            except ValueError:
                holds.append(source+": invalid expiry")
    check_time()
    return sorted(holds), min(expiries)[1] if expiries else None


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
    for item in files:
        names = [item["filename"]]
        if item.get("status") == "renamed" or "previous_filename" in item:
            names.append(item["previous_filename"])
        for name in names:
            if not isinstance(name, str) or not name:
                raise ValueError("Incomplete changed-file paths")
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
        holds, expiry = independent_holds(meta, comments, repository, pr, head, base, deadline=api.deadline)
        return reviews, app_checks(checks), holds + human_holds(reviews, head), expiry

    # Finish slow coverage reads first. Two samples detect movement but
    # cannot lock GitHub. The consumer must discard evidence on any change.
    first = evidence()
    second = evidence()
    current = live_pr()
    if (first != second or meta["user"]["id"] != current["user"]["id"]
            or any(meta.get(k) != current.get(k) for k in ("body", "commits", "changed_files"))):
        raise ValueError("Review, scope or coverage changed during validation")
    reviews, checks, holds, expiry = second
    native, reason = native_decision(reviews, checks, head, pr, repository, head_ref, base, base_ref)
    code = native
    if holds:
        code, reason = 1, "Outstanding independent review hold"
    elif native != 1 and (protected or oversized):
        code = 78
        reason = ("Protected controls require separate owner review" if protected
                  else "Cannot verify authorship above GitHub's 250-commit limit")
    result = dict(repository=repository, pr=pr, base=base, head=head,
                  base_ref=base_ref, head_ref=head_ref, native_code_approved=native == 0,
                  evidence_verified=code == 0, independent_holds=holds, decision_expiry=expiry,
                  reason=reason, protected_changes=sorted(protected),
                  scope_sha256=hashlib.sha256((meta.get("body") or "").encode("utf-8")).hexdigest(),
                  authority="Native evidence only. Owner must verify Low risk, policy, CI and scope.")
    if native == 0:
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
    expiry = result["decision_expiry"]
    limit = datetime.fromisoformat(expiry.replace("Z", "+00:00")).timestamp() if expiry else None

    def expired():
        return time.monotonic() >= api.deadline or (limit is not None and time.time() >= limit)

    encoded = json.dumps(result, sort_keys=True)
    if expired():
        result.update(evidence_verified=False, reason="Evidence expired before output")
        print(json.dumps(result, sort_keys=True), flush=True)
        return 1
    print(encoded, flush=True)
    # stdout can block. A successful JSON payload is unusable without exit 0.
    if expired():
        print("Evidence expired during output. Discard the result.", file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"evidence_verified": False, "error": type(exc).__name__,
                          "reason": "Approval lookup failed or evidence changed"}))
        raise SystemExit(1) from exc
