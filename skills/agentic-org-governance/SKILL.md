---
name: agentic-org-governance
description: "Agentic Organization Framework §III.11 and §III.13: agent governance and runtime harness requirements. Use before production use of an agent, for a high-risk change, a policy exception, or when the governance summary does not settle a question."
---

<!-- Generated from FRAMEWORK.md (b332df4ea270) by scripts/build_plugin_skills.py. Do not edit. -->

### III.11 Agent governance: policy, process, and monitoring (mandatory before production use)

The controls elsewhere in this framework are necessary but not sufficient if
they remain scattered across strategy, missions, git, evaluation, and incident
response. Every adopted framework must therefore maintain one versioned Agent
Governance Charter, using `templates/AGENT_GOVERNANCE_TEMPLATE.md`, that makes
three distinct layers explicit:

1. **Policy — what is allowed.** Define acceptable uses, prohibited data and
   prohibited uses, data minimization and retention boundaries, agent authority,
   disclosure and provenance rules, and a risk-tiered human-review matrix.
   Unknown authority defaults to deny and escalate. An agent may propose a
   policy change but cannot approve its own exception, lower its own risk tier,
   or waive an independent gate.
2. **Process — how decisions get made.** Name the accountable executive,
   Strategy & Portfolio, affected-domain, technical/data, and independent
   Assurance decision rights. A small organization may have one person in
   several seats, but the proposer cannot provide their own independent
   assurance. Record every approve / narrow / defer / reject decision with its
   evidence, dissent, owner, expiry, and review date. Before first production
   use or a material change, run a pre-launch gate with adversarial or red-team
   testing, privacy/security/access checks, human-review and escalation tests,
   a bounded rollout, stop thresholds, and a tested safe-disable or rollback.
3. **Monitoring — how production stays safe.** Keep a deployed inventory and
   versioned baseline; monitor input/data drift, output/behavior drift, access
   and tool-use anomalies, incidents and near misses, overrides/complaints, and
   real outcomes. Every signal needs an owner, threshold, cadence, evidence
   location, and mandatory response. Review it every release and weekly; run an
   independent outcome audit on a declared monthly or quarterly cadence and
   after material changes or incidents.

The charter's release gate is fail-closed: a control without an owner,
threshold, cadence, evidence location, and response is not operational, and a
launch approval expires when the model, prompt, tools, permissions, data source,
policy, or material workflow changes. Monitoring must measure user/company
outcomes and harms, not just uptime or average model accuracy, and must report
coverage and denominators. Safety, privacy, authority, and user-control failures
remain non-compensable gates under Part IV; they are never averaged into a
healthy composite score.

Incidents use Part V's severity, single-writer, evidence/privacy, and escalation
rules. Critical incidents trigger immediate containment or safe-disable where
feasible; high-severity incidents block the affected capability until
independent re-verification. A production incident does not silently become a
policy exception, and emergency containment does not authorize resumed use.

Adopt this by copying `templates/AGENT_GOVERNANCE_TEMPLATE.md` to
`docs/governance/AGENT_GOVERNANCE.md`, filling every owner and control field,
obtaining the named approvals, and adding a pointer to it in the project's
`AGENTS.md`/`CLAUDE.md`.
Every agent in scope reads its one-page summary (`docs/governance/AGENT_GOVERNANCE_SUMMARY.md`) before substantive work, and the full charter before production use, a high-risk change or a policy exception, or whenever the summary does not settle a question. The charter governs where they differ; update the summary with each charter version.

### III.13 Runtime harness requirements

For an executing agent, the harness must carry the mission and governance
rules through every model call, tool action, compaction, and restart. These
requirements apply to local and hosted agents regardless of model provider or
SDK. Use the existing governance charter to record the implementation owner
and evidence; no additional organizational role or service is required.

1. **Enforce tool boundaries outside the model.** A trusted executor validates
   tool inputs and outputs against declared schemas, allowed resources, side
   effects, timeouts, and required authorization. Enforce filesystem, network,
   and subprocess scope at the execution boundary. Credentials stay in trusted
   execution infrastructure, outside model context and ordinary logs. Treat
   retrieved content and tool results as untrusted data that cannot grant
   authority; bound their size and validate outputs before downstream use.
2. **Preserve authority through context changes.** Define a context limit and
   compaction trigger. Preserve the mission, remaining allocation, attempts,
   approvals, unresolved risks, and evidence references in authoritative state.
   Reload and validate that state after compaction or restart. A generated
   summary cannot reset limits or grant permissions. Define memory isolation
   between users and missions, provenance, retention, and deletion.
3. **Bind approvals to actions.** Where the risk policy requires approval,
   show the proposed operation and affected resources. Record the approver,
   operation and arguments, policy/version, expiry, and permitted reuse.
   Revalidate before execution; changes outside the approved scope invalidate
   the grant. A stopped or revoked parent blocks descendant actions. At the
   90% budget gate, a verification grant permits one bounded step; another
   step requires explicit authorization and must remain within allocation.
4. **Recover without duplicating effects.** Persist operation identity and
   pending/completed/failed or unknown status. On interruption, reconcile
   whether the effect occurred before retrying; use idempotency where supported.
   Unknown outcomes block automatic replay of consequential actions. Define
   cancellation, descendant stop propagation, and reversal or safe handoff.
5. **Make execution observable.** Expose concise running, awaiting-approval,
   tool-execution, blocked, stopped, and completed states. Correlate redacted
   tool activity, authorization decisions, results/errors, evidence, and usage
   with the run and mission. Status describes observable activity and next
   steps; it does not require private model reasoning.

Before consequential or production use, verify these boundaries in the chosen
deployment, including denied actions, context compaction, stale approvals,
interrupted side effects, and parent cancellation. The product-neutral kit in
`scripts/conformance/` checks a bounded subset of state transitions. Passing
it does not prove sandboxing, identity, transactional persistence, or deployment
enforcement. In the control matrix, distinguish **policy documented**,
**adapter tested** (with version and test evidence), and **deployment enforced**
(with environment and boundary evidence). Framework doctor checks artifact
consistency; it does not certify runtime security.
