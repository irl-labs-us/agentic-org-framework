---
name: agentic-org-adopt
description: "Agentic Organization Framework, Part VII: adopting or upgrading the framework in a repository. Use when setting up the framework, choosing a profile or operator mode, or running the scaffold and doctor."
---

<!-- Generated from FRAMEWORK.md (532d60e9da76) by scripts/build_plugin_skills.py. Do not edit. -->

## Part VII — Adoption Guide: Day-0 Checklist

Choose the smallest profile that fits. `lightweight` keeps Git governance,
risk gates, the control matrix, and production Agent Governance while using the
short mission packet and omitting the full organizational communication packet.
Move to `solo` when the fuller operating rhythm is useful, and to `multi` when
another human or operator's agent can hold concurrent write authority. Profile
choice never weakens high-risk review or production governance. Choose the
operator mode (`single-human`, `small-team`, or `multi-human`) and agent
sessions (`one` or `parallel`) separately, as described in III.8.

1. **State the vision, diagnosis, guiding policy, and human-in-command boundary** (Part I). Get CEO sign-off in writing, versioned.
2. **Stand up the two roles** — CEO and Strategy & Portfolio Lead — even if the same human holds both.
3. **Name the Build lanes you actually need** (at minimum Product+Delivery and an independent Assurance function; add Strategic Discovery only when you have a named future decision to research).
4. **Name your customer-facing value-stream stages**, if the product has direct end users, and assign one accountable owner for the whole journey. If so, also adopt §III.9's customer-feedback and happy-path discipline (`templates/customer-feedback/`) — an internal-only tool can skip this.
5. **Adopt and approve the Agent Governance Charter** (§III.11): acceptable use, prohibited data/uses, required human review, decision board and escalation, pre-launch/red-team gates, monitoring owners/thresholds/cadence, incident reporting, and outcome audits. Link its one-page summary from agent startup instructions; the full charter is read before production use, high-risk changes and exceptions. No production use proceeds with required fields still `TBD`.
6. **Set the first evidence gate** (§II.10) in `docs/operations/NOW.md`: the one piece of evidence the strategy's first objective needs.
7. **Write the first Mission Packet** using the lightweight template for a lightweight adoption or Appendix D/full template for solo and multi. Enforce the economic allocation and stop limits from the first piece of work.
8. **Schedule the Weekly Portfolio Review** (Appendix A) from week one, even with one mission in it; include the governance-monitoring review for any deployed agent.
9. **Adopt the coordination handshake and evaluation acknowledgement** (Appendix E) as the literal words every agent states before starting work.
10. **Revisit Part I only when strategy changes; run Part II every week; treat Parts III–VI as the constitution agents consult by task through the startup index, not reread before every assignment.**

## Operational entry points and continuing use

The executable operating layer is documented in `OPERATIONS.md`. Use `SETUP.md`
for a new application and `ASSESS.md` for an existing application or organization.
For assessment reports, use the evaluation skill’s bundled report guide and renderer described in §IV.8. Assessment does not require adopting repository governance. Findings remain
advisory until the accountable owner authorizes a bounded mission.

At funding, implementation, release, and observed-use checkpoints, link the
current strategy objective, falsifiable assumption, alternatives, baseline,
acceptance evidence, allocation, and owner decision. A successful build does
not establish customer value or authorize the next funded phase. Evidence that
contradicts the diagnosis, a repeated failed assumption, changed customer
needs, or cross-product conflict initiates strategy review; it does not silently
change the strategy.

Setup asks the owner to configure review cadence, timezone, enabled state,
evidence sources, response owner, and operating limits. Portable review commands
and repository CI collect findings; they do not authorize autonomous remediation.
Recorded schedule preferences and verified scheduler installation are separate.
A later session uses current operating records to identify expired evidence,
unresolved decisions, and affected gates. Unknown evidence remains visible.

Versioned product eval cases and results complement software tests, bounded
runtime conformance, and actual customer observations. Preserve separate hard
failures and graded quality; evaluate efficiency only after required gates pass.
Keep product-specific evaluation tools and authoritative source records where
they already exist, importing references rather than replacing their contracts.
