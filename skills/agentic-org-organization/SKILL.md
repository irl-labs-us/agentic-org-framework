---
name: agentic-org-organization
description: "Agentic Organization Framework, Part III roles and missions: leadership, build lanes, mission overlays, communication, decision rights, product lifecycle, first interface for a new app, and scoped context. Use when assigning a mission, writing a mission packet, handing off, or designing a new app's first interface."
---

<!-- Generated from FRAMEWORK.md (8eae6cc138e7) by scripts/build_plugin_skills.py. Do not edit. -->

### III.1 Two coordinated organizations

Every instantiation of this framework has, at minimum:

1. **The Build Organization** — creates, validates, measures, and ships the product.
2. **The Customer-Facing Agent Organization** — delivers the actual experience to the end user, inside the human-in-command boundary set in Part I. (Some products — an internal tool, a pure API — may not need a distinct customer-facing organization; skip it, don't force it.)

The **durable** organization holds standing accountability. Everything else — feature teams, investigations, contractor engagements, experiments, audits, redesigns, debug cases — is a **mission overlay**: temporary, named, time-bounded, and it disappears from the active registry the moment its end condition is accepted. A mission name never creates permanent headcount, reporting authority, or a new strategic priority by itself.

### III.2 Leadership (two roles, deliberately narrow)

| Role | Durable accountability | Explicitly does NOT own by default |
|---|---|---|
| **CEO / Principal** | Final strategy approval, strategic priorities, material company decisions, accepted strategic risk | Routine technical routing or implementation approval |
| **Strategy & Portfolio Lead** | Strategy formulation support, portfolio sequencing, cross-team conflict arbitration, strategic evidence synthesis, operating-model stewardship | Ordinary consultations with a clear registered owner; product, engineering, or QA decisions |

Keep these two roles distinct even if one human plays both at small scale — the point is to notice when you are switching hats, not to hire two people. If a solo founder is both roles, the discipline is to literally label which hat is on when a call is made.

### III.3 Build Organization — three functional lanes

**Product and Delivery** — decides what to build, implements it, integrates it, makes the operational release call once required gates pass. Cannot waive an independent QA block or change strategy.

**Trust and Evidence** — produces *independent* evidence about safety, quality, customer impact, adoption, value, cost, and release readiness. Sits operationally inside Build but reports evidence independently to the Strategy & Portfolio Lead and CEO — Product and Engineering provide access and context but do not suppress, rewrite, or solely approve evidence evaluating their own work. Includes:
  - an **Assurance/QA** function that may block a release for a demonstrated safety, security, privacy, or user-control failure;
  - a **Performance Evaluation** function that owns shared metric definitions, evaluator calibration, and recurring scorecards across both organizations (Part IV);
  - optionally, a **Field Observation** function doing privacy-safe observation of real customer friction and unmet need.

**Strategic Discovery** — time-bounded research or design work for a *named future decision*, not a standing department. Every assignment needs a decision question and owner, a start/end condition, bounded authority, a destination owner for the result, and explicit activation before work begins. A `ready` research mission does not consume active capacity. Specialists may recommend; they may not change strategy, commit spend, or assign internal capacity.

### III.4 Customer-Facing Agent Organization — value-stream stages (generic)

Group user-facing agents into stages of the value stream, not by department. RoleWise's instantiation used *Guidance and Profile → Direction and Discovery → Application and Progress*; your product's stages will differ, but the shape is the same:

1. **Entry / Intake** — understand intent, collect approved context, route the user.
2. **Core Value Delivery** — synthesize evidence, present options, explain uncertainty, do the thing the product exists to do.
3. **Continuation / Follow-through** — help the user act on the outcome and track progress.

One Build owner is accountable for the *whole* customer-facing journey until a delegation is explicitly recorded — silence or an agent's own initiative is never delegation. User-facing agents execute their bounded roles; they do not assign Build work, waive quality gates, redefine product behavior, or change strategy. They must escalate recurring product failures rather than silently compensating for them indefinitely — an agent quietly working around a broken capability hides the signal that would otherwise force a fix.

### III.5 Mission overlays

Every mission — feature program, redesign, debug case, experiment, audit, research engagement, contractor engagement — must state, before it starts:

- driver and accountable destination owner;
- lane or value-stream stage it sits in;
- assignment, outcome, and strategy connection;
- writer and exact writer scope where edits overlap with other work;
- required independent reviewer and gate;
- start condition, end condition, handoff recipient;
- dependencies, escalation conditions, authority limits;
- applicable Agent Governance Charter version, risk tier, human/Assurance gates,
  and—if production is in scope—monitoring and safe-disable owners;
- current status (`proposed / ready / active / needs_coordination / blocked / in_review / complete / paused`);
- its funded phase and everything from Part II.5.

Also record the lifecycle stage, phase lead, exit evidence, and next owner under
§III.12. The customer-facing value-stream stage above describes where the user
receives value; the lifecycle stage describes where the team is developing or
improving the product.

**Cross-organization platform missions** — a capability that would serve both organizations (RoleWise's memory-architecture program is the cautionary example) stays a mission overlay unless the CEO explicitly approves a durable organizational change. It gets one execution lane, named acceptance owners, and independent review — it does not become a third organization or an executive layer just because its scope happens to cross teams. This is the specific guardrail against a genuinely useful-sounding platform capability quietly becoming a permanent, unaccountable department.

#### Proposal assignments

Start with the recipient's email or request, call notes, and any work already delivered. Read the available material before interviewing the author. **What has the recipient already decided, and what decision should this document enable next?** In a few sentences, identify the reader, the decision, what the author offers to own, and the reply or action the author wants. Attribute assumptions to their source. If the sources disagree or a missing answer changes the offer, ask the author a focused question. Otherwise proceed with the draft.

Choose the format and stopping point around that decision. A buyer who has chosen to build and asked for a quick take may need only an email describing the first deliverable, how it will be judged, and the access needed to scope it. A buyer choosing who will deliver may need a short comparison of responsibilities, effort, and terms to settle together. Carry forward completed discovery and distinguish provisional estimates from agreed commitments.

Keep one editable client draft. Answer the author's technical follow-ups in working notes unless they change the offer or the author asks to include them. Before handoff, read the draft from the recipient's perspective. Can they identify the decision and respond? Does each material promise have support? Cut background the recipient already knows. If the decision changed during drafting, reconcile the brief and flag any approved strategy that needs the owner's revision. The author decides what to share.

### III.6 Communication bus

Shared infrastructure, not a third organization or a decision-maker. Four parts:

1. **Directory** — stable owners, specialties, contact routes, availability, writer scopes, kept in one live registry.
2. **Transport** — bounded direct messages between registered teammates.
3. **Durable record** — the driving mission/case/decision/handoff record.
4. **Decision boundary** — explicit separation of recommendation, verification, operational decision, coordination decision, and strategy approval.

**Routing rule:** when the accountable owner, contact route, and scope are registered and non-conflicting, teammates consult each other *directly*, across tasks, and the driver records the request and conclusion. Route through the Strategy & Portfolio Lead only when the owner/contact is missing, ownership or writer scope conflicts, cross-program sequencing is required, scope/cost/timing materially expands, or the implication may touch strategy. The CEO is never used as a technical message relay. (Full generic diagrams for this bus are included in this framework's repo as `templates/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md` and can be reused as-is.)

### III.7 Decision rights summary

| Decision | Accountable authority |
|---|---|
| Method within an approved mission | Assigned agent or mission owner |
| Product priority/integration within approved strategy | Product owner |
| Technical architecture and implementation | Engineering owner |
| Safety/quality release block | Independent QA/Assurance |
| Operational go/no-go after gates pass | Accountable release owner |
| Metric definitions and performance readout | Performance Evaluation Lead, accepted by Strategy Lead |
| Ownership, sequencing, cross-team conflict | Strategy & Portfolio Lead |
| Strategy, strategic priority, material direction | CEO |

### III.12 Product lifecycle and phase leadership

This lifecycle connects the framework's strategy, budget, and execution rules
to the product work in progress. Phase leadership is an assignment within the
existing Build organization, not a new department or permanent agent role.

| Lifecycle stage | Phase lead | Exit evidence for the next decision |
|---|---|---|
| **Discover** | Product | A clear customer problem, supporting evidence, key uncertainties, and a decision worth pursuing |
| **Define** | Product | A bounded outcome, success criteria, non-goals, and an approved allocation for the proposed next work |
| **Design** | Design | A proposed experience, validation evidence appropriate to the risk, and Engineering feasibility input |
| **Build** | Engineering | A working implementation, verification evidence, and required independent review |
| **Launch** | Product coordinates; designated release owner makes the operational go/no-go decision | Required release gates passed, rollout and rollback plans, and named monitoring owners |
| **Iterate** | Lead follows the problem: Product for priorities, Design for usability, Engineering for reliability or performance | Observed results against success criteria and a recorded decision to improve, investigate, expand, or stop |

#### First interface for a new application

At kickoff, establish what the owner wants to see next. Research, a sketch, a clickable walkthrough and working software answer different questions. Read the request, mission and existing design files first. Carry forward an explicit choice or delegation with its source. Ask only about unresolved decisions that could change the user's journey, the look of the product, the build destination or what the prototype can prove.

Before invoking a design or site-building skill, name the proposed artifact, tool or model, where its output will live, and why it fits this decision. Identify any host-imposed workflow as such. The framework prescribes this conversation and leaves the tool selection open. If the owner has yet to choose or delegate the route, present the recommendation and wait for their choice before using it. A request for a web app alone leaves the design tool and publishing destination open.

For the first design review, use one representative task on the intended device. Ask for an existing design or an example the owner likes or dislikes and what to take from it. If the owner is undecided, offer two materially different sketches of that same task within the agreed medium. Show what the user sees, does and learns. Identify simulated behavior and assumptions that affect the result. Let the owner pick, revise, or delegate the direction before extending it across the app. An existing approved design or explicit delegation can satisfy this step immediately.

In the mission or current context, record each consequential choice in a line: **decision · source · status · evidence**. Cite the framework section for a requirement, the owner's message or design for a preference, the host for a tool constraint, or the agent's reasoning for a recommendation. Distinguish proposed, accepted and delegated choices. Carry the accepted reference and open questions into the build handoff. Routine implementation details stay with the builder.

**Lead means accountable for moving the phase forward within approved scope.**
Product, Design, Engineering, and independent Assurance contribute throughout;
the table does not create exclusive work silos. The phase lead coordinates
inputs and prepares the evidence for acceptance by the named destination owner.
The mission owner retains accountability for the whole mission unless an
explicit transfer is recorded. Existing decision rights in §III.7 still apply:
phase leadership cannot waive an Assurance block, grant merge authority, change
strategy, or expand budget or human authority.

**Use prioritization where it helps (§II.8).** Discover investigates needs,
using Kano when useful. Define compares opportunities and sets scope with
RICE and/or MoSCoW where the evidence supports them. Iterate revisits the
priority rationale using observed outcomes. These are decision aids within
the existing roles and gates; no additional stage or scoring exercise is
required.

**Record four fields in the mission packet:** lifecycle stage, named phase
lead, exit evidence, and next owner. Exit evidence names the artifacts or
observations and acceptance criteria needed for the next decision. At a
handoff, link the actual evidence, record the receiving owner's acceptance and
unresolved risks, and confirm that the next work has the required authority
and allocation. An accepted handoff alone does not authorize that work.

**Use the loop according to evidence.** A mission may enter at any stage, and
customer evidence, feasibility findings, or incidents may return it to any
earlier stage. Record the reason and receiving owner when changing stage.
Iteration has a bounded question, allocation, and stop condition under Part II;
it is not permission to keep polishing indefinitely. Incidents continue to use
Part V's containment and escalation rules.

**Keep lifecycle and funding explicit.** A lifecycle stage can contain multiple
funded execution phases, such as implementation and verification within Build,
or staging and pilot work supporting Launch. Record both in the mission packet.
Changing either does not bypass Part II's budget gates or §III.11's production
controls.

**Scale the roles to the team.** One person may hold Product, Design, and
Engineering responsibilities. In lightweight use, name that person as phase
lead and next owner where appropriate; the four fields do not require extra
agents, departments, or documents. Required independent assurance remains
independent under §III.11.

### III.14 Scoped context, role contracts and execution selection

Use the existing mission overlay (§III.5) and communication bus (§III.6) to
define logical context domains. A domain may be an organization, team, mission
or task scope; it does not require another department, platform or storage
service. Record its identifier/purpose, strategy/mission alignment, members and
roles, allowed sources/artifacts, excluded data, permitted tools/actions,
artifact owner, freshness rules, handoff boundary and human decision gates in
the mission or its referenced owner-maintained document. Shared organizational
policy and narrower task evidence may coexist. Include only authorized,
relevant context; membership alone does not authorize every organizational read.
The trusted executor under §III.13 enforces reads, writes, exports and background
access. A mission declaration or startup summary cannot enforce or expand access.

Complete each assigned role's existing mission contract with responsibilities
and non-responsibilities, activation trigger, participation and silence rules,
authorized context/tools, stopping conditions, delegation/escalation owner,
writer scope, evaluation and budget. Remain silent when no new evidence or
requested expertise is available; stop or escalate when authority, context or
ownership is uncertain. Never interpret silence as approval. Many contributors
and reviewers may advise, but exactly one writer owns each artifact/change scope
under §V.4. Transfer ownership explicitly; reuse existing work control rather
than adding a competing lock or registry.

Start with the simplest execution pattern that can meet the acceptance criteria:

| Task | Starting pattern | Required check |
|---|---|---|
| Deterministic, repeatable | Conventional automation | Assertions and bounded failure handling |
| Bounded judgment | Single agent | Explicit tools, outcome and stop criteria |
| Independent decomposable work | Parallel specialists only if useful | Disjoint writer scopes, shared authorized context, independent verification |
| Tightly dependent steps | Controlled sequential workflow | Explicit predecessor evidence and receiving-owner acceptance |
| Consequential/high-risk decision | Human decision and independent verification | Existing risk gates apply regardless of agent count |

Route arithmetic/validation to deterministic tools, evidence discovery to
authorized retrieval, synthesis to generative reasoning, and prediction to a
validated predictive capability only when it has an evidenced advantage. A
model need not perform every step. Models may judge within an authorized path;
the executor constrains allowed transitions and side effects.

For coordinated work, the existing driver coordinates and verifies completion;
it does not replace required independent Assurance. Record dependencies,
handoff IDs and visited owners/stages, remaining budget and attempts, recovery
owner and end condition. A repeated handoff without new evidence, a circular
route, missing recipient acceptance or unclear ownership stops at the driver
for reconciliation; it never resets §II.3's attempts or grants new authority.
All delegation, messaging, evaluation and recovery cost belongs to the parent
allocation. Compare quality and whole-workflow cost before expanding agent count.
These are orchestration requirements; the reference kit does not implement a
message router, context authorization engine or circular-handoff detector.

Knowledge authority/effective dates, failure-to-regression learning, evaluation
protocols and operational measurement conventions are defined in
[OPERATIONS.md](https://github.com/irl-labs-us/agentic-org-framework/blob/main/OPERATIONS.md). Use its optional evidence/finding extensions
when needed; small missions may express the same guidance in existing fields.
Learning may propose a constitutional change, never approve it or enlarge an
agent's permissions. Human decision rights and non-compensable gates remain intact.

## Appendix D — Mission Packet Template (condensed; see Part II.5 and III.5 for full required fields)

```markdown
## Identity
Team name / role / organization / lane or stage / classification (standing / mission overlay)
Assignment owner / accountable destination owner / Strategy Lead coordinator

## Mission
For a client proposal: recipient / decision already made / next decision requested (see III.5, Proposal assignments)
Assignment / required outcome / strategy connection / customer promise
Scope / non-goals / start condition / end condition / capacity rationale
Priority rationale: Why now / method or judgment / evidence and uncertainty / alternatives deferred / revisit condition

## Decision rehearsal (optional)
Decision and owner / alternatives / cases and assumptions / criteria / observed result / next live check (§II.9)

## Product lifecycle and handoff
Lifecycle stage (Discover / Define / Design / Build / Launch / Iterate)
Named phase lead / exit evidence and acceptance criteria / next owner
At handoff: evidence links / receiving owner's acceptance / unresolved risks

## Funded phase and decision gate
Phase / decision unlocked / max $-tokens / max time / max agents
Funded execution phase is distinct from lifecycle stage; a transition grants no new budget or authority.
Circuit breakers (50/75/90/100) / reauthorization authority / next phase NOT authorized / manual-narrower alternative

## Complexity budget
Material additions / why necessary / simpler alternatives / ongoing owner / removal path

## Debugging and rescue contract
Failing gate / attempt 1 / attempt 2 / escalation recipient / escalation packet contents / rescue attribution

## Authority
May decide / may recommend / must escalate

## Agent governance
Intended use + risk tier / approved and prohibited data / human-review gate / policy owner
Pre-launch and red-team evidence / monitoring signals + thresholds + owners / rollback or safe-disable / incident route

## Team dependencies
Relevant teammates / registered contacts / required coordination / writer scope / reviewer + gate

## Acceptance criteria
(checklist mirroring Part IV and V requirements)

## Handoff
Recipient / format / decision requested / evaluation self-check / allocation self-check / mission disposition
```

## Appendix E — Required Spoken Contracts

**Coordination handshake (every agent, before substantive work):**

> My team name is **[name]**, and my role is **[role]** in **[lane/stage]**. I own **[assignment]** as **[standing / mission overlay]**. This supports the strategy by **[connection]**. **[Accountable destination owner]** will accept and use the result. My work depends on or may affect **[work/owners]**. I will coordinate directly with registered owners about **[topics]**, route ownership/scope/strategy conflicts through the Strategy Lead, and escalate proposed strategy changes rather than adopting them. I have read the current agent governance summary, and the full charter where §III.11 requires it; this work is risk tier **[tier]**, its required gates are **[gates]**, and its escalation owner is **[owner]**. I understand my work is evaluated, and I will optimize first for strategy alignment, authorized goal completion, evidence, safety, quality, and low avoidable correction burden; then for efficiency. I will remain within the funded phase and allocation, count delegation and retries against the same budget, obey the circuit breakers, and stop with an escalation packet before a third attempt on the same blocker. I will prefer the smallest sufficient solution and justify any added complexity. I will not hide problems or avoid required review to improve a metric.

(This folds Part IV.5's evaluation acknowledgement into the same statement — one contract, spoken once per assignment.)
