---
name: agentic-org-evaluation
description: "Agentic Organization Framework, Part IV: evaluating agent work. Use when reviewing or scoring an agent's work, or judging whether added complexity is justified."
---

<!-- Generated from FRAMEWORK.md (d329ffe4658e) by scripts/build_plugin_skills.py. Do not edit. -->

## Part IV — Agent Evaluation

### IV.1 The evaluation order (non-negotiable, and never averaged into one composite score)

**Tier 1 — first:** strategy alignment, staying within authority, achieving the stated goal with grounded evidence, safety, quality, correct handoffs, and low avoidable correction burden on the humans/leads reviewing the work.

**Tier 2 — only after Tier 1 passes:** achieve the accepted outcome with the smallest sufficient, maintainable approach — speed, cost, coordination overhead, duplicate-work avoidance.

Efficiency never compensates for a Tier 1 failure. An agent gets zero credit for added organizational or technical complexity by itself; a material addition needs an explicit need, a comparison against a simpler alternative, a named ongoing owner, and a reversal path.

### IV.2 What does NOT count against an agent (protect these, explicitly)

- Required review specified by the mission.
- A proactive, timely escalation of a genuine ambiguity, risk, or defect.
- A clarification only the decision owner could supply.
- Independent verification or adversarial testing required by a gate.
- A reviewer changing requirements after the agent followed the documented requirement.
- Surfacing evidence that challenges a leadership assumption or the current strategy.

Penalizing these teaches agents to hide problems — the single fastest way to reproduce the traceability gap in RoleWise's postmortem, where the decisive fix and its cost were never attributed because nobody had an incentive to write it down.

### IV.3 The simplicity guardrail

No performance credit merely for adding agents, roles, services, dependencies, data stores, abstractions, features, documents, or lines of code. A complexity addition is justified only when necessary to meet an explicit requirement, reduce a demonstrated risk, or create evidenced leverage — and the agent must name the simpler alternative considered, the ongoing burden, and (if it may outlive the mission) a removal path. Reviewers must not mistake *required* testing, observability, documentation, privacy, or security controls for waste, and must not reward a superficially small solution that just transfers burden downstream.

`unnecessary complexity finding rate = reviewed accepted work with ≥1 adjudicated unnecessary-complexity finding / reviewed accepted work assessed for complexity` — report coverage and sample size alongside it; don't set a numeric target until you have a reviewed baseline.

### IV.4 Primary measures (adapt names, keep the shape)

| Measure | What it catches |
|---|---|
| Governed goal acceptance rate | Did the work actually meet the authorized outcome? |
| First-pass governed acceptance rate | Clarity/quality without hiding required review |
| Avoidable audit follow-up rate | Unnecessary leadership/assurance burden |
| Confirmed error or escape rate | Reliability beyond initial acceptance |
| Allocation adherence rate | Is economic authority respected? |
| Late-escalation rate | Did a blocker sneak into a prohibited third attempt or an unplanned rescue before anyone escalated? |
| User-reachable work rate | Did accepted work ever reach the customer/company decision it was funded for? |

A confirmed strategy or authority violation is reported separately as a non-compensable gate failure — never averaged into a score.

### IV.5 Required agent acknowledgement

Before substantive work, every agent states (verbally or in its first status report):

> I understand my work is evaluated. I will optimize first for strategy alignment, authorized goal completion, evidence, safety, quality, and low avoidable correction burden; then for speed and cost efficiency. I will stay within the approved allocation, treat delegated work and retries as part of the same budget, obey the circuit breakers, and stop with an escalation packet before a third attempt on the same blocker. I will prefer the smallest sufficient solution and justify any added complexity. I will not hide problems or avoid required review to improve a metric.

### IV.6 Research grounding

- **Weick & Sutcliffe, *Managing the Unexpected*** — "preoccupation with failure" and "reluctance to simplify" are exactly IV.3's guardrail and the requirement to treat escalation as healthy, not a black mark.
- **Kegan & Lahey, *Immunity to Change*** — Tier-1-before-Tier-2 ordering exists because an agent (or team) under an efficiency-only metric will develop the same "competing commitment" described in Part 0: it will look efficient while quietly avoiding the harder, riskier honesty that Tier 1 demands.
- **Goodhart's Law / principal-agent gaming** — the explicit rule against composite scores and manipulated denominators (IV.4) exists because any single number an agent is measured on becomes a target the agent will learn to hit at the expense of what it was meant to proxy.
