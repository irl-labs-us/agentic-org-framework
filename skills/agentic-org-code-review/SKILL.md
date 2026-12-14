---
name: agentic-org-code-review
description: "Independently review implementation evidence, diagnose recurring findings and capture prevention lessons."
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

### V.9 Independent review and learning

Before implementation, challenge high-risk designs using V.7. Before release, have the applicable reviewer trace the actual change against its promised outcome, try a counterexample and inspect test assertions. Record the reviewed revision, evidence, limits and decision through the existing review process. A design review cannot approve a later implementation.

Group findings by failed behavior and causal mechanism. When a symptom recurs, revisit all readers and writers before another patch. Carry the same attempt history across files, reviewers, branches and PRs. Under V.5, stop after two failed materially distinct approaches and escalate before a third. A new symptom does not reset the count. Separate unrelated scope from evidence corrections. Preserve every finding and its disposition even when one fix covers several.

Keep durable decisions and regression tests in source. Put changing run results in revision-linked CI artifacts or PR evidence unless repository policy requires a durable receipt. Batch known fixes before another review. Freeze the candidate for final checks. Distinguish incremental coverage, full review, unresolved findings and actual approval. Reverify affected checks and required approval after changes.

For a significant escape, add a short entry to existing decision records with the failed assumption, reproducer, affected paths, prevention, owner and revisit condition. Keep product cases local. Propose reusable lessons upstream with a synthetic example and verify installation before wider adoption. Never put private customer data in a shared lesson.

Compare similar changes by risk and scope before and after adoption. Track review rounds, repeat causes, late findings, escaped defects, rework time, time to acceptance and measured usage when available. Report missing values as unknown. Include failed and abandoned work. Do not reward hidden findings or skipped review. Expand only after prospective evidence shows less rework without weaker safety or quality. A historical replay alone cannot establish improvement.
