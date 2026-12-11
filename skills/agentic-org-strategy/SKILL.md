---
name: agentic-org-strategy
description: "Agentic Organization Framework, Part I: writing, testing or revising a product's Strategy Constitution. Use when drafting or changing docs/strategy/STRATEGY.md or deciding whether work fits the strategy."
---

<!-- Generated from FRAMEWORK.md (b332df4ea270) by scripts/build_plugin_skills.py. Do not edit. -->

## Part I — Strategy Development

### I.1 The CEO's job here

The CEO's only non-delegable job in this phase is to answer, in writing, four questions a strategist can help draft but cannot answer on the CEO's behalf:

1. **Vision** — one sentence: who this is for and what changes in their life or work if it succeeds.
2. **Diagnosis** — what is the actual obstacle, stated as a specific claim about the world, not a restated goal? ("Users can't tell which of several plausible directions to pursue" is a diagnosis; "help users succeed" is not.)
3. **Guiding policy** — given the diagnosis, what is the overall approach, and — critically — what will you deliberately *not* do yet, and in what order will you tackle what remains?
4. **Human-in-command boundary** — which decisions does the product/agents get to make on the user's behalf, and which decisions must always return to a human (the end user, and/or the CEO)?

A Strategy & Portfolio Lead agent can draft all four from a conversation with the CEO, propose sequencing, and pressure-test the draft against the quality tests below — but only the CEO approves it, and every version increment and rationale is logged.

### I.2 Strategy quality tests (apply before approving any strategy version)

Reject a draft strategy that contains:

- **Fluff** — language with no specific claim, choice, mechanism, or evidence requirement.
- **A goal mistaken for a strategy** — a target with no theory of how obstacles will be overcome.
- **Failure to face the actual obstacle** — a plan that would look identical regardless of what the diagnosis said.
- **Too many simultaneous top priorities** — a list that refuses to sequence and concentrate effort. (Bad-strategy patterns per Richard Rumelt's *Good Strategy/Bad Strategy* — the same failure RoleWise's own strategy doc explicitly guards against.)

### I.3 Strategy Constitution template

Every product gets exactly one canonical strategy document, versioned, with a decision history. This is the abstracted version of RoleWise's `STRATEGY.md`:

```markdown
# {Product} Strategy Constitution
Status / Owners / Approved date / Version

## Vision
One sentence.

## Two-sentence crux
The obstacle in the world, and the one thing that must be proven before scope expands.

## Diagnosis
What is actually broken or unmet, and why existing approaches (including competitors') don't already solve it.

## Guiding policy
The overall approach and what is deliberately excluded for now.

## Human-in-command boundary
What agents may decide/automate vs. what must return to a human (end user and/or CEO).

## Near-term strategic objectives (ordered, not a list of equals)
1. ...
2. ...
3. ...

Priority rationale for the order (§II.8): the method or judgment used, evidence and uncertainty, alternatives deferred, and the condition for revisiting it.

## Product model / core mechanism
Whatever the durable "how it works" model is (a data model, a workflow, a matching algorithm) — including what it must NOT collapse into (e.g., "not an opaque single score").

## Current non-priorities
Explicit list of tempting but excluded work.

## Evidence required for the next strategic decision
What must be observed before expanding scope, audience, or spend.

## Strategy quality tests
(reproduce I.2 above)

## Governance
Agents may recommend; only the CEO approves changes. Strategy & Portfolio Lead maintains the version log.

## Decision history
| Date | Version | Decision | Evidence/rationale | Approved by |
```

### I.4 Entry-point notes

- **From an idea:** Vision and diagnosis come first and are speculative; the guiding policy should explicitly name the cheapest experiment that would falsify the idea before funding a build.
- **From a design:** The design is evidence about the intended experience, not the strategy itself. Extract the implied diagnosis and human-in-command boundary from the design; do not let the design's polish substitute for stating the diagnosis explicitly.
- **From an existing codebase:** Reverse-engineer the current (possibly implicit) strategy from what was actually built and shipped, state it plainly, and have the CEO confirm or correct it before any new mission is authorized. Do not let inherited technical momentum become the strategy by default — this is exactly how RoleWise's memory program acquired priority it was never granted.
