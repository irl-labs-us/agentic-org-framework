---
name: agentic-org-customer-feedback
description: "Agentic Organization Framework §III.9: customer feedback and happy-path discipline. Use when recording customer evidence, maintaining happy paths, or running the weekly feedback review."
---

<!-- Generated from FRAMEWORK.md (b332df4ea270) by scripts/build_plugin_skills.py. Do not edit. -->

### III.9 Customer feedback and happy-path discipline

Once agents ship customer-facing changes, "did this actually make the
customer's experience better" becomes a live decision that needs its own
evidence trail — the same way III.8 gave git integration a live decision
("which branch is safe to build on") instead of leaving it to memory.
Extracted and generalized from RoleWise's customer-feedback harness after it
proved out in production; the templates live in
`templates/customer-feedback/`.

- **Customer experience is a gated priority, not a free variable.** Security,
  privacy, authorization, and data integrity come first; correct, reliable
  core functionality comes second; only among choices that clear both does
  customer experience outrank cost, delivery speed, or architectural
  preference. This is IV.1's Tier 1/Tier 2 ordering applied to the specific
  case of "should we ship this customer-facing change" — a cheaper response
  that is truncated, confusing, or unreliable is a regression, not a
  successful optimization, exactly as IV.3 treats added complexity without a
  named justification as a cost rather than free.
- **Only a customer produces customer evidence.** Record each real customer
  observation (a session, a message or a usage event) as one row of
  `docs/operations/EVIDENCE_LEDGER.md`: date, anonymized source, what they did
  or said, journey, decision and next step. A Build-chat request or the
  principal's judgement is a decision, recorded in
  `docs/operations/DECISIONS.md`. Agents never record a simulated customer,
  persona or desk rehearsal as evidence; rehearsals stay labeled as rehearsals.
- **Feedback becomes a normalized, privacy-safe record before it becomes an
  input to Build.** Products with an in-app feedback pipeline may normalize
  real customer feedback with the richer record below; its `build_chat` and
  `synthetic_test` records are never customer evidence. A raw complaint or
  beta observation from a real customer is not yet usable evidence — it needs a source, an affected happy path, a
  severity/confidence pair, and an owner before an agent can act on it as
  more than anecdote. `templates/customer-feedback/feedback-record.md`
  defines this contract; `scripts/customer_feedback_harness.py` normalizes it
  and refuses (fails closed, per V.6) to accept secrets, credentials, or raw
  private content into the record.
- **A happy-path registry makes "the intended journey" explicit and
  disputable**, instead of living only in individual agents' assumptions.
  Products legitimately have more than one valid path to the same outcome;
  the registry (`templates/customer-feedback/HAPPY_PATH_REGISTRY_TEMPLATE.md`)
  records required vs. optional steps, valid branches, and recovery paths as
  product policy — each entry starts `status: proposed` until the CEO (or a
  recorded delegate) confirms it, mirroring III.5's rule that an inferred
  scope is never silently treated as an approved one.
- **A Build decision on a customer-facing change states its evidence, not
  just its outcome:** affected path/feedback IDs, intended customer outcome,
  expected effect on comprehension/completion/control/recovery, security and
  functionality evidence, staging verification, and a rollback or
  safe-disable path for anything material. A change with no rollback path is
  the same "no removal path" gap III.5's simplicity guardrail already
  rejects for organizational complexity, applied here to product changes.
- **A weekly review closes the loop, not just logs the queue.** Reconcile new
  and existing feedback, map it to happy paths, protect security/functionality
  blockers first, run postmortems on material failures (per V's severity and
  single-writer discipline), and — critically — check whether *prior*
  "resolved" items actually achieved their promised customer outcome before
  counting them as done. `resolved` (code shipped) and `verified` (customer
  outcome confirmed) are deliberately distinct statuses; conflating them is
  the customer-feedback equivalent of IV.2's warning against rewarding
  technical acceptance that never reached a user. Generate a first-pass draft
  with `scripts/build_weekly_feedback_review.py`; a machine-authored draft is
  decision support, not the decision itself — it still needs the same
  writer-cannot-self-approve separation as everywhere else in this framework.
- **Two safety knobs let this generalize across products without forking the
  module.** `pseudonym_namespace` salts reporter-reference hashing per
  product (pick one and never change it); `extra_forbidden_fragments` lets a
  product add its own private-content vocabulary (a resume, a health record,
  whatever this product's equivalent is) on top of the built-in
  secrets/credentials baseline. See the module's docstring in
  `scripts/customer_feedback_harness.py`.

Adopt this by copying `templates/customer-feedback/` into
`docs/customer-feedback/` per that directory's own README, and folding a
"Customer feedback and happy paths" pointer into your project's `CLAUDE.md`/
`AGENTS.md` the way III.8's git covenant is wired in — every agent should
auto-load the Build-agent instructions before touching a customer-facing
surface, not discover them mid-task.
