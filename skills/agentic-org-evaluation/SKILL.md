---
name: agentic-org-evaluation
description: "Agentic Organization Framework, Part IV: evaluating agent work. Use for all assessment reports and reassessments, reviewing agent work, or judging whether added complexity is justified."
---

<!-- Generated from FRAMEWORK.md (9e38df17a911) by scripts/build_plugin_skills.py. Do not edit. -->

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

### IV.7 Customer-facing agent evals

Apply this section only when an application currently has an agent that interacts directly with customers. A working prototype qualifies. Skip this setup and its reminders for planned agents, internal-only agents and ordinary interfaces. Revisit when the first customer-facing agent is added. Keep the general performance rules above in place for framework work.

**Start with one consequential customer journey.** Product names the intended outcome and unacceptable actions. Engineering makes the decisions observable. Performance Evaluation owns the rubric and calibration. An independent reviewer checks disputed or release-critical evidence. Use the [guided playbook](https://github.com/irl-labs-us/agentic-org-framework/blob/main/EVALS.md) one step at a time.

- **Assess existing products from actual use.** Follow [ASSESS.md](https://github.com/irl-labs-us/agentic-org-framework/blob/main/ASSESS.md). Inspect permitted, minimized traces, feedback and outcome records before generating examples. Sample ordinary traffic separately from incident investigations. Record version, time window, exclusions and denominators. A missing outcome remains unknown. Synthetic examples cover gaps and cannot establish production success rates.
- **Build coverage with each capability.** Trace sessions, model calls and tool executions from the first working interaction, with data controls in place. Inspect a trace before automating a check. Start with a small versioned set of positive, negative and recovery cases. Preserve the context needed to replay a multi-turn decision safely.
- **Learn from failures.** At scale, use customer feedback, correction patterns, trajectory review and calibrated automated signals to find cases worth investigating. Distinguish an agent failure from an incomplete test. Link each confirmed finding to a development case, compare a bounded change against the baseline, verify on held-out cases and promote reviewed fixes into regression coverage. Combine fast checks on affected changes with a few end-to-end journeys.
- **Decide and revisit.** Record Tier 1 evidence and uncertainty before optimizing cost or speed. Name an owner, next decision and review date. Follow the [project-stage cadence](https://github.com/irl-labs-us/agentic-org-framework/blob/main/OPERATIONS.md#customer-agent-eval-reminders) and reassess after material changes or incidents. A new mission phase alone does not change the product’s monitoring needs.

Phoenix and PXI are a worked example. Keep versioned cases, rubrics, evidence references and verdicts usable independently of the provider. No evaluation authorizes paid work, production changes or data transfer.

### IV.8 Assessment reports for decision owners

For every application, organization, agent, repository or follow-up assessment, use the [assessment playbook](https://github.com/irl-labs-us/agentic-org-framework/blob/main/ASSESS.md) and the decision-first report format. Keep evidence registers and governance records as supporting material. Use the reader’s question as the headline, lead with a short scoped answer, show the journey and a concrete comparison, separate owner decisions from prioritized actions, explain what to preserve and how to check the result, then give safe evidence, limits and any bounded agent tasks. Speak directly to a nontechnical reader. Never turn missing evidence into a defect or a clean review into a list of invented fixes.

Write the opening as if you were answering the owner in person. Aim for a question of 12 words or fewer, a verdict of six words or fewer and two short paragraphs. State the boundary of the answer immediately. Name one concrete next move and who can take it. Keep measurements, source IDs and specialist terms in the evidence section unless essential to the decision. Omit internal scoring vocabulary and explain uncertainty in everyday words. Keep safety warnings and material qualifications visible.

Carry that voice through the whole report. Picture one person asking you for advice. Answer in their language, point to something they can see and say what you’d try next. Write “I’d…” for advice and reserve “I saw…” for direct observations. Use contractions where they sound natural. Explain what you couldn’t check once, where it affects the decision. Keep evidence precise. Cut repeated verdicts, process commentary and stock disclaimers. End with a specific invitation to follow up. Read each section aloud and rewrite anything you wouldn’t say to this reader.

When using the evaluation skill, read `report/GUIDE.md` beside its SKILL.md and follow `report/shortlist.json`. Use the installed `report/render.py` with `--both` to write and verify HTML and Markdown in a new private directory. Review both files and return both links. Before delivering a PDF, check print preview at the requested paper size for split headings, clipped text and a closing note alone on a page. When writing or running commands is unavailable, follow the guide’s handoff for restricted sessions. Never claim that files exist until verified. For other requested formats preserve the same structure and voice. Distinguish supported, blocked and undetermined decisions. Preserve the original evidence on reassessment. Reports are advisory.
