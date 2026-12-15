#!/usr/bin/env python3
"""Verify the live covenant immediately before an owner decision.

Run the trusted base copy with its configuration, trust policy and checker.
Hosted status is advisory. Only exit 0 verifies this exact PR and revision.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote

sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_review_attestation as review
from check_git_governance import GovernanceError
from framework_config import load_framework_config

ERRORS=(GovernanceError,ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError)

def shared_head_prs(api,repository,head):
    endpoint = f"repos/{repository}/pulls?state=open"
    opened = review.pages(api, endpoint)
    # Offset pagination can silently drop row 101 when earlier rows close.
    # Re-read multi-page identity sets within the same client deadline.
    if len(opened) >= 100:
        def identity(rows):
            return [(pr["number"], pr["state"], pr["head"]["sha"]) for pr in rows]
        if identity(opened) != identity(review.pages(api, endpoint)):
            raise ValueError("Open PR census changed during pagination")
    review.unique(opened,"number")
    matches=[]
    for item in opened:
        if (type(item.get("number")) is not int or item["number"]<=0 or item.get("state")!="open"
                or not isinstance(item.get("head"),dict) or not re.fullmatch(r"[0-9a-f]{40}",item["head"].get("sha",""))):
            raise ValueError("Incomplete live PR enumeration")
        if item["head"]["sha"]==head:matches.append(item["number"])
    return sorted(matches)

def live_census(api,repository,head,observed):
    matches=shared_head_prs(api,repository,head)
    complete=True
    for number in sorted(set(observed)):
        anchor=api.get(f"repos/{repository}/pulls/{number}")
        if (anchor["number"]!=number or not review.same_repository(anchor["base"]["repo"]["full_name"], repository)
                or anchor["state"] not in {"open","closed"}
                or not re.fullmatch(r"[0-9a-f]{40}",anchor.get("head",{}).get("sha",""))):
            raise ValueError("Invalid observed PR anchor")
        live=anchor["state"]=="open" and anchor["head"]["sha"]==head
        if not live:
            matches=[item for item in matches if item!=number]
        elif number not in matches:
            complete=False
    return matches,complete

def prior_pr_count(api, args, meta):
    """Only feature branches are single-use. Never page a persistent release source."""
    configured = load_framework_config(path=args.config, required=True).repository
    if not review.same_repository(configured.slug, args.repository):
        raise ValueError("Framework repository does not match the live repository")
    if (meta["head"]["ref"] == configured.integration_branch and
            meta["base"]["ref"] == configured.release_branch):
        return 0
    owner = args.repository.split("/")[0]
    source = quote(owner + ":" + meta["head"]["ref"], safe="")
    history = review.pages(api, f"repos/{args.repository}/pulls?state=all&head={source}")
    review.unique(history, "number")
    if not any(item["number"] == args.pr for item in history):
        raise ValueError("Current PR missing from branch history")
    return len(history) - 1


def revalidate(api,args,*,run=subprocess.run,final_api_factory=None,clock=None,deadline=None):
    clock=clock or review.time.monotonic
    deadline=deadline if deadline is not None else getattr(args,"worker_deadline",None)
    deadline=deadline if deadline is not None else clock()+240
    # Never let a caller extend the one worker allocation.
    deadline=min(deadline,clock()+240)
    def budget(maximum,reserve=0):
        remaining=deadline-clock()-reserve
        if remaining<=0:raise subprocess.TimeoutExpired("covenant worker deadline",240)
        return min(maximum,remaining)
    def hold(reason,matches):
        args.outcomes.update(publication_hold=reason,shared_head_prs=matches)
        return 79
    args.outcomes={"attestation_rc":None,"checker_rc":None}
    trust=json.loads(args.trust.read_text())
    observed=getattr(args,"observed_prs",[])
    if not isinstance(observed,list) or any(type(number) is not int or number<=0 for number in observed):raise ValueError("Invalid observed PR anchors")
    failure=None;initial_proof=False;code=1;result={};meta=None;checked=None
    try:
        allowance=budget(75,reserve=75)
        if isinstance(api,review.GitHub):api.deadline=min(api.deadline,clock()+allowance)
        initial,complete=live_census(api,args.repository,args.head,observed)
        if not complete:return hold("Observed OPEN anchor omitted from initial census",initial)
        if args.pr not in initial:raise ValueError("Observed candidate absent from initial census")
        initial_proof=True
        if len(initial)>1:return hold("Multiple open PRs share this SHA",initial)
        code,result=review.guard(api,trust,args.repository,args.pr,args.head,args.base)
        args.outcomes.update(initial_attestation_rc=code)
        meta=api.get(f"repos/{args.repository}/pulls/{args.pr}")
        review.bind_pr(meta,args.repository,args.pr,args.head,args.base,trust["base_branches"])
        with tempfile.TemporaryDirectory(prefix="covenant-revalidation-") as temp:
            args.validation_body=Path(temp)/"body.md";args.framework_policy=args.config
            review.validation_body(api,args,result,code)
            prior = prior_pr_count(api, args, meta)
            command=[sys.executable,"-I",str(Path(__file__).with_name("check_git_governance.py")),
                     "--repo",args.repo,"--config",str(args.config),"--base-ref",meta["base"]["ref"],
                     "--head-ref",meta["head"]["ref"],"--base-sha",args.base,"--head-sha",args.head,
                     "--body-file",str(args.validation_body),"--prior-pr-count",str(prior)]
            checked=run(command,check=False,timeout=budget(75,reserve=75))
            args.outcomes["checker_rc"]=checked.returncode
    except ERRORS as exc:
        failure=exc;args.outcomes["error"]=type(exc).__name__
    # One reserved, bounded final client: the expired initial API client cannot
    # suppress a fresh ambiguity proof after a real checker timeout.
    final_end = min(deadline, clock() + 75)
    def final_client(maximum,reserve=0):
        phase_end=final_end-reserve
        allowance=min(maximum,phase_end-clock())
        if allowance<=0:raise subprocess.TimeoutExpired("final proof deadline",75)
        client=final_api_factory(allowance) if final_api_factory else api
        if isinstance(client,review.GitHub):client.deadline=min(client.deadline,phase_end)
        return client
    final_code=1;final_result={}
    if failure is None:
        try:
            # Finish potentially slow history pagination before sampling live
            # vetoes, approvals and head ownership. Even a timeout must leave
            # the separate census reserve intact.
            attestation=final_client(30,reserve=45)
            if prior_pr_count(attestation, args, meta) != prior:
                raise ValueError("Branch history changed after full covenant validation")
            final_code,final_result=review.guard(attestation,trust,args.repository,args.pr,args.head,args.base)
            if clock() >= final_end - 45:
                raise subprocess.TimeoutExpired("final attestation", 30)
            args.outcomes.update(attestation_rc=final_code,attestation_reason=final_result.get("reason"))
        except ERRORS as exc:
            failure=exc;args.outcomes["error"]=type(exc).__name__
    try:
        final = final_client(75)
        matches, complete = live_census(final, args.repository, args.head, observed)
        args.outcomes["shared_head_prs"]=matches
        if not complete:return hold("Observed OPEN anchor omitted from final census",matches)
        if len(matches)>1:return hold("Multiple open PRs share this SHA",matches)
        if args.pr not in matches or not initial_proof:
            return hold("Candidate census changed or is incomplete; fresh validation required",matches)
        # A commit status is shared across PRs. A failed proof must not
        # publish against a closed or replaced owner of this commit either.
        current = final.get(f"repos/{args.repository}/pulls/{args.pr}")
        if (current["state"] != "open" or type(current["number"]) is not int or current["number"] != args.pr
                or current["head"]["sha"] != args.head
                or not review.same_repository(current["base"]["repo"]["full_name"], args.repository)
                or not review.same_repository(current["head"]["repo"]["full_name"], args.repository)):
            return hold("Candidate no longer owns this commit", matches)
        if clock() >= final_end:
            raise subprocess.TimeoutExpired("final census", 75)
    except ERRORS as exc:
        args.outcomes["census_error"] = type(exc).__name__
        return hold("Final census incomplete; fresh validation required", [])
    review.bind_pr(current,args.repository,args.pr,args.head,args.base,trust["base_branches"])
    if failure is not None:return 1
    if any(current[side]["ref"]!=meta[side]["ref"] for side in ("base","head")):
        raise ValueError("Live branch ref names changed; rerun full covenant validation")
    if (final_result.get("scope_sha256")!=result.get("scope_sha256") or
            hashlib.sha256((current.get("body") or "").encode()).hexdigest()!=result.get("scope_sha256")):
        raise ValueError("Human scope changed during full covenant validation")
    # A fresh approval for the same head is not the proof projected into
    # the checked body. Preserve pending and revoked outcomes separately.
    if code == final_code == 0 and result != final_result:
        reason = "Native approval evidence changed during full covenant validation"
        args.outcomes.update(attestation_rc=1, attestation_reason=reason)
        raise ValueError(reason)
    # Never extend the proof used for the checker while revalidating it.
    deadlines = [review.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
                 for evidence in (result, final_result)
                 for stamp in (evidence.get("denial_deadline"), evidence.get("decision_expiry")) if stamp]
    args.outcomes["proof_deadline"] = min(deadlines, default=None)
    if deadlines and min(deadlines) <= review.time.time():
        args.outcomes.update(attestation_rc=1,attestation_reason="Independent denial deadline expired after final live API read")
        raise ValueError("Independent decision expired after final live API read")
    budget(75)
    if clock()>=final_end:raise subprocess.TimeoutExpired("final proof phase deadline",75)
    if checked is None or checked.returncode not in {0,78} or 1 in {code,final_code}:return 1
    return 78 if 78 in {code,final_code,checked.returncode} else 0

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("trust","config"):ap.add_argument("--"+name,type=Path,required=True)
    for name in ("repository","head","base","repo"):ap.add_argument("--"+name,required=True)
    ap.add_argument("--pr",type=int,required=True)
    ap.add_argument("--worker-deadline",type=float)
    ap.add_argument("--proof-output", type=Path)
    ap.add_argument("--observed-prs",type=json.loads,default=[])
    args=ap.parse_args();code=1;args.outcomes={"attestation_rc":None,"checker_rc":None}
    try:
        code=revalidate(review.GitHub(timeout=75),args,final_api_factory=lambda timeout:review.GitHub(timeout=timeout))
    except ERRORS as exc:
        args.outcomes["error"]=type(exc).__name__
        print("Full covenant revalidation failed closed",file=sys.stderr)
    verdict = dict(args.outcomes, overall_rc=code, repository=args.repository,
                   pr=args.pr, head=args.head, base=args.base,
                   authority="Live covenant only. Hosted status is advisory. Owner decides.")
    payload = json.dumps(verdict, sort_keys=True)
    if code in {0, 78}:
        deadline = args.outcomes["proof_deadline"]

        def expired():
            return ((deadline is not None and review.time.time() >= deadline)
                    or (args.worker_deadline is not None and review.time.monotonic() >= args.worker_deadline))

        # Encoding and flushing the worker output can both outlive the proof.
        # The output carries only the absolute deadline, never an approval.
        already_expired = expired()
        if args.proof_output and not already_expired:
            with args.proof_output.open("a") as output:
                output.write(f"proof_deadline={deadline if deadline is not None else 'none'}\n")
        if already_expired or expired():
            code = 1
            verdict.update(overall_rc=code, attestation_rc=code,
                           attestation_reason="Proof expired before covenant publication")
            payload = json.dumps(verdict, sort_keys=True)
    print(payload)
    return code

if __name__=="__main__":raise SystemExit(main())
