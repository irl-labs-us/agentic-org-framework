# Optional read-only CodeRabbit verification

The preview prepares two files in memory, a repository-specific identity policy and a Python verifier. Run `python3 -I scripts/preview_coderabbit.py --config PATH` in the framework checkout to print their SHA-256 digests. It does not install files, post reviews, change statuses or alter existing checks. Review any differences. Validate the full project configuration separately.

## Scope of the diagnostic

Only compare future single-human PRs that the owner has confirmed carry no inherited
review history. Require `observed.clean_start` to be true. A reopened, copied or
replacement PR with inherited work remains subject to its original objections.
Governed and in-flight cases stay on their existing review path. A
`governed_mode` hold is an explicit exclusion, including after reconciliation.
No Markdown marker can be removed to qualify for this pilot.

## Before trusting a policy

- Require a [maximum merge risk of Low](https://docs.coderabbit.ai/pr-reviews/approval-risk-limits). Only Minimal or Low qualifies. Check the effective policy, inherited settings and matching overrides. Reject a wider limit, an exception, missing evidence, a partial review or a skipped review. Verify coverage of excluded and security-sensitive paths separately.
- On GitHub Cloud, use configuration from the default branch and disable configuration changes from trusted PRs. Verify that [author approval commands](https://docs.coderabbit.ai/pr-reviews/automatic-approvals) are disabled (`allow_author_approval: false`) and skipped reviews cannot approve. Confirm a complete review of the exact head and its assessed risk. A bot identity alone cannot establish independence or the effective risk limit.
- The owner must independently review the verifier, policy, provider settings and exact trusted revision on each base. Control changes, including renames, require separate review. Review all provider configuration sources, including inherited ones. A proposed control cannot authorize its own installation. Keep existing required checks and release protections until the owner separately approves any migration.
- A repository with walkthroughs only cannot satisfy this requirement. Do not substitute a status, a local agent opinion, a comment or a different reviewer. Any new provider requires owner approval and equivalent risk and independence evidence.

## Compare without granting authority

The optional adapter is diagnostic. The framework source contains the separate [comparison tool](../../scripts/review_policy.py). Run both from an independently inspected, isolated framework checkout with Python 3.12, never from candidate code with credentials. The collector uses the two preview files and GitHub GET requests. The comparison tool stays in the framework checkout and does not require installing the governed checker in a single-human project.

1. Before comparing, independently inventory open decisions, including human change requests, comments, legacy records, expiry, reviewer identity, scope and affected paths. Preserve that inventory outside the candidate. A missing or edited hold stays open until the original reviewer withdraws it or the owner explicitly reconciles its history. An unavailable history or ambiguous decision requires a hold.
2. From a trusted base, render the policy for the intended repository. Confirm its identity and permissions separately. Run the collector with a read-only GitHub identity and independently verified branch names and commits. Use fresh private temporary files for each invocation. Capture the actual exit code and wait for completion.

```sh
code=0
python3 -I templates/coderabbit/verify_review_attestation.py \
  --trust "$POLICY" --repository "$REPO" --pr "$PR" --base "$BASE" --head "$HEAD" \
  --base-ref "$BASE_BRANCH" --head-ref "$HEAD_BRANCH" > "$OBSERVATION" || code=$?
printf 'Collector exit %s\n' "$code"
```

3. Compare the independent inventory with the result. Exit 0 means the pinned bot and App furnished matching native evidence. Exit 78 means pending, protected or unavailable. Exit 1 or malformed output stops the comparison. The only optional absence is a routine change with no requested assessment, no matching App check, no native review and no holds. The adapter always reports `evidence_verified: false`. A native approval can coexist with a hold. No exit status from these tools grants approval.
4. Run the comparison in the same trusted framework checkout. Supply the trusted full adopter configuration, not a candidate replacement. Confirm the inventory schema below against independent sources before using the output.

```sh
python3 -I scripts/review_policy.py --config "$CONFIG" \
  --inventory "$INVENTORY" --observation "$OBSERVATION"
```

Exit 0 means consistent inputs, 78 lists unmet conditions and 1 indicates invalid inputs. Every report sets `authorization` to false. Both files are unsigned diagnostics. Neither can establish trust or replace direct examination of current evidence. Discard them after five minutes at most, earlier at any applicable expiry or change. Recheck immediately before the owner acts. GitHub reads are sequential.

### Comparison contract

Use a JSON object with schema `review-inventory/v1`. The collector returns `review-evidence/v1` with provider `coderabbit`. Adapters must authenticate the native reviewer and matching check, verify the complete revision, preserve negative evidence, and distinguish absent, unavailable and approved. The comparator recognizes only the reviewed provider. Adding a provider requires explicit owner review of the mapping, identity, permissions and equivalent risk assessment.

| Inventory fields | Source and meaning |
|---|---|
| repository, pr, base, head, base_ref, head_ref | Independent GitHub repository slug, integer PR number, full commit IDs and exact branch names |
| policy | Trusted configuration digest from `python3 -I scripts/framework_config.py --repo "$ADOPTER"` |
| scope_sha256, changed_paths, changed_lines | SHA-256 of the exact UTF-8 PR body, sorted unique names including both sides of renames, additions plus deletions |
| tier | Reviewer-classified routine, product, high or controls. Classification uses actual behavior. Paths and size can raise the minimum. Treat uncertainty as pending. |
| legacy | Only `clear` passes after checking previous holds and the existing decision. Keep unresolved, missing or conflicting histories on hold. |
| risk, review_id, check_id | Owner-observed current provider assessment and corresponding native IDs. Require Low or Minimal. Use null risk and omit IDs only for optional absence. Never infer risk from a check, text fragment or confidence score. |
| collector_exit, expires_at | Actual integer exit code and earliest applicable expiry as integer Unix seconds. Use a short comparison window even for records without an expiry. |
| observed | Object of independently confirmed booleans. Missing, false or uncertain required facts hold. |

Always check `checks`, `scope_reviewed` and `holds_reconciled`. Governed installations retain their separate covenant and are excluded from comparison. For reviewed changes confirm `product_tests`, `independent_ai_review`, `provider_policy` and `full_coverage`. High risk adds `independent_design` and `independent_testing`. Controls add `owner_controls`. Protected files still stop the adapter for separate handling. A release from the integration branch adds `staging_verified` and `owner_release`. Existing stronger gates continue to apply.

### Legacy handling and rollback

The comparison flags possible legacy records even in examples. It cannot infer a withdrawal from their text or detect a deletion that predates the first read. Keep previous objections in the independent inventory. The governed covenant remains a separate mandatory check. In its PR body reserve Decision and Reviewed head SHA bullet fields for the review section and fence examples elsewhere. Put prose evidence outside fences. Conflicts must be investigated before migration.

If readers disagree or the comparison is unavailable, disable the optional comparison and preserve the established checks and unresolved holds. Restore matched trusted tools together. Earlier previews included workflows, projected approvals and different CLI contracts. Never mix callers. Adoption, trust changes, a provider switch and every merge require separate owner decisions.
