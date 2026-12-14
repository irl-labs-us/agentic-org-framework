## Outcome

<!-- State the requester-owned outcome and the behavior that changed. -->

<!-- evidence-gate:start -->
## Evidence gate

<!-- Name the gate in docs/operations/NOW.md that this work serves. Work outside the current gate needs an override approved by the principal; fill all three override lines. -->
- Serves gate:
- Override reason:
- Override approved by:
- Override date:

<!-- evidence-gate:end -->

## Scope

- Included:
- Excluded:
- Risk level: ordinary / high

## Evidence

<!-- Apply docs/coordination/ENGINEERING.md (framework source V.7–V.9). Link proof of the outcome, applicable failure and recovery cases, and remaining limits. For high risk distinguish design review from implementation approval. -->

- Tests and checks:
- Independent review, when high risk:
- Known limitations or follow-up:
- Deployment or production authority: None unless separately recorded

## Integration

- Target branch: `__INTEGRATION_BRANCH__`
- Exact fetched target SHA:
- Current head SHA:
- [ ] `python3 scripts/check_pr_readiness.py --target-ref __REMOTE__/__INTEGRATION_BRANCH__ --recorded-base <full-sha>` passes.
- [ ] The branch contains no unrelated changes.
- [ ] High-risk findings are resolved or explicitly accepted by the accountable owner.
