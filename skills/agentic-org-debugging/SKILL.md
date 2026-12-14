---
name: agentic-org-debugging
description: "Agentic Organization Framework, Part V: debugging and escalation. Use when blocked, triaging an incident, after a second failed attempt on the same blocker, or writing an escalation packet or debug case."
---

<!-- Generated from FRAMEWORK.md (eee28714e126) by scripts/build_plugin_skills.py. Do not edit. -->

## Part V — Debugging & Escalation Protocol

### V.1 Choose the lightest path

**Quick consultation** — bounded question, no file/scope overlap, no release or user-control risk; record the answer inline.
**Structured debug case** — affects users/downstream agents, has competing hypotheses, crosses owners, may block release, needs independent verification, or risks conflicting edits. Open with a sequential case ID and a template (Appendix C).

### V.2 Severity (describes user impact; record confidence about evidence strength separately)

| Severity | Definition | Response |
|---|---|---|
| Critical | Active exploitation, cross-user exposure, irreversible data loss, widespread unsafe behavior | Block the affected release, escalate immediately |
| High | Breaks explicit user control, corrupts a trusted source of truth, sends materially wrong context downstream | Block the affected feature/release until Assurance's gate passes |
| Medium | Material degradation, safe workaround exists, no corrupted/unauthorized state | Product and Assurance decide release scope |
| Low | Localized, minor impact, reliable workaround | Normal prioritization |

### V.3 Roles

- **Driver** — owns the question, bounds consultations, reconciles evidence, delivers the handoff.
- **Writer** — the only agent allowed to edit the named files/areas. May be the same as the driver.
- **Consultant** — investigates a bounded question; read-only by default; advice is not implementation authority.
- **Reviewer** — independently verifies the proposed resolution; cannot approve their own unreviewed implementation; if they previously consulted, verification must be a fresh, gate-defined check, not reliance on their own prior advice.
- **Strategy & Portfolio Lead** — arbitrates ownership, sequencing, scope, and whether an implication is operational or a strategy amendment.
- **Assurance/QA** — may block release for a demonstrated safety/security/privacy/user-control/quality failure; does not thereby gain unlimited remediation authority.

### V.4 Single-writer rule

Each case names exactly one writer and the exact scope they own; everyone else is read-only unless the driver explicitly transfers writer authority (recorded: new writer, scope, time, reason). If an unregistered or conflicting edit surfaces, stop, preserve both findings, notify the driver and Strategy Lead, and resolve ownership before continuing. Never discard another agent's work to resolve a conflict.

### V.5 The two-attempt stop rule (restated from II.3, the load-bearing rule of this whole framework)

Before each attempt: record the hypothesis, predicted evidence, exact writer scope, and the test/gate that would confirm or falsify it. A retry that changes syntax/parameters/prompts without changing the causal hypothesis is *the same attempt*. After the second failed attempt: stop all remediation, preserve the branch and failing evidence, set status to `blocked`/`needs_coordination`, and produce the escalation packet (Appendix B). No QA failure or unmet acceptance criterion, by itself, grants a third attempt or more budget. A human, new agent, or external model may investigate only after explicit accountable-owner + Strategy Lead authorization — and that intervention and its cost must be attributed and preserved, not lost, which is the specific traceability gap the postmortem flagged.

### V.6 Evidence and privacy

Prefer synthetic data, fixtures, redacted logs, code references, reproducible state transitions. Record provenance and confidence; distinguish observed behavior from inference. Never copy private user content, secrets, tokens, or raw production data into coordination records. Do not touch production state under a debug case unless a separate mission explicitly authorizes it.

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

## Appendix B — Escalation Packet (required after a second failed attempt)

- Failing gate or blocker, stated precisely
- Hypotheses tried, in order, and why each was rejected
- Commands/tests run and their outputs
- Files or state changed
- Spend consumed across every agent/evaluator/retry
- Remaining options, ranked, including disabling or narrowing
- The smallest safe handoff a new owner could pick up from

## Appendix C — Debug Case Template (condensed)

```markdown
Case ID / Severity / Confidence / Driver / Writer (exact scope) / Reviewer
Bounded question / Evidence supplied / Requested mode / Files that must not be edited / Urgency

## Attempt ledger
| Attempt | Hypothesis | Predicted evidence | Test/gate | Result |

## Resolution
Verified resolution / assigned remediation plan / unresolved blocker
Decision, verification evidence, downstream impact, unresolved risk, strategy status
```
