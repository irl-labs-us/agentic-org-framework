#!/usr/bin/env python3
"""Refresh a feature PR after an agent push, then publish its independent review."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


def run(*args, **kwargs):
    return subprocess.run(args, text=True, check=True, capture_output=True, **kwargs).stdout


def replace_section(body, title, content):
    boundary = re.compile(r"^## " + re.escape(title) + r"[ \t]*\r?$", re.M | re.I)
    headings = list(boundary.finditer(body))
    if len(headings) > 1:
        raise ValueError(f"Ambiguous duplicate PR section: {title}")
    if not headings:
        return body.rstrip() + f"\n\n## {title}\n\n{content}\n"
    after = headings[0].end()
    following = re.search(r"^## ", body[after:], re.M)
    end = after + following.start() if following else len(body)
    return body[:after] + "\n\n" + content + "\n\n" + body[end:]


def file_manifest(base, head):
    raw = run("git", "diff", "--name-only", "-z", base, head).split("\0")[:-1]
    if not raw or any(any(c in name for c in "\n\r`") for name in raw):
        raise ValueError("The PR must have a diff representable by the governance manifest")
    # The covenant parses Git's display names, including quoted Unicode paths.
    names = run("git", "-c", "core.quotePath=true", "diff", "--name-only", base, head).splitlines()
    return "\n".join(f"- `{name}`" for name in sorted(names)), len(names)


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
                              "state,isCrossRepository,headRefOid,baseRefOid,body"))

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
        shas = re.findall(r"^- Reviewed head SHA: ([0-9a-f]{40})$", fields, re.M)
        if shas != [args.head] or re.search(r"^#", fields, re.M):
            raise ValueError("Supply review fields for exactly the pushed head")
        if not re.search(r"^- Decision: (approve|block|needs-work)$", fields, re.M):
            raise ValueError("Supply the reviewer's actual decision")
        body = replace_section(body, "Risk and review evidence", fields)
    if live() != pr:
        raise ValueError("PR changed during preparation; retry from the latest state")
    if body != pr["body"]:
        run("gh", "pr", "edit", str(args.pr), "--repo", repo, "--body-file", "-", input=body)
    current = live()
    if current["headRefOid"] != args.head or current["baseRefOid"] != base or current["body"].strip() != body.strip():
        raise ValueError("PR changed during publication; reconcile the live record")
    print(f"{repo}#{args.pr}: {count} files; base {base}; head {args.head}")
    print("Verify hosted checks." if args.review else "Dispatch an independent reviewer for this exact base and head now.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr.strip() or f"Command failed: {exc.cmd[0]}")
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
