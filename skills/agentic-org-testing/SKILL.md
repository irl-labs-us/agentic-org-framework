---
name: agentic-org-testing
description: "Select acceptance, regression, concurrency, recovery and upgrade tests based on failure modes."
---

<!-- Generated from FRAMEWORK.md (eee28714e126) by scripts/build_plugin_skills.py. Do not edit. -->

### V.7 Engineering design

Choose the lightest sufficient process before work. Existing policy determines risk and required approvals. These practices add engineering checks and never lower a gate. Prohibited work stays prohibited.

- **Routine** changes are localized, reversible and low risk. State the expected result and check it directly. A wording correction can use one sentence in the existing review.
- **Standard** changes affect behavior or cross a component boundary. Name the outcome, authoritative writer, affected readers, failure modes and a test that could disprove the design. Record this in the existing mission or PR. Trace the customer journey through save, reload and downstream use where applicable.
- **High-risk** changes follow the project’s risk rules. Before implementation an independent reviewer challenges the design, a counterexample and a safe rollback or disable path. Record the decision and unresolved risks. Require independent review of the implementation as well. Escalate unclear authority to the accountable owner.

For defects, establish what failed, the causal mechanism, why existing checks missed it and where else that mechanism applies. Distinguish observations from hypotheses. For features, identify what existing behavior must survive. Ask which revision a reader can trust, what a retry can repeat and who may overwrite or delete state. Prefer an existing authority over another copy. Give each shared edit one writer. Separate unrelated product, infrastructure and policy changes into cohesive reviews with explicit dependencies.

### V.8 Tests that challenge the design

Choose cases from the affected behavior. For a material defect, reproduce it safely before editing, then run the same case after the fix. Include a valid control and an example that must remain rejected. If direct reproduction is unsafe or unavailable, document the reason, use a safe substitute and keep unverified outcomes visible. For new behavior, define acceptance examples before coding.

| Exposure | Challenge | Required evidence |
|---|---|---|
| Stored state | Missing, corrupt and unavailable reads | Distinguish absence from uncertainty. No destructive fallback on uncertainty. |
| Concurrent edits | Reverse completion order and switch versions between reads | Preserve acknowledged actions and return one coherent revision or an explicit conflict. |
| Retries | Lose an acknowledgement and retry after a later user choice | No duplicate effects or reversal of that choice. |
| User authority | Supply a suggestion that conflicts with confirmed or withheld input | Only authorized evidence reaches downstream decisions. |
| Upgrade | Start with an independently seeded older install and owner edits | Preserve local controls, exercise rollback and require an unchanged second run. |

Use focused tests for local logic, integration tests across boundaries and a representative end-to-end journey for material workflows. Check failure, recovery and alternate paths. Use synthetic or redacted fixtures. Name skipped cases and remaining release checks. A suite count alone cannot demonstrate a specific outcome.
