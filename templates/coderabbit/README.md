# Optional read-only CodeRabbit verification

The preview prepares two files in memory, a repository-specific identity policy and a Python verifier. Run `python3 -I scripts/preview_coderabbit.py --config PATH` in the framework checkout to print their SHA-256 digests. It does not install files, post reviews, change statuses or alter existing checks. Review any differences. Validate the full project configuration separately.

## Before trusting a policy

- Require a [maximum merge risk of Low](https://docs.coderabbit.ai/pr-reviews/approval-risk-limits). Only Minimal or Low qualifies. Check the effective policy, inherited settings and matching overrides. Reject a wider limit, an exception, missing evidence, a partial review or a skipped review. Verify coverage of excluded and security-sensitive paths separately.
- On GitHub Cloud, use configuration from the default branch and disable configuration changes from trusted PRs. Verify that [author approval commands](https://docs.coderabbit.ai/pr-reviews/automatic-approvals) are disabled (`allow_author_approval: false`) and skipped reviews cannot approve. Confirm a complete review of the exact head and its assessed risk. A bot identity alone cannot establish independence or the effective risk limit.
- The owner must independently review the verifier, policy, provider settings and exact trusted revision on each base. Control changes, including renames, require separate review. Review all provider configuration sources, including inherited ones. A proposed control cannot authorize its own installation. Keep existing required checks and release protections until the owner separately approves any migration.
- A repository with walkthroughs only cannot satisfy this requirement. Do not substitute a status, a local agent opinion, a comment or a different reviewer. Any new provider requires owner approval and equivalent risk and independence evidence.

## Owner decision

Immediately before deciding, compare the live repository, PR number, branch names and full base and head commits against the independently reviewed scope. Use a clean, owner-trusted checkout of the current base with Python 3.12 and a GitHub CLI identity with read access to the repository, PRs, comments and checks. Run only trusted code. Supply the reviewed values below. The command issues GitHub GET requests only.

```sh
python3 -I scripts/verify_review_attestation.py \
  --trust .github/review-attestation-trust.json \
  --repository "$REPO" --pr "$PR" --base "$BASE" --head "$HEAD" \
  --base-ref "$BASE_BRANCH" --head-ref "$HEAD_BRANCH"
```

Wait for the process to finish. Require **both** exit 0 and `evidence_verified: true` in the returned JSON. Compare the PR, branch names, commits, scope digest, native review ID, App check ID and any expiry with the evidence under consideration. A nonzero exit invalidates even a positive payload. Exit 78 means insufficient evidence or protected changes. Any other failure also stops the decision. Never cache a successful result. A PR above GitHub's 250-commit enumeration limit requires smaller independently reviewable changes.

The verifier checks a native approval by the pinned CodeRabbit bot and a successful matching App check for the PR and revision. It also checks human change requests and structured holds in the PR body and authorized review records. Separately confirm the provider's effective Low limit and current assessment, outstanding discussions, required CI and any human veto. Governed projects retain their existing covenant and scope checks. Single-human projects need no extra publisher, lease or manifest.

If a reviewer requests changes and approves within the same second, keep the hold. [GitHub can create a pending review before submission](https://docs.github.com/en/rest/pulls/reviews#create-a-review-for-a-pull-request). A larger review ID alone cannot establish submission order. Obtain a clearly later approval from the same reviewer on the current head.

GitHub reads are sequential. No read-only command locks a PR. Discard evidence on any change or expiry, including a retarget to a branch at the same commit, a new veto or a withdrawn approval. Recheck immediately before acting. The owner alone decides whether to merge. A staging decision never transfers to a production release.

## Migration and rollback

Earlier previews included workflows, projected Markdown approvals and a separate revalidator. This preview supplies none of those. Never run a legacy caller against the new CLI. Inventory callers, tests, doctor checks and branch requirements before migration. Evaluate the new reader alongside existing protections without granting authority. If compatibility or evidence is unclear, hold release, preserve the last trusted installation and obtain independent review before adopting or restoring a matched policy and reader.
