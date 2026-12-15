---
name: agentic-org-budget
description: "Agentic Organization Framework, Part II: funding, scoping and stopping work. Use when starting or sizing a mission, at a 50/75/90% budget checkpoint, after a second failed attempt, choosing priorities, setting or moving an evidence gate, or running the weekly portfolio review."
---

<!-- Generated from FRAMEWORK.md (327b03b48704) by scripts/build_plugin_skills.py. Do not edit. -->

## Part II — Budget & Portfolio Allocation

This is the part of the framework that RoleWise's postmortem shows was previously missing, and it is the single highest-leverage addition: **no mission may begin substantive work without a stated allocation and a decision it unlocks.** Missing budget data is a start-gate failure, not permission to spend without limit.

### II.1 Core principle: money is a scarce, staged resource, not a description of effort

Funding is staged by execution phase (for example, discovery, definition, design, implementation, verification, staging, or pilot).

An allocation counts only if something measures it. State every allocation in dollars; a mission with no dollar allocation does not start. At each handoff a person reads actual spend from the agent tool's usage report and enters it (in `docs/operations/NOW.md` and the mission's spend log). Agents never estimate their own spend, and every checkpoint below is computed from the entered figure. Person-hours and token counts may be recorded beside it but do not trigger checkpoints. These allocations sit within the product lifecycle (§III.12); they are not a mandatory one-to-one sequence of lifecycle stages. Passing one phase's gate does **not** authorize the next phase's budget — a technical or QA pass is evidence of quality, not a budget grant. This single rule, correctly enforced, would have stopped the memory-architecture overrun at its first corrective round instead of its fifth.

### II.2 Circuit breakers (mandatory defaults; a mission packet may set stricter ones, never looser)

| Threshold | Required action |
|---|---|
| 50% of phase allocation consumed | Report progress, evidence gathered, remaining uncertainty, and a forecast to completion. |
| 75% | Freeze scope. Choose one of: complete, narrow, disable, or hand off. |
| 90% | Stop all substantive work except a single, pre-authorized, bounded verification step. |
| 100% | The phase terminates. Only explicit reauthorization resumes it. |

All delegated agents, evaluators, retries, fallbacks, and rescues draw from the **same** allocation. An agent may not manufacture hidden capacity by spawning sub-agents, relabeling a retry as a "new task," or splitting one outcome across several work units to dodge the ceiling.

### II.3 The two-attempt rule (applies to any blocker, technical or otherwise)

At most **two materially distinct remediation attempts** are permitted against the same blocker under one authorization. A retry that varies syntax, parameters, or surface details without changing the underlying causal hypothesis is the *same* attempt, not a new one. After a second failed attempt: stop, preserve all evidence, and produce an escalation packet (template in Part V) before anyone — including a replacement agent, a human, or an external model — may try again. Reauthorization requires the accountable owner and the Strategy & Portfolio Lead; a material increase or portfolio tradeoff requires the CEO.

Engineering assignments also stop after at most two correction rounds across all findings (§III.8). A recurring cause requires immediate escalation and architectural reassessment. Apply whichever stop comes first.

This is the rule whose *absence* let RoleWise's memory program run five corrective rounds with no forced stop and no preserved attempt ledger.

### II.4 Required sequencing for any unfinished work seeking more budget

**Release blocker → staged happy path → observed user value → commitment evidence → expansion.**

A technically attractive capability does not enter the sequence just because it is well-engineered or partially built. "We already invested in it" is sunk cost, not a reason to keep funding it — state this explicitly in every portfolio review, because sunk-cost pull is exactly what kept a feature-disabled, unvalidated memory program funded past the point anyone could name the next customer decision it unlocked.

### II.5 What every assignment must state before work begins (the "economic allocation" section of a mission packet)

- The customer or company decision it unlocks — architecture quality or "future scalability" alone is not a decision.
- The smallest deliverable and its explicit non-goals.
- A priority rationale under §II.8: why now, evidence and uncertainty, alternatives deferred, and when to revisit.
- Maximum dollars (tokens may be noted beside them), elapsed time, and agent count.
- A current baseline and the evidence expected.
- At most two remediation attempts per blocker, with mandatory escalation after the second.
- A kill criterion and a recoverable handoff if killed.
- Why disabling, narrowing, or a manual/concierge process is insufficient — i.e., why this needs to be built by agents at all right now.
- For any agent that will use non-public data, take or recommend a consequential action, communicate externally, or affect production: the §III.11 governance risk tier, applicable policy/version, required human and independent-review gates, pre-launch evidence, monitoring owner/thresholds, incident route, and safe-disable or rollback.

### II.6 Weekly Portfolio Review (the CEO/Strategy-Lead ritual that keeps this real)

Run this weekly while budget is constrained (any prototype or beta phase should treat itself as constrained). Every active or ready mission gets exactly one disposition: `continue`, `narrow`, `disable`, `handoff`, `stop`, or `remain ready/unfunded`. See Appendix A for the full template. Costs include the driver, writers, consultants, delegated agents, evaluators, retries, fallbacks, and any rescue effort — if exact cost is unmeasurable, name the proxy and the uncertainty rather than reporting zero.

### II.7 Research grounding

- **Google SRE error budgets** — the circuit-breaker ladder above is an error budget applied to spend instead of reliability: a fixed, pre-agreed allowance that automatically throttles further risk-taking once consumed, removing the need for a real-time human judgment call under pressure.
- **Lean Startup (Ries) build-measure-learn** — the required-sequencing rule in II.4 is this loop enforced as policy: no expansion without observed learning from the smaller thing first.
- **Principal-agent theory** — an agent that is evaluated only on output quality has every incentive to keep polishing on the principal's dime; tying evaluation (Part IV) to allocation adherence, not just output quality, aligns the agent's incentive with the principal's actual scarcity.

### II.8 Choosing and scoping priorities

Choose a method for the decision at hand. A short written rationale is enough
for small decisions; larger comparisons may link supporting research or a
scored table. No method is mandatory for every mission.

| Decision | Useful method | Evidence expected |
|---|---|---|
| Which needs matter to users? | **Kano**: distinguish basic expectations, performance improvements, and potential delights | User research with the audience, findings, and uncertainty recorded |
| Which eligible opportunity should we pursue next? | **RICE**: reach × impact × confidence ÷ effort | Comparable estimates, a shared time horizon and impact scale, consistent effort units, sources, and assumptions |
| What fits within this release or funded phase? | **MoSCoW**: Must, Should, Could, Won't this time | A bounded outcome, available capacity, and what fails if each Must is omitted |

Combine methods when useful: investigate needs with Kano, compare opportunities
with RICE, and scope the selected mission with MoSCoW. A deadline does not
remove the need for user evidence, and having numbers does not make estimates
comparable. When evidence is too thin, authorize the smallest bounded research
or manual trial needed for the decision rather than manufacture a score.

Record one **priority rationale** in each mission: why this work now; the method
or judgment used; supporting evidence and uncertainty; alternatives deferred;
and the condition for revisiting the decision. Two sentences may suffice for
lightweight work. Review it during §II.6's portfolio review when deciding
whether to continue, narrow, defer, or stop.

Safety, authority, privacy, and release-blocking obligations remain gates; a
priority score cannot trade them away or bypass §II.4's sequencing. Label
estimates and hypotheses explicitly; agents must not invent user research or
present guessed numbers as observations. A Must is necessary for the stated
outcome within this scope, with its omission consequence recorded. Prioritization
recommends allocation; existing human decision rights and budget authorization
still apply.

### II.9 Decision rehearsal (optional)

Use a simulation when a team faces a concrete choice and a short rehearsal could change the owner's decision. One person can walk through a past case on paper or replay it in a disposable environment. Use the mission's existing time and spending limits.

1. Name the decision and its owner. Compare current practice with at least one feasible alternative.
2. Choose the cases and comparison criteria before running them. Give each alternative the same inputs. Include a case where the proposed change could add cost.
3. Record what happened in the rehearsal, which assumptions affected it, and whether the owner changed their judgment. If a different assumption could reverse the choice, rerun that case within the budget.
4. Identify the smallest live check and who will review it. Keep simulated observations identifiable when recording later outcomes.

For example, the RoleWise branch rehearsal compared overlapping edits with independent edits. An early integration check surfaced the same two conflicting files sooner. Sequencing the shared edit avoided both conflicts. The open question for a live pair is how much time the second writer spends waiting and how much rework the handoff saves.

### II.10 Evidence gates

The strategy's ordered objectives are gates. Each gate names the evidence that opens the next one, such as a recorded customer session or a measured result. Work that does not serve the current gate waits, however cheap or useful it looks.

1. **One current gate.** `docs/operations/NOW.md` holds a single `Current gate:` line with a short id, the evidence that opens the gate, the strategy objective it serves, the open question and the next three tasks. The principal sets and moves the gate. The check reads the gate and the checker from the base commit, so a pull request cannot move the gate or weaken the checker to pass itself. An edit to the workflow file itself is not blocked by the check; it is a high-risk change judged at merge.
2. **Every pull request names its gate.** The `## Evidence gate` section states the gate the work serves. The `Evidence gate` check fails a pull request that names neither the current gate nor an override.
3. **Overrides are the principal's.** Work outside the gate needs an override with a reason, the principal as approver and a date, in the pull request and copied to the override log in `NOW.md`. An agent never writes an override the principal has not given. Security fixes and incident containment are ordinary override reasons, not exceptions to the rule.
4. **Agents check the gate before starting.** When a request does not serve the current gate, the agent says so and asks the principal before doing the work.
5. **Review the gate weekly.** The Weekly Portfolio Review (§II.6) reports days at the current gate, overrides since the last review and work merged outside the gate. A gate that stays closed for weeks while overrides accumulate is a strategy question, not an execution one.

The check verifies that each pull request makes a claim. Whether the work truly serves the gate stays a human judgment at merge.

## Appendix A — Weekly Portfolio Review Template (condensed)

```markdown
Week ending / Reviewers (CEO + Strategy Lead) / Strategy version
Available allocation before review / Committed unspent / Uncommitted after review

## Evidence gate (§II.10)
Current gate / days at this gate / overrides since last review / work merged outside the gate / move, keep or revise the gate

## Portfolio table
| Mission | Funded phase | Decision unlocked | Approved cap (USD) | Entered spend (USD) | % used | Corrective attempts | User-reachable evidence | Blocker | Disposition + next cap |

Priority rationale (per mission): Why now / method or judgment / evidence and uncertainty / alternatives deferred / revisit condition. Link the mission's rationale; record any change and its evidence here.

## Circuit-breaker decisions (missions at ≥50% / ≥75% / ≥90%)
## Debugging and rescue review
| Blocker | Attempt 1 | Attempt 2 | Escalation packet | Rescue owner/model + contribution | Reauthorization decision |
## Complexity and reachability review
Additions this week and why simpler options were insufficient / continuing burden / work still unreleased or unused / evidence needed before more funding / work to simplify or archive
## Decisions
| Decision | Owner | Allocation authorized | End condition | Work displaced | Review date |

## Agent-governance monitoring (for every deployed agent)
Inventory/version changes / expired approvals or exceptions / drift thresholds crossed / incidents and near misses / overrides, complaints, and appeals / outcome-audit findings / safe-disable or corrective decisions
```

Every disposition is one of: `continue / narrow / disable / handoff / stop / remain ready-unfunded`. Technical acceptance or QA passage never by itself authorizes the next phase.
