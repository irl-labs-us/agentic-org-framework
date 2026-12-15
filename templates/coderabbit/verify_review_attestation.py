#!/usr/bin/env python3
"""Read-only authenticated CodeRabbit approval guard; no body or status is approval.

Run immediately before the merge authority's merge decision. GitHub branch protection is a
separate administrative control; a CLI result or Actions status cannot enforce it.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager, nullcontext
from datetime import datetime
import sys
import tempfile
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
PROTECTED = (".coderabbit.yaml", ".coderabbit.yml", ".github/review-attestation-trust.json",
             ".agentic-org.json", "scripts/check_git_governance.py", "scripts/framework_config.py",
             "scripts/verify_review_attestation.py", "scripts/revalidate_covenant.py", ".github/workflows/ai-review-guard.yml",
             ".github/workflows/ai-review-events.yml", ".github/workflows/git-governance.yml",
             ".agentic-org-scaffold/")


# Match a literal path before its delimiters can start an HTML comment.
# Real comments consume all their contents, including apparent path rows.
_BODY_TOKEN = re.compile(
    r"(^[ \t]*-[ \t]+(?:Approved path:[ \t]+)?`[^`\r\n]+`)|<!--.*?(?:-->|\Z)",
    re.I | re.M | re.S,
)


def _visible_body(body: str) -> str:
    return _BODY_TOKEN.sub(lambda m: m[0] if m[1] else re.sub(r"[^\n]", " ", m[0]), body)


def replace_section(body, title, content):
    # Mask comments without changing offsets: select live headings, preserve
    # the original text outside the replaced section (including examples).
    # Preserve offsets and CRLF while making lone CR a heading boundary.
    body = re.sub(r"\r(?!\n)", "\n", body)
    visible = _visible_body(body)
    all_headings=list(re.finditer(r"^[^\S\r\n]*## (.*)$",visible,re.M))
    headings=[m for m in all_headings if m.group(1).strip().casefold()==title.strip().casefold()]
    if len(headings)>1:
        raise ValueError("Ambiguous duplicate PR section: " + title)
    if not headings:
        return body.rstrip()+f"\n\n## {title}\n\n{content}\n"
    after=headings[0].end()
    end=next((m.start() for m in all_headings if m.start()>headings[0].start()),len(body))
    for comment in _BODY_TOKEN.finditer(body):
        if comment[1]:
            continue
        if comment.start()<end<comment.end():end=comment.end()
    token=visible.index('## ',headings[0].start(),after)
    clean_heading=visible[token:after].rstrip()
    return body[:token]+clean_heading+"\n\n"+content+"\n\n"+body[end:]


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
                                text=True, capture_output=True, check=True, timeout=min(30, remaining))
        if len(result.stdout.encode()) > 4_000_000:
            raise ValueError("GitHub response exceeded its bound")
        return json.loads(result.stdout)


def pages(api, endpoint, key=None):
    result = []
    for page in range(1, 31):
        value = api.get(endpoint + ("&" if "?" in endpoint else "?") + f"per_page=100&page={page}")
        if key and (not isinstance(value, dict) or type(value.get("total_count")) is not int or value["total_count"] < 0):
            raise ValueError("Missing GitHub check-run total coverage")
        items = value.get(key) if key else value
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError("Incomplete GitHub pagination response")
        result.extend(items)
        if len(items) < 100:
            if key and type(value.get("total_count")) is int and len(result) != value["total_count"]:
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


def bind_pr(meta, repository, pr, head, base, base_branches):
    if (meta["base"]["ref"] not in base_branches or meta.get("number") != pr or meta.get("state") != "open" or meta["head"]["sha"] != head
            or meta["base"]["sha"] != base or not same_repository(meta["base"]["repo"]["full_name"], repository)
            or not same_repository(meta["head"]["repo"]["full_name"], repository) or meta["user"]["id"] == BOT_ID):
        raise ValueError("PR is closed, moved, cross-repository, or not independent of CodeRabbit")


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


def decision_view(reviews, checks):
    unique(reviews,"id"); unique(checks,"id")
    native = [(r.get("id"),r.get("state"),r.get("commit_id"),r.get("submitted_at"),r.get("html_url"),
               r.get("user",{}).get("id"),r.get("user",{}).get("login"),r.get("user",{}).get("type"))
              for r in reviews if isinstance(r.get("user"),dict) and r["user"].get("id") == BOT_ID]
    owned = [(c.get("id"),c.get("name"),c.get("head_sha"),c.get("status"),c.get("conclusion"),
              c.get("app",{}).get("id"),c.get("app",{}).get("slug"),
              json.dumps(c.get("pull_requests") or [],sort_keys=True))
             for c in checks if isinstance(c.get("app"),dict) and c["app"].get("id") == APP_ID]
    return sorted(native),sorted(owned)


def app_checks(checks):
    return [c for c in checks if isinstance(c.get("app"), dict) and c["app"].get("id") == APP_ID
            and c["app"].get("slug") == SLUG and c.get("name") == "CodeRabbit"]


def native_reviews(reviews):
    return [r for r in reviews if isinstance(r.get("user"), dict) and r["user"].get("id") == BOT_ID
            and r["user"].get("type") == "Bot" and r["user"].get("login") == LOGIN]


def native_decision(reviews, checks, head, pr, repository):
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
    if bound and not any(x.get("number") == pr and x.get("head", {}).get("sha") == head
                         for x in bound):
        raise ValueError("CodeRabbit App check is bound to another PR")
    expected_url = f"https://github.com/{repository}/pull/{pr}#pullrequestreview-{latest['id']}"
    # Only the owner and repository are case-insensitive.
    match = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/pull/" + str(pr)
                         + "#pullrequestreview-" + str(latest["id"]), latest.get("html_url") or "")
    if not match or not same_repository(match[1], repository):
        raise ValueError("Native review repository/PR binding is inconsistent")
    return 0, expected_url


def independent_holds(meta, comments, repository, pr, head, base, *, deadlines=None):
    """Human records can deny, never authenticate an approval or clear a hold."""
    sources = [("body",meta.get("body") or "",True)]
    for comment in comments:
        actor = comment.get("user") or {}
        if actor.get("id") != meta["user"]["id"] and comment.get("author_association") not in {"OWNER","MEMBER","COLLABORATOR"}:
            continue
        text = comment.get("body") or ""
        marker = "<!-- rolewise-governance-record:v1 -->\n"
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if not text.startswith(marker):
            continue
        payload=text[len(marker):]
        if not payload.lstrip().startswith("{"):
            continue
        try:
            record = json.loads(payload)
        except (ValueError,TypeError):
            continue
        if not isinstance(record,dict):
            continue
        if (not same_repository(record.get("repository"), repository)
                or record.get("pr") != pr or record.get("head") != head):
            continue
        # A same-PR/head authorized record cannot disappear merely because its
        # evidence payload is missing or has the wrong type. It is a partial hold.
        evidence = record.get("review_evidence")
        sources.append((str(comment.get("id")),evidence if isinstance(evidence,str) else "",record.get("base")==base))
    holds,expiries = [],[]
    for source,text,current_base in sources:
        # Match the covenant's visible sections, including literal paths.
        lines = _visible_body(text.replace("\r\n", "\n").replace("\r", "\n")).split("\n")
        if source == "body":
            matches = [i for i, line in enumerate(lines)
                       if line.strip().casefold() == "## risk and review evidence"]
            if len(matches) > 1:
                holds.append(source+": ambiguous independent review sections")
                continue
            if not matches:
                continue
            lines = lines[matches[0]+1:]
            lines = lines[:next((i for i, line in enumerate(lines)
                                if line.lstrip().startswith("## ")), len(lines))]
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
        if any(x.casefold() in {"block","needs-work"} for x in fields.get("decision",[])):
            holds.append(source+": independent review hold")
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
                if deadlines is not None:deadlines.append((stamp.timestamp(),value))
                # A base-only move cannot erase a same-head veto, but an old
                # positive record contributes no expiry/projection authority.
                if current_base:expiries.append((stamp.timestamp(),value))
            except ValueError:
                holds.append(source+": invalid expiry")
    return sorted(holds),min(expiries)[1] if expiries else None


def guard(api, policy, repository, pr, head, base):
    validate_policy(policy, repository)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) or pr <= 0:
        raise ValueError("Invalid repository or PR")
    if not all(re.fullmatch(r"[0-9a-f]{40}", x) for x in (head, base)):
        raise ValueError("Exact full base/head commits required")
    prefix = f"repos/{repository}"
    route = f"{prefix}/pulls/{pr}"
    meta = api.get(route)
    bind_pr(meta, repository, pr, head, base, policy["base_branches"])
    files = pages(api, route + "/files")
    unique(files,"filename")
    if any(not isinstance(f["filename"],str) or not f["filename"] or (f.get("previous_filename") is not None and not isinstance(f["previous_filename"],str)) for f in files):
        raise ValueError("Incomplete changed-file paths")
    if type(meta.get("changed_files")) is not int or len(files) != meta["changed_files"]:
        raise ValueError("Changed-file coverage is incomplete")
    if type(meta.get("commits")) is not int or meta["commits"] < 1:
        raise ValueError("Invalid candidate commit count")
    # GitHub's PR commits endpoint stops at 250. Never infer authorship from
    # a truncated list. Still read holds, revocations and protected paths.
    oversized = meta["commits"] > 250
    if not oversized:
        commits = pages(api, route + "/commits")
        unique(commits,"sha")
        if any(not isinstance(c["sha"],str) or not re.fullmatch(r"[0-9a-f]{40}",c["sha"]) for c in commits):
            raise ValueError("Incomplete candidate commit identities")
        if len(commits) != meta["commits"] or not any(c.get("sha") == head for c in commits):
            raise ValueError("Candidate commit coverage is incomplete")
        if any((c.get(field) or {}).get("id") == BOT_ID for c in commits for field in ("author", "committer")):
            raise ValueError("CodeRabbit cannot independently approve code it authored or committed")
    reviews = pages(api, route + "/reviews")
    check_route = f"{prefix}/commits/{head}/check-runs?filter=all"
    checks = pages(api, check_route, "check_runs")
    comment_route = f"{prefix}/issues/{pr}/comments"
    comments = pages(api,comment_route)
    # Re-read native decisions/checks, then the live PR, immediately before the
    # verdict. A static result still requires a fresh invocation before merge.
    current_reviews = pages(api, route + "/reviews")
    current_checks = pages(api, check_route, "check_runs")
    current_comments = pages(api,comment_route)
    current = api.get(route)
    bind_pr(current, repository, pr, head, base, policy["base_branches"])
    if decision_view(reviews,checks) != decision_view(current_reviews,current_checks) or meta.get("body") != current.get("body"):
        raise ValueError("Review, App check or human scope changed during validation; retry fresh")
    unique(current_reviews,"id")
    unique(current_checks,"id")
    unique(comments,"id");unique(current_comments,"id")
    deadlines=[];initial_deadlines=[]
    holds,expiry = independent_holds(current,current_comments,repository,pr,head,base,deadlines=deadlines)
    initial_holds=independent_holds(meta,comments,repository,pr,head,base,deadlines=initial_deadlines)
    if initial_holds != (holds,expiry) or sorted(initial_deadlines)!=sorted(deadlines):
        raise ValueError("Independent review hold changed during validation")
    native_code, native_reason = native_decision(current_reviews, current_checks, head, pr, repository)
    if type(current.get("commits")) is not int or current["commits"] != meta["commits"]:
        raise ValueError("Candidate commit count changed")
    if oversized and native_code != 1:
        native_code = 78
        native_reason = "PR exceeds GitHub's 250-commit limit; hold until full authorship coverage is possible"
    reason = native_reason
    code = 1 if holds else native_code
    if holds:reason = "Current-head independent hold or expiry remains unresolved"
    changed = sorted({name for file in files for name in (file.get("filename"), file.get("previous_filename"))
                      if name and any(name == path or (path.endswith("/") and name.startswith(path))
                                      for path in PROTECTED)})
    result = dict(repository=repository, pr=pr, base=base, head=head,
                  native_code_approved=native_code == 0, approved=code == 0 and not changed, independent_holds=holds, decision_expiry=expiry, denial_deadline=min(deadlines)[1] if deadlines else None, reason=reason, native_reason=native_reason, protected_changes=changed,
                  scope_sha256=hashlib.sha256((meta.get("body") or "").encode()).hexdigest(),
                  authority="Code approval only; the merge authority reviews human scope and merges; Actions status is advisory")
    if changed:
        result["reason"] = "Review controls changed; the merge authority must review and bootstrap trusted base policy"
        return (1 if code == 1 else 78), result
    if code == 0:
        latest = max(native_reviews(current_reviews), key=submission)
        result["check_id"] = max(c["id"] for c in app_checks(current_checks))
        result["review_submitted_at"] = latest["submitted_at"]
    return code, result


def proof_expired(result):
    deadlines = [datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
                 for stamp in (result.get("denial_deadline"), result.get("decision_expiry")) if stamp]
    return bool(deadlines) and min(deadlines) <= time.time()


@contextmanager
def staged_validation_body(api, args, result, code):
    meta = api.get(f"repos/{args.repository}/pulls/{args.pr}")
    trust = json.loads(args.trust.read_text())
    bind_pr(meta, args.repository, args.pr, args.head, args.base, trust["base_branches"])
    body = meta.get("body") or ""
    if hashlib.sha256(body.encode()).hexdigest() != result["scope_sha256"]:
        raise ValueError("Human PR body changed before covenant validation")
    # -I excludes sibling imports; explicitly add only this trusted script's directory.
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from framework_config import load_framework_config, policy_revision
    config = load_framework_config(path=args.framework_policy, required=True)
    # The original human manifest must reach the full checker unchanged. A
    # freshly derived list here would conceal omissions or malformed declarations.
    if code == 0:
        from check_git_governance import _field_lines, _one
        fields = _field_lines(body, "Risk and review evidence")
        risk = _one(fields, "Risk class", heading="Risk and review evidence").casefold()
        if risk not in {"ordinary","high"}:
            raise ValueError("Valid declared Risk class required")
        fields = (f"- Risk class: {risk}\n- Reviewer: {LOGIN}\n- Reviewer independence: independent\n"
                  f"- Decision: approve\n- Reviewed head SHA: {args.head}\n"
                  f"- Policy/config version: {policy_revision(config)}\n"
                  f"- Evidence references: {result['reason']}\n"
                  f"- Decision timestamp: {result['review_submitted_at']}\n")
        if result.get("decision_expiry"):
            fields += f"- Decision expiry: {result['decision_expiry']}\n"
        body = replace_section(body, "Risk and review evidence", fields)
    destination = Path(args.validation_body)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        staged = Path(scratch) / "body.md"
        staged.write_text(body)
        yield staged


def validation_body(api, args, result, code):
    # The covenant consumes its private copy directly. The CLI must also
    # finish encoding its verdict before it can publish a validation body.
    with staged_validation_body(api, args, result, code) as staged:
        if proof_expired(result):
            raise ValueError("Review proof expired during validation")
        staged.replace(args.validation_body)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trust", type=Path, required=True, help="Owner-reviewed policy; workflow loads it from trusted base")
    ap.add_argument("--repository", required=True)
    ap.add_argument("--pr", type=int, required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--base", required=True)
    ap.set_defaults(validation_body=None,framework_policy=None,repo=".")
    if Path(__file__).with_name("check_git_governance.py").is_file():
        ap.add_argument("--validation-body", type=Path, help="Governed installations only: preserve original manifest for full checker")
        ap.add_argument("--framework-policy", type=Path)
        ap.add_argument("--repo", default=".")
    args = ap.parse_args()
    api = GitHub()
    code, result = guard(api, json.loads(args.trust.read_text()), args.repository, args.pr, args.head, args.base)
    projection = nullcontext()
    if args.validation_body and code in {0, 78}:
        if not args.framework_policy:
            raise ValueError("Trusted framework policy required for temporary validation body")
        projection = staged_validation_body(api, args, result, code)
    with projection as staged:
        encoded = json.dumps(result, sort_keys=True)
        if code in {0, 78} and proof_expired(result):
            result.update(approved=False, reason="Independent decision expired before verdict publication")
            print(json.dumps(result, sort_keys=True))
            return 1
        # Keep both outputs adjacent to the last deadline check. Cleanup can
        # take time and must not intervene between the verdict and its body.
        if staged is not None:
            staged.replace(args.validation_body)
        print(encoded)
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        # Do not print credential-bearing subprocess stderr or environment.
        print(json.dumps({"approved": False, "error": type(exc).__name__,
                          "reason": "Approval lookup failed or changed; no approval verdict"}))
        raise SystemExit(1) from exc
