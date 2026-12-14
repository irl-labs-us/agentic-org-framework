<!--
REQUIRED FOR GIT GOVERNANCE:
- This is the feature-PR template. For persistent integration -> release PRs, use
  scripts/create_release_pr.py; do not open an empty release PR manually.
- Keep every ## heading in this template exactly as written.
- Do not replace this template with an abbreviated --body or --fill body.
- Multi-human mode: complete the Git-work lease ID and exact
  numeric live-ledger `LEASE GRANTED` comment link (`#issuecomment-<digits>`)
  inside the "## Git-work lease" section, not only in "## Branch integration".
- List the exact current diff, one backticked path per line, under
  "## Changed-file manifest".
- List the approved path boundary separately under "## Authorized scope".
- Bind the structured review record to the exact current head SHA. The checker
  validates the record's shape and binding; it cannot validate whether the
  reviewer or evidence is truthful or sufficient.
The workflow parses these sections mechanically and fails closed when they are
missing, renamed, misplaced, or inconsistent with the current PR head.
-->

## Outcome

<!-- State the requester-owned outcome, not merely the files changed. -->

<!-- evidence-gate:start -->
## Evidence gate

<!-- Name the gate in docs/operations/NOW.md that this work serves. Work outside the current gate needs an override approved by the principal; fill all three override lines. -->
- Serves gate:
- Override reason:
- Override approved by:
- Override date:

<!-- evidence-gate:end -->

## Coordination and scope

- Mission or case:
- Accountable owner:
- Writer scope:
- Independent reviewer:
- Expected overlapping files and owning writer:

## Branch integration

- Git-work lease ID:
- Live-ledger lease grant: https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>#issuecomment-
- Unique branch / isolated worktree:
- Target branch / fetched tracking ref:
- Exact target base SHA:
- Predecessor PR or branch: None — stacked PRs are prohibited
- Publication shape: Independent
- Current reviewed commit SHA:
- Merge Steward on duty:
- Risk class / review evidence: Ordinary / High-risk — GitHub approval temporarily not required; name independent specialist/evaluator evidence for high-risk work

- [ ] I fetched the target remote immediately before this update.
- [ ] `scripts/check_pr_readiness.py --target-ref <remote/branch> --recorded-base <full-sha>` passes.
- [ ] This work is independent. If it once depended on another PR, I waited for that PR to merge and recreated this branch from the current target.
- [ ] The local branch name does not diverge from an existing fetched remote branch of the same name.
- [ ] The PR contains no undeclared file overlap or unrelated worktree changes.
- [ ] This branch is single-use and has not been used for another pull request.
- [ ] The Merge Steward has opened the live-ledger link and verified that the separate `LEASE GRANTED` comment matches this branch, target/base SHA, expiry, writer scope, and steward.
- [ ] I understand that only the Merge Steward may mark this PR ready for merge or merge it.
- [ ] The Merge Steward decision will be recorded against the final current head after required checks and evidence complete.
- [ ] Immediately before merge, the steward will fetch the target again, verify its tip exactly equals the recorded base SHA, rerun readiness, and record the target SHA/time in the live-ledger issue.

## Git-work lease

- Git-work lease ID: GIT-YYYY-NNN
- Live-ledger grant link: https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>#issuecomment-<digits>
- Registry snapshot row / link, if already refreshed:
- Lease expiry:
- Closeout owner and disposition:

## Changed-file manifest

<!-- List every path in the current base..head diff exactly once as: - `path/to/file` -->

## Authorized scope

<!-- Use exact paths or a directory prefix ending in /**. Bare ** is prohibited. -->
- Scope reference:
- Approved path: `path/to/file`

## Risk and review evidence

- Risk class: ordinary
- Reviewer:
- Reviewer independence: not-required
- Decision: approve
- Reviewed head SHA:
- Policy/config version: <!-- Run python3 scripts/framework_config.py --repo . against the trusted base policy -->
- Evidence references:
- Decision timestamp:
- Decision expiry: None

## Evidence

<!-- Apply docs/coordination/ENGINEERING.md (framework source V.7–V.9). Link proof of the outcome, applicable failure and recovery cases, and remaining limits. For high risk distinguish design review from implementation approval. -->

- Tests and checks:
- Limitations or open gates:
- Deployment/production authority: None unless separately recorded
