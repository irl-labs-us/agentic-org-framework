---
name: agentic-org-debugging
description: "Agentic Organization Framework, Part V: debugging and escalation. Use when blocked, triaging an incident, after a second failed attempt on the same blocker, or writing an escalation packet or debug case."
---

<!-- Generated from FRAMEWORK.md (366125cd0c94) by scripts/build_plugin_skills.py. Do not edit. -->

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

Also apply §III.8. If a cause recurs, pause immediately for architectural reassessment. If findings persist after two correction rounds on the assignment, escalate before further corrections, even when individual blockers have attempts left.

### V.6 Evidence and privacy

Prefer synthetic data, fixtures, redacted logs, code references, reproducible state transitions. Record provenance and confidence; distinguish observed behavior from inference. Never copy private user content, secrets, tokens, or raw production data into coordination records. Do not touch production state under a debug case unless a separate mission explicitly authorizes it.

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
