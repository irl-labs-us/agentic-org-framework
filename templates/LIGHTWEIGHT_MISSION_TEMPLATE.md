# {Your Product} Lightweight Mission

For software changes use `docs/coordination/ENGINEERING.md`. Routine work needs an outcome and a check. For material work record the cause or intended behavior, authoritative writer, affected readers, failure case and acceptance test. For high risk include independent design review and rollback before implementation.

Use this packet for bounded work with one accountable operator. Move to the
full `templates/MISSION_PACKET_TEMPLATE.md` when the work needs coordinated
writers, broader organizational roles, or a more detailed production gate.

**For a new app’s first interface**, record the target user task and device, first artifact, design reference, tool or model, and destination. Mark consequential choices with their source and whether they are proposed, accepted or delegated. Link the owner’s direction or name the next review before building out the UI. See “First interface for a new application” in `FRAMEWORK.md` §III.12.

**For a client proposal:** What has the recipient already decided, and what decision should this document enable next? Use their original request and the “Proposal assignments” guidance in `FRAMEWORK.md` §III.5 to frame the offer and choose its length.

## Outcome and non-goals

- **Strategy reference and version:**
- **Objective and assumption to test:**
- **Required outcome:**
- **Priority rationale:** Why now; method or judgment; evidence and uncertainty; alternatives deferred; revisit condition. Two sentences may suffice; see `FRAMEWORK.md` §II.8. No scored table required.
- **Non-goals:**

## Decision rehearsal (optional)

When a simulation could change the decision, name the owner, compare current practice with an alternative on the same case, and choose a measure before the run. Record the result, its assumptions, and the next live check. See `FRAMEWORK.md` §II.9.

## Human authority

- **Accountable human:**
- **Decisions retained by that human:**

## Budget and stop limits

- **Funded execution phase:** For example, discovery, definition, design, implementation, verification, staging, or pilot
- **Maximum allocation (US dollars):** Required; a mission with no allocation does not start
- **Spend log:** A person enters spend to date from the agent tool's usage report at each handoff in the shared table below. Use its latest entry as the current total. When an evidence gate is installed, keep `docs/operations/NOW.md` in sync.
- **Maximum elapsed time:**
- **Maximum attempts on one blocker:** Two
- **90% rule:** Stop substantive work; only explicitly authorized verification may continue

| Date | Spend to date (USD) | Share of allocation | Entered by | Checkpoint action |
| --- | --- | --- | --- | --- |

## Product lifecycle

- **Lifecycle stage:** Discover / Define / Design / Build / Launch / Iterate
- **Phase lead:**
- **Exit evidence and acceptance criteria:**
- **Next owner:**

One person may hold several roles and receive their own handoff. Phase
leadership follows `FRAMEWORK.md` §III.12; required independent review still
applies. The lifecycle stage is distinct from the funded execution phase:
advancing a stage does not authorize more spending or waive a gate.

## Evidence and acceptance

- **Required evidence:**
- **Acceptance owner:**

## Context and execution

One sentence or an existing source reference may cover each item; use
`FRAMEWORK.md` §III.14 and `OPERATIONS.md` when more detail is needed.

- **Authorized context, excluded sources, tools/actions and freshness/as-of date:** Scope labels do not grant access
- **Role boundaries, activation and participation/silence conditions:**
- **Artifact writer, verifier and handoff owner:** One writer per scope; stop on conflict or circular handoff
- **Simplest execution pattern and stop boundary:** Delegation preserves parent budget, attempts and human gates

## Risk and gates

- **Risk tier:** Low / medium / high / prohibited
- **Required human, Assurance, privacy, security, or release gates:**

## Handoff or stop condition

- **Handoff recipient and format:**
- **Handoff record, when reached:** Evidence links, receiving owner's acceptance, and unresolved risks
- **Completion condition:**
- **Stop/escalation condition:**
