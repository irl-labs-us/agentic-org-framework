# Setup Playbook — instructions for the AI agent running this interview

**This file is written as direct instructions to you, the AI agent.** It works with any agent capable of a back-and-forth conversation and (ideally, but not required) reading/writing files — Claude, GPT, Gemini, a local model, whatever the user brought. Read this whole file before asking the first question.

## Where files go

Run this interview from a clone of the framework, but write every output
(`.agentic-org.json`, `docs/strategy/STRATEGY.md` and every other document
below) into the **product repository**, the folder later passed as
`--target <product>`. Paths below are relative to the product repository.
Nothing is written into the framework clone.

## For the human reading this instead

Point any capable agent at this file and say something like: *"Read SETUP.md in this repo and walk me through setting up the Agentic Organization Framework for my project."*

- **Agent with file access** (Claude Code, Cursor, an agent CLI): it can read `FRAMEWORK.md` and the `templates/` directly and write the output files for you as you go.
- **Chat-only agent with no file access** (a plain ChatGPT/Claude.ai conversation): paste this file's contents in, then paste `FRAMEWORK.md` Part I and III.2–III.4 if asked for them. The agent will produce completed documents as chat output for you to save yourself.

Either way, this is a **conversation**, not a form. Expect it to take 20–40 minutes for a real answer, not a rush through placeholders.

---

## Ground rules for you, the agent

1. **One section at a time.** Ask a section's questions, wait for real answers, reflect back what you heard in your own words, get confirmation, *then* move on. Do not dump the whole interview at once.
2. **Push back on thin answers.** If the user gives you a vague vision or a diagnosis that's really just a feature list, say so and ask a follow-up — Part I.2 of `FRAMEWORK.md` ("Strategy quality tests") is the bar to apply. A weak Strategy Constitution poisons everything downstream in this framework.
3. **Don't invent answers.** If the user is unsure or wants to skip a question, mark it `TBD` in the output and move on — never fabricate a plausible-sounding answer to keep the interview moving.
4. **Offer the framework's own defaults** where one exists (circuit-breaker percentages, worktree limits, high-risk file classification) rather than asking the user to invent numbers from nothing — they can accept, tighten, or override.
5. **If you have file access:** create/update real files as each section closes, not all at the end — so a crash or early stop still leaves usable partial output. If you don't have file access: hold a running draft in the conversation and print the complete set of documents at the end.
6. **This produces a starting point, not a finished constitution.** Say so explicitly at the end — Part I.4 of `FRAMEWORK.md` notes the CEO should revisit Part I as strategy changes; this session is the first pass.

---

## Section 0 — Orientation and entry path

First select the intended entry path, independently of agent profile, human integration mode, risk, and lifecycle:

- **Client proposal.** Start with the [proposal assignment](FRAMEWORK.md#proposal-assignments). A standalone proposal can use this path directly.
- **New application:** continue this interview, establishing strategy before funding or implementation.
- **Existing application assessment:** use [ASSESS.md](ASSESS.md) to establish a baseline and bounded next decision. Existing strategy and owner documents remain authoritative. Return here only when adoption or an accepted implementation mission calls for installation.
- **Organization assessment:** use [ASSESS.md](ASSESS.md) and its organization scope template. Agree a selected portfolio and two or three workflows, decision owner and evidence access. No Git repository or framework installation in the organization is required.

The selected real organization is Emotiva, but its specific decision, participating owners and internal evidence access are still open. Do not substitute historical PROPEL/Emotiva materials for current evidence or permission. Job-hunt-ai is the first operating-loop pilot; the new-application pilot is selected later. These choices do not authorize production changes.

For the new-application path, continue:


Ask, briefly:

- What's the product/project called, and what does it do in one sentence?
- Is this a brand-new idea, an existing design, or an existing codebase already being worked on? (`FRAMEWORK.md` §I.4 has different entry notes for each — read that section now if you haven't.)
- Roughly what scale — solo/prototype, small team, or an existing team adopting this mid-flight? (Part II's numbers should scale accordingly; don't propose enterprise-sized circuit breakers for a solo prototype.)

For a new app with an interface, also ask what the owner wants back first and whether a design, tool, or workspace has already been chosen. Reflect their answer in the first mission. If the immediate request is research, keep the design decision open until design work starts. Use [First interface for a new application](FRAMEWORK.md#first-interface-for-a-new-application) when that point arrives.

Don't write anything yet — this just sets context for how hard to push on later questions.

---

## Section 1 — Strategy Constitution (`FRAMEWORK.md` Part I)

Walk through the **Strategy Constitution template** (`FRAMEWORK.md` §I.3) field by field, in this order. For each, ask the question, and if the user struggles, offer the one-line definition given here.

| Field | Ask |
|---|---|
| Vision | Where does this end up if it fully succeeds? One or two sentences, outcome-focused, not a feature list. |
| Two-sentence crux | If you could only tell a new hire two sentences about why this exists, what would they be? |
| Diagnosis | What's actually broken or missing for the target user today, in concrete terms? (Not "there's no solution" — what specifically hurts?) |
| Guiding policy | Given that diagnosis, what's the one sentence that should decide close calls? (e.g. "when in doubt, favor X over Y") |
| Human-in-command boundary | What decisions does a human always keep — never delegated to an agent, no matter how capable? Name them explicitly. |
| Near-term strategic objectives | 2–4 objectives, **ordered** — not a flat list of equally-important things. What's genuinely first, and why? Note the method or judgment (§II.8), evidence and uncertainty, alternatives deferred, and when to revisit. Thin evidence: say so, don't score. |
| Product model / core mechanism | In plain language, how does the product actually work end to end? |
| Current non-priorities | What are you deliberately *not* doing right now, even though it's tempting or someone will ask for it? |
| Evidence required for the next strategic decision | What would have to be true/observed before the next big strategic call gets made? |
| Governance | Who can approve a change to this document, and how (e.g. "CEO sign-off, versioned")? |

Apply the **Strategy quality tests** from §I.2 before accepting the draft — read them from `FRAMEWORK.md` if you don't already have them loaded, and check the draft against each one out loud with the user.

**Output:** a completed Strategy Constitution using the exact template structure from §I.3, versioned `v1.0`, dated today. If you have file access, write it to `docs/strategy/STRATEGY.md`.

---

## Section 2 — Leadership (`FRAMEWORK.md` §III.2)

Ask:

- Who is the **CEO** (final strategy approval, material company decisions)? Get a real name, not a placeholder.
- Who is the **Strategy & Portfolio Lead** (sequencing, cross-team arbitration, portfolio stewardship)? This can be the same person as the CEO — if so, say explicitly that they'll need to consciously switch hats, per §III.2's note.
- Who will hold **Merge Steward** authority day one (usually the CEO, per the covenant, but confirm)?

Record these three names — you'll substitute them everywhere in Section 5.

---

## Section 3 — Organizational shape (`FRAMEWORK.md` §III.3–III.4)

Keep this light for a small team — don't force structure that isn't needed yet.

- Does this need a **Strategic Discovery** lane right now (§III.3), or is that premature until there's a named future decision to research? Default answer for a new project: no, add it later when you have one.
- Check whether the product has direct end users (§III.4). If yes, ask for 2–4 value-stream stages in order. Separately confirm whether a working agent interacts directly with customers today. Record the agents, “Not applicable at this time” or “Unresolved”. An ordinary interface, planned capability or internal assistant alone does not qualify.
- Who is the one accountable owner for the whole customer-facing journey, if one exists (§III.4's "silence is never delegation" rule)?

---

## Section 4 — Budget defaults (`FRAMEWORK.md` Part II)

Don't ask the user to invent numbers from scratch — propose the framework's defaults and let them accept or tighten (never loosen, per §II.2's "mandatory defaults" rule):

- **Circuit breakers** (§II.2 default shape): report/forecast at 50%, freeze scope at 75%, stop substantive work at 90%, terminate at 100%. Ask: accept as-is, or tighter for this project's risk tolerance?
- **Two-attempt rule** (§II.3): confirm the user understands this applies to every mission by default — no separate setup needed, just flag it now so it isn't a surprise later.
- **Weekly Portfolio Review** (§II.6): ask who attends (should be CEO + Strategy Lead at minimum), then choose a day, local time and IANA timezone. Distinguish this human meeting from the optional automated evidence review configured in Section 9A. Record a proposed meeting until its calendar installation is actually verified.

**Output:** a short "Budget defaults" note — doesn't need its own file; fold it into the Strategy Constitution's Governance section or a short paragraph in the handoff summary.

---

## Section 5 — Git and integration setup (`FRAMEWORK.md` §III.8, `templates/GIT_OPERATIONS_COVENANT.md`)

This is the part with real mechanical setup, not just Q&A. Walk through it in order:

1. **Confirm the repo.** Ask for `<org>/<repo>` (the actual GitHub owner/repo this project will live in) and the integration branch names if they differ from `staging`/`main`.
2. **Confirm names.** You already have CEO, Strategy & Portfolio Lead, and Merge Steward from Section 2, and the product name from Section 0.
3. **Choose three independent settings.** First choose the agent-organization `profile` (`lightweight`, `solo`, or `multi`) based on mission and role complexity. Then ask how many humans can authorize or perform integration, and how many agent sessions each of them runs at once (`FRAMEWORK.md` III.8 has the table):
   - `git_governance.operator_mode: single-human` for one human directing any number of agent sessions.
   - `small-team` for a short, named list of two or more people who each direct agents and each may merge. Ask for the names and for the person who approves changes to that list.
   - `multi-human` when the team is larger, or two people need enforced write ownership of the same scope.
   - `git_governance.agent_sessions: one` if each operator runs one agent session at a time; `parallel` if anyone runs several at once. When unsure, choose `parallel`; it only adds controls.
   - **If multi-human:** continue with the ledger and activation steps below.
   - **If small-team:** use `ledger_url: null`, set `operators` and `operators_approver`, skip the ledger step, and do the activation step. Ask which tracker holds the tickets operators assign themselves to claim work (GitHub issues, Jira, Linear, or similar) and note it in the covenant's Small-team mode section.
   - **If single-human:** use `ledger_url: null`, set `modules.manifest_sync` to `false`, and skip the ledger and governance-workflow setup. To hold agents to the trusted-base covenant anyway (PR template sections, changed-file manifest, candidate-bound review), also set `git_governance.covenant_workflow: true`; the principal still merges.
4. **Create the live Git-work lease ledger** (multi-human only). This is a single pinned GitHub issue that acts as the source of truth for who holds which worktree/branch. Tell the user to create it now — give them this to paste in:

   ```
   Title: Git-Work Lease Ledger
   Body:
   Live authority for Git worktree leases, Merge Steward delegation, and the
   integration queue. See GIT_OPERATIONS_COVENANT.md for the governing rules.
   Pin this issue. Do not close it.
   ```

   Ask the user to pin it and report back the issue number.
5. **Write `.agentic-org.json`.** Optional modules are off by default: `modules.operating_records` installs the operating-records and review scripts, and `modules.conformance` installs the runtime conformance adapter; turn one on only when the product will use it. In single-human mode, `git_governance.covenant_workflow: true` adds the trusted-base covenant (step 3). Copy `.agentic-org.example.json` and fill in the selected profile, operator mode, product, repository slug, remote, branch names, leadership, path policy, and modules. `multi-human` requires the full numeric ledger issue URL; `single-human` and `small-team` require `null`. `small-team` also requires `operators` (two or more names) and `operators_approver`; the other modes reject them. Lightweight may omit `strategy_lead`, `assurance_owner`, path lists, and false optional-module fields; safe defaults apply. Enable `customer_feedback` and `ai_output_discipline` when the interview establishes a need. `manifest_sync` is available only in multi-human mode. `agent_governance` stays enabled.
   **Path policy.** Ask which directories hold code shared by more than one part of the product (common helpers, configuration, schemas, migrations, persistence) and list them in `git_governance.high_risk_paths`, with a trailing `/` for a directory. The covenant counts shared code as high risk, but the checker only flags paths it is given, so an unlisted shared directory becomes a hand classification that is easy to miss. Do not copy another project's paths. The framework's own policy files (configuration, governance and readiness scripts, the covenant, `AGENTS.md`/`CLAUDE.md`, `.github/`) are always high risk and need not be listed.
6. **Run the scaffold.** From a clone of this framework (or the installed plugin's folder), outside the product repository, run `python3 <framework>/scripts/scaffold_framework.py --target <product>` and review its dry-run output with the user. Then run it with `--apply`. It renders placeholders and branch names, installs profile/module-specific artifacts, generates concise `AGENTS.md` links, and records ownership in `.agentic-org.generated.json`. It refuses to overwrite a customized `AGENTS.md` or any other human-edited generated file. In an existing repository, review each conflict against the generated source and pass `--preserve-existing PATH` only when the existing file remains authoritative and satisfies the same control. Add the startup link to a preserved `AGENTS.md` or `CLAUDE.md` yourself. Preserved paths remain human-owned and doctor reports them as manual controls.
7. **Activate governance enforcement in two stages (small-team and multi-human).** The governance workflow cannot securely bootstrap itself from candidate code. First land the workflow, checker, configuration, and covenant under the repository's existing protections without requiring its status. Then open a deliberate pass/fail test PR, verify the base-controlled `pull_request_target` check, and only then make `Git operations covenant` required. Read the activation section in the generated covenant. Single-human mode skips this step.
8. **Validate the installation.** Run `python3 <framework>/scripts/framework_doctor.py --repo <product>`. Fix every reported missing artifact, unresolved placeholder, module mismatch, or generated-file drift. In small-team and multi-human mode, run it again with `--github` after activation to verify both protected branches require the governance check. If manifest staleness is likely, enable `modules.manifest_sync` and rerun the scaffold.

In multi-human mode, complete the generated template's `Authorized scope` and
`Risk and review evidence` sections. Scope authorization is distinct from the
changed-file manifest: refreshing a manifest never expands approval. Bind
review evidence to the exact current head SHA, and record a new decision after
every push. In small-team mode, complete the same two sections; there is no lease
section, and a high-risk pull request records a fresh agent review or another
operator's review before its author merges it. In single-human mode, use the
concise PR template and run local readiness; require a fresh independent
review for genuinely high-risk work.

---

## Section 6 — Customer feedback and happy-path discipline (`FRAMEWORK.md` §III.9, optional)

Ask first: **does this product have direct end users it will get feedback from** (a customer-facing agent organization, per Section 3)? If it's an internal-only tool or pure API, say so explicitly and skip this whole section — don't force it.

If yes:

1. **Confirm names.** You already have the CEO from Section 2 and the product name from Section 0; that's everything the templates need.
2. **Enable the module.** Set `modules.customer_feedback` to `true` (it is off by default) in `.agentic-org.json`, rerun the scaffold in dry-run mode, review the added files, then apply. The scaffold renders the product and leadership placeholders and adds the customer-facing instruction to `docs/coordination/AGENT_STARTUP.md`.
3. **Wire startup once.** Confirm the project's `AGENTS.md`/`CLAUDE.md` points to `docs/coordination/AGENT_STARTUP.md`; do not duplicate all module links in the convention file.
4. **Pick a `pseudonym_namespace`.** A short, permanent, product-specific string (e.g. the product's slug) — tell the user this is a one-way door: changing it later re-pseudonymizes every existing feedback record's `reporter_ref` and breaks continuity with prior weekly reviews. Record it as the default in whatever wrapper script or CI job will call `build_weekly_feedback_review.py`.
5. **Ask about product-specific private-content fields.** Does this product handle anything the generic safety baseline wouldn't already catch (a resume, a health record, a financial document)? If so, note it as an `extra_forbidden_fragments` list to pass to the harness — don't guess; leave it `TBD` if the user is unsure.
6. **Draft the first happy path (optional but recommended).** If the user can describe the first customer journey they care about, fill in one entry of `docs/customer-feedback/HAPPY_PATHS.md` live, marked `status: proposed` — this proves the registry end to end the same way Section 9's first mission packet proves the rest of the framework.

---

## Section 7 — AI-generated output discipline (`FRAMEWORK.md` §III.10, optional)

Ask: **will any mission produce a customer-visible creative surface such as UI,
visual design, generated media, or product copy?** If no, leave
`modules.ai_output_discipline` false and record why. If yes, set it to true,
rerun the scaffold in dry-run mode, review, and apply. Confirm the generated
`docs/design/AI_OUTPUT_DISCIPLINE.md` is linked through
`docs/coordination/AGENT_STARTUP.md`. Ask the owner to name project-specific
AI tells, critic criteria, the required subtraction pass, and the human copy
editor or visual approver. Do not enable this module merely because agents are
used for backend or infrastructure work.

---

## Section 8 — Agent governance (`FRAMEWORK.md` §III.11, mandatory before production)

Explain that this step turns three separate concerns into an operating system:
**policy** defines what agents may do, **process** defines who decides and how,
and **monitoring** detects when production behavior or outcomes depart from the
approved baseline. Do not treat an existing security document or an informal
weekly meeting as a substitute unless it answers every required field below.

Work through one layer at a time; do not ask all questions at once.

1. **Policy.** Ask for the intended agent uses, data it may access, data or uses
   that must be prohibited, retention/deletion boundaries, and actions that
   require a human. Classify low, medium, high, and prohibited uses. Push back
   on “use judgment,” “as needed,” or an exception without an owner and expiry.
2. **Process.** Name the accountable executive, Strategy & Portfolio,
   affected-domain, technical/data, and independent Assurance owners. Ask who
   may approve each risk tier, who may block launch, what escalates immediately,
   and the Governance Board cadence. One person may hold several seats at small
   scale, but the proposer cannot provide their own independent assurance.
3. **Pre-launch assurance.** Define the product-specific red-team or adversarial
   cases, privacy/security/access checks, human-review test, go/no-go owner,
   bounded rollout, stop thresholds, rollback/safe-disable owner, and which
   changes expire the approval. No production launch is approved with these
   required controls left `TBD`.
4. **Monitoring.** For deployed inventory/version changes, input/data drift,
   output/behavior drift, access/tool anomalies, incidents/near misses, and
   outcome audits, ask for the signal, baseline/threshold, cadence, owner,
   evidence location, and mandatory response. Monitoring must cover user or
   company outcomes—not only uptime or average accuracy—and must report
   coverage and denominators.
5. **Incident and audit rhythm.** Set incident acknowledgement/escalation times,
   wire severity to `FRAMEWORK.md` Part V, and choose the independent outcome
   audit cadence (monthly or quarterly). Add governance monitoring to the Weekly
   Portfolio Review and require re-gating after material changes or incidents.
6. **Complete the generated charter.** Fill the policy, decision, control, and
   version tables in `docs/governance/AGENT_GOVERNANCE.md`. Confirm
   `docs/coordination/AGENT_STARTUP.md` links it and the project's
   `AGENTS.md`/`CLAUDE.md` links that startup file. Update
   `docs/governance/AGENT_GOVERNANCE_SUMMARY.md` to match the charter: every
   in-scope agent reads the summary before substantive work and the full charter
   before production use, high-risk changes or exceptions.
7. **Approval state.** Mark the charter `Proposed` until the CEO and independent
   Assurance owner accept their respective gates. Record any open fields and
   state plainly that production use is blocked until all required fields are
   owned and approved; prototype work may continue only inside an explicitly
   documented non-production boundary.

---

### Guided customer-agent evals (independent of the optional mission packet and scheduler)

Apply Section 3 first. Unless confirmed **yes**, omit customer-agent fields in generated packets, skip even the sample exercise and leave customer evals unconfigured and unscheduled. Leave ordinary governance and Section 9A available. Revisit when the first customer-facing agent exists or applicability is clarified. On removal of the last one, stop customer-eval reminders and keep historical evidence.

For eligible products, open [EVALS.md](EVALS.md). Existing adopters can enter here directly after checking applicability. For an existing product, first reuse the [assessment baseline](ASSESS.md) or establish one from authorized real interactions. Preserve existing tooling, permissions and verified steps. An assessment alone does not start adoption.

Ask one step at a time. Explain why, offer a concrete next action using the selected stack, help troubleshoot failures and confirm what the evidence demonstrates before moving on. Save progress in the mission or handoff after each step. Resume at the first outstanding item, rechecking anything affected by changed dependencies.

1. **Choose the journey.** Ask “What should one customer accomplish, and what would be an unacceptable result?” Confirm the current environment, authorized data, owner and spend limit. Offer existing tools, Phoenix locally or hosted, or an offline rehearsal if execution is unavailable. Explain data movement and charges before use. Keep credentials out of chat and records.
2. **Verify tracing.** Help configure the project, collector and instrumentation if missing. Locate an approved session with a known tool call. Check the model and tool spans, order and redaction. If absent, inspect export configuration and flush behavior. Record a safe reference or blocker.
3. **Build cases.** Help sanitize a representative success, a boundary where the tool should stay idle and a recovery. Preserve prior turns and relevant state. Version expected outcomes separately from inputs. Label synthetic gaps.
4. **Verify the evaluator.** Choose one observable check. Show which field it reads. Demonstrate a known pass, deliberate failure and missing evidence classified as unknown. Fix the check if those disagree.
5. **Compare runs.** Within authority, run the baseline and one change on the same frozen cases and rubric. Use a sandbox for tool behavior. A prompt-only experiment cannot verify tool execution. When blocked, record the proposed comparison and limits.
6. **Decide.** Review changed cases, regressions and unresolved outcomes together. Save the decision, independent reviewer where required, next action and regression case. Reuse this evidence in Section 9A if enabled.

**Handoff line per step** — [journey / step] · [verified, rehearsed, blocked or deferred] · [safe evidence ID and versions] · [limits] · [owner, next action and due date]. A rehearsal leaves live verification open.

---

## Section 9 — First mission packet (optional, recommended)

Offer to draft the first mission packet for whatever the user wants to build. Lightweight uses `docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md`; solo and multi use `docs/coordination/MISSION_PACKET_TEMPLATE.md` and the condensed version in `FRAMEWORK.md` Appendix D. Fill it in live, including applicable Git scope and lease fields.

Fill in the mission's **priority rationale** (§II.8): why this now, the method or judgment used, the evidence and its uncertainty, alternatives deferred, and the condition for revisiting it. Two sentences may suffice. Ask for the user's evidence rather than supplying it: never invent user research or present guessed numbers as observations. When the evidence is too thin for the decision, record that and propose the smallest research or manual trial that would settle it.

---

## Section 9A — Optional ongoing evidence review

For eligible projects only, offer automatic customer-agent eval reminders separately from ordinary review. Follow [OPERATIONS.md](OPERATIONS.md) for configuration and verification. For enabled reviews confirm the top-level `customer_evals` in the records bundle (`project_id`, `applicable`, project-wide `stage`, `entered_at` and optional `risk_hold`), local timing and overrides. Explain how stage changes update due dates automatically once enabled. A feature mission never resets the whole product’s cadence. Demonstrate a stage transition and duplicate invocation with disposable state before enabling. Record scheduler and delivery status separately.

Read [OPERATIONS.md](OPERATIONS.md). Explain that the default is advisory: the command inspects local records and prepares recommendations. It cannot fund work, approve its own findings, send messages, or install a schedule. Ordinary application tests and authenticated production gates remain separate.

Ask one group at a time and preserve earlier answers:

1. **Enablement and purpose:** does the owner want a scheduled review now, later, or manual-only? Which decision and record IDs should it inspect? Leave `enabled: false` until the owner has selected the required settings.
2. **Cadence:** choose daily or weekly with an IANA timezone and local `HH:MM`; weekly also needs a weekday (Monday = 0). Alternatively choose a positive interval in seconds. Do not silently select a weekly automation because a weekly human meeting exists.
3. **Ownership and response:** name the review owner, evidence source IDs, threshold/trigger, notification destination and required response, including acknowledgement/escalation expectations. Explain that the supplied implementation persists a local outbox; a destination label alone does not deliver a message.
4. **Limits and authority:** set maximum runtime and cost. The reference command permits only `recommend` and zero paid cost; external collectors, model calls and notification adapters need separately authorized credentials, data and budgets. Explicit blocking gates need their own configured and verified enforcement; an advisory review cannot become an approval.
5. **Create owner records:** use the shared record contract and preserve imported authoritative references. Store operational records in `docs/operations/records.json` and review configuration in `docs/operations/review-config.json`. Record current mission, allocation, pending decisions and evidence freshness. Validate with the documented commands; structural completeness never authenticates an approval.
6. **Prove manual operation:** run `python3 scripts/operating_review.py --records docs/operations/records.json --config docs/operations/review-config.json`. Inspect the state and local outbox, then repeat to verify due-window handling. Use a disposable fixture for expiry/failure/deduplication scenarios, not modified production evidence.
7. **Optional installation:** only after schedule settings, scope, destination, credentials and budget have been selected, install the requested CI or host scheduler adapter following `OPERATIONS.md`. Apply a host timeout, durable state and overlap control. Verify a real automatic run and an independent overdue check before claiming it is operating. No scheduler should be installed merely by completing this interview.

**Output:** configuration plus a handoff note saying **disabled**, **configured but not installed**, **installed but unverified**, or **installed and verified**, with actual run evidence and the owner of outage detection. Record unsupported adapters as open work. A configuration file or calculated next-due timestamp is not proof of a working schedule.

---

## Section 10 — Handoff summary

Close with:

1. A list of every file you created or edited, with its path.
2. Anything left `TBD` and why, including evidence access, unaccepted decisions, review configuration, schedule installation/verification, and production boundaries.
3. The Day-0 checklist from `FRAMEWORK.md` Part VII, marked off against what this session actually completed — call out anything still open (e.g. "Weekly Portfolio Review not yet on a calendar," "Strategic Discovery lane intentionally deferred," or "production blocked pending Agent Governance Charter approval").
4. A one-line reminder: *this is a first draft — Part VI's guardrails exist because even a good-faith setup can drift; revisit Part I only when strategy changes, but run Part II's rhythm every week starting now.*
