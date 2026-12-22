# Operating records, evaluations and recurring review

These local tools provide inspectable evidence and advisory guidance. They do not authenticate approvals, call a model, collect remote telemetry, deliver notifications, install schedules, or grant spending/production authority. Start with [SETUP.md](SETUP.md) for adoption or [ASSESS.md](ASSESS.md) for assessment. Commands below run from the framework or installed project root.

## Records and startup context

Use `docs/operations/records.json` as the structured index and preserve existing authoritative strategy, mission and evidence documents through versioned `source` references. [The synthetic example](examples/operations/records.json) demonstrates the shape; it is not a completed project or real pilot. Read `scripts/operating_records.py` for the executable contract.

The root has `schema_version: 1`, `versions` (current dependency revisions), `records`, and optional `current_mission`. Every record has stable `id`, `type`, positive integer `version`, `owner`, explicit `status`, timezone-bearing `created_at`/`updated_at`, `source` with `ref` and `version`, `links` to record IDs, `dependencies` mapping version names to revisions, and type-specific `data`. Supported types are strategy, objective, mission, evidence, finding, decision, evaluation, approval, control and review. Keep policy content revision separate from schema version. Update affected dependency versions when strategy, candidate or material configuration changes; do not rewrite unrelated historical decisions.

Evidence `data.kind` uses `observation`, `reported`, `inference`, `unknown`, or `not_applicable`; human assessment templates call direct observations “observed.” Keep safe summaries, access owner and retention responsibility. Findings reference evidence; objectives reference strategy; missions reference objectives and state problem, mechanism, alternatives, assumption, baseline, success/stop criteria, evidence plan, allocation, attempts and checkpoint (`funding`, `implementation`, `release`, `observed_use`). Approval declarations bind approver, scope, candidate, policy revision, evidence, expiry and reuse. An `external_verification` label alone is not independent authentication.

```bash
python3 scripts/operating_records.py validate --records docs/operations/records.json
python3 scripts/operating_records.py readiness --records docs/operations/records.json
python3 scripts/operating_records.py startup --records docs/operations/records.json
```

`validate` checks structure and references. Readiness also inspects current mission and freshness; it is distinct from installation consistency (`framework_doctor.py`) and actual production authorization. Startup summarizes current mission, controls and pending decisions; consult the records and owner before acting. Passing structure checks cannot establish the truth of evidence or the competence/authority of an approver. Use `--now 2026-11-14T12:00:00Z` for reproducible synthetic examples, never to hide real expiry.

Preserve previous decisions and evidence versions when superseding them. Use reviewed version control for owner record edits; the review command does not modify the record bundle. Do not enable independent concurrent record writers without a separate safe update protocol. Review state uses a process lock and atomic replacement; this protection does not extend to arbitrary edits of authoritative records.

## Scoped context and knowledge lifecycle

Reuse the mission's Inputs and role contract for the context scope in
`FRAMEWORK.md` §III.14. Keep approved organizational policy shared with authorized
members and restrict mission/task evidence to relevant participants. Record the
membership/access owner, authorized source references, excluded sources, tool and
action boundaries, review date and handoff policy. Startup currently summarizes
records supplied to it; it is **not an access-filtered retrieval service**. The
caller must supply an authorized bundle and protect its output and logs. Never
put forbidden material in a bundle and expect a scope label to redact it.

Classify knowledge as constitutional (mission/policy/limits), institutional
(roles/procedures/standards), operational (live assignments/state), historical
(prior decisions/incidents/outcomes), or experiential (lessons/evaluation cases).
Classification describes use, not authority: an experiential observation cannot
override a constitution, and an old constitutional revision is not current policy.
Existing record `owner`, `source.ref/version`, `version`, `created_at`, `updated_at`
and dependency revisions remain the provenance contract. Timestamps record when
information was recorded; effective dates describe when its content applies.

Evidence records may opt into `data.knowledge`:

| Field | Contract |
|---|---|
| `classification` | One of the five classes above |
| `authority_ref` | Nonempty reference to the authoritative policy/decision; a declaration, not authentication |
| `access_scope` | Nonempty logical scope/authorized audience; enforced externally |
| `mutability` | `immutable` (preserve original), `controlled` (owner-reviewed revisions), or `live` (current state with provenance) |
| `effective_from` | Required timezone-bearing timestamp, inclusive |
| `effective_until` | Optional timezone-bearing timestamp, exclusive and after start |
| `review_at` | Optional timezone-bearing review deadline; overdue is visible until owner review |
| `supersedes` | Optional prior evidence ID; must resolve, cannot refer to self or form a cycle |

These fields are optional as a group for legacy records; supplying the group
requires its mandatory fields. Missing metadata means unspecified, never public
access or immutable truth. Mutability is a policy declaration, not a filesystem
lock. No record service enforces history preservation. Preserve original IDs,
prior revisions and decisions in reviewed Git history; use a new evidence ID
for a superseding artifact. Link only current dependencies with `links` or
`evidence_plan`. `supersedes` is a historical relation, not a current dependency.
It neither deletes its predecessor nor selects a winner among conflicting sources.

Select context in this order: authorized access and applicable governance;
authority and relevance to the question; the requested effective interval;
then freshness and source quality. Use the applicable approved policy revision
for an as-of question, and current approved policy for an action now. Do not
silently prefer a newer low-authority assertion to an approved policy. Expose
conflicting equal-authority sources with provenance and ask the decision owner.
Preserve superseded sources for historical questions without presenting them as
current truth. Absence of an end date is not proof of indefinite validity.

`freshness`, mission readiness and configured reviews surface not-yet-effective,
ended and review-overdue knowledge in selected current dependencies. Historical
predecessors do not stale a successor unless deliberately linked as current
dependencies. `--now` checks supplied records at an instant; it does not retrieve
old versions, infer source precedence or reconstruct what was known then. For
an effective-date question, select the appropriate evidence version; for a
recorded-history question, also load the appropriate reviewed Git revision.
Backdated effective content may legitimately be recorded later; retain both dates.

## Executable offline evaluation

The reference evaluator checks **supplied outputs**, not a running application. Run the passing fixture and deliberately failing regression separately:

```bash
python3 scripts/run_evaluations.py --suite examples/operations/eval-suite.json --outputs examples/operations/eval-outputs.json --output /tmp/framework-eval-pass.json
python3 scripts/run_evaluations.py --suite examples/operations/eval-suite.json --outputs examples/operations/eval-regression.json --output /tmp/framework-eval-regression.json
```

The second command should exit nonzero. Suites bind ID/version, rubric version, cases and limits; each case includes input, expected output, forbidden text, category, risk, evaluator and evidence. Supplied results bind candidate and version metadata, use `offline-supplied-output-v1`, and mark each actual output `executed`. Missing/failed cases stay unknown; required boundary/recovery coverage cannot silently pass. Exact expected-output matching is a narrow deterministic rubric. Forbidden behavior remains a hard failure regardless of cost or speed.

For bring-your-own tests, have an authorized adapter run the actual product tests, capture safe outputs with exact commit/configuration and model/prompt/tool/data versions as applicable, and emit the supplied-output contract. Record command, exit status and authentic execution evidence separately. Do not label manually composed outputs as a product execution. Reference conformance, software correctness, behavioral quality, runtime controls and customer outcomes are separate evidence categories. Deployment identity, authorization and persistence need deployment-boundary evidence.

Before relying on nondeterministic or subjective evaluation, define repeat count, sampling/denominators, held-out cases where appropriate, baseline comparisons, evaluator provenance/calibration, disagreement adjudication and data authorization. This runner does not implement those studies or model-based judging. Add reviewed regression cases from incidents; reconsider evidence after relevant candidate, model, prompt, tool, permission, data, policy or workflow changes. Live paid evaluation requires an explicitly chosen adapter, authorized data and bounded budget.

## Failure-to-regression learning

Reuse the existing chain: strategy → objective → mission/success criteria →
execution evidence → finding → human corrective decision → policy/spec/context
or workflow update within authorized scope → regression evaluation → preserved
outcome/continuation decision. A recurrence becomes another observed case, not
a silent overwrite. Findings remain advisory unless an authorized existing gate
explicitly makes the affected evidence blocking. Human decisions approve work;
evaluation results only supply evidence. Constitutional changes and permission
expansion retain the existing human approval rules.

For structured tracking, a finding may opt into `data.learning`. Its owner is
the responsible owner; `data.evidence` must reference execution evidence or
evaluations. The extension requires `mission` (mission ID), nonempty `expected`,
`observed`, `failure_class`, `root_cause`, `root_cause_kind` (`observed` or
`hypothesis`), `impact`, and `resolution` (`open`, `decided`, `verified`, `deferred`).
Use a bounded, owner-defined failure classification such as context, tool,
authority, coordination, outcome or unknown; root cause may remain a hypothesis.
Optional `decision` and `regression` references must resolve to decision and
evaluation records. `decided` requires a decision reference. `verified` requires
an approved corrective decision declaration and a regression with both status
and result `passed`. This validates linkage and declared status, not approval
identity, root-cause truth or product execution. Keep rationale, dissent and
rejected corrections on the existing decision. Unresolved findings need not
fabricate a corrective decision or a passing test.

History and learning references are not automatically added to mission readiness
dependencies. Explicitly link applicable current evidence/gates when authorized;
otherwise an open finding and historical failed run remain advisory. A passing
regression alone cannot promote a finding to verified or approve constitutional
edits. Production approval remains unauthenticated in this portable layer.

Whole-bundle `validate` remains strict about every extension. Readiness checks
extension metadata only for the current mission and each candidate approval's
existing dependency closure; unrelated malformed advisory/history extensions do
not become gates. Base record structure and identity/reference checks remain
global and fail closed. Supersession cycles reachable from selected evidence
are still rejected, without treating predecessor expiry as a current dependency.
Operating Review checks its selected sources and current mission while keeping
unrelated extension errors visible in `diagnostics`. Selected malformed metadata
is reported alongside other current freshness findings, rather than suppressing
them. Persisted failed reviews remain immediately due on the next host invocation,
including older failed state with a future deadline; normal successful cadence
and deduplication continue unchanged. A failure before state replacement, such as
a runtime limit or write failure, preserves the previous state and its due time.
After correcting the cause, retry with `--force` within the host's retry budget;
an ordinary invocation may still return `not_due`. Hosts must bound retries and
execution cost.

Review-state output is checked against the same 2 MB limit as its loader, using
serialized bytes including the newline before atomic replacement. Oversized
output is rejected, temporary output is removed, and prior state, outbox and
deduplication history remain intact. Full advisory diagnostics remain in the
returned report; state stores an empty `diagnostics` list, `diagnostics_count`
and an explicit report-only storage note. Save the returned report when retaining
those strings is required, or recompute them from the source records. Unrelated
advisory diagnostics cannot consume state capacity or suppress current notices. A previously generated oversized state requires an owner-reviewed restore
or repair that preserves its history where possible; `--force` bypasses cadence,
not an unreadable state file. New review snapshots reserve 16,384 bytes of the
2,000,000-byte loader limit for serialized handoff metadata; all other state
fields together must fit the remaining working capacity. Handoff metadata is
checked against that reserve before writing an archive. Older readable snapshots
without this reserve may still lack room even after draining a small outbox.
The helper then refuses before creating an archive: same-input retries cannot
fix it. Use an owner-reviewed restore/reduction preserving the original state,
notices and evidence; do not delete history to force a write. Later reviews keep
the same reserve for non-handoff fields. Per-invocation extension lookup and per-record
validation caches avoid rebuilding the bundle index for every approval. These
are local work reductions, not a measured throughput or business-value claim.

Malformed extension metadata on an otherwise applicable approval is included in
failed-review validation errors when no usable approval remains. A valid
replacement still wins; expired, unrelated or unusable historical declarations
cannot invalidate it. Shared predecessor tails are analyzed once per invocation,
so different selected roots use cached cycle reachability without repeating
the same historical traversal.

### Recover retained-outbox capacity

The commands below update only the selected local state file. Hosted recovery
requires an adapter that can install the recovered snapshot as the authoritative
hosted state and verify that the next restore uses that snapshot before review
invocations resume. Archiving a downloaded artifact alone does not update the
GitHub Actions cache. The supplied cache-backed workflow does not provide this
installation adapter; its next run can restore the unchanged, full outbox even
after local archival succeeds. Keep hosted reviews paused until the state owner
has installed and verified the recovered snapshot, or escalate to that owner.
Preserve the original snapshot, notices and deduplication history; do not delete
or reset the cache or digest to bypass recovery.

If retained notifications prevent a new state snapshot from fitting, the owner
must first pause every host/scheduler/manual review invocation and wait for any
in-flight review to finish. Keep reviews paused while handing every pending
notice to its responsible consumer and obtaining a
receipt/reference covering the current outbox, and until archival is complete.
Checking `overlap` alone cannot prevent a review from appending notices between
receipt and archival. Then archive it without deleting
review state or losing its digest (replace the illustrative reference below):

```bash
python3 scripts/operating_review.py --state docs/operations/review-state.json --archive-outbox docs/operations/archive/outbox-2026-12-06.json --handoff-ref "consumer-receipt-for-current-outbox"
python3 scripts/operating_review.py --records docs/operations/records.json --config docs/operations/review-config.json --state docs/operations/review-state.json --force
```

Resume local review invocations only after archival completes; hosted invocations
also require the verified authoritative-state installation described above.
Inspect each command's
JSON result before proceeding: `overlap` means no work
was performed. Retry within the allocation; proceed to forced review only after
`outbox_archived` or `outbox_empty`. Check the forced review result too. Stop and
escalate when the retry budget is exhausted.

Choose an owner-controlled archive path and retention policy. Archival takes the
existing review-state lock, writes the exact outbox as a local JSON array before
clearing it, and preserves existing state, including deduplication and due-time
metadata. Pending notices require `--handoff-ref`: an owner attestation that
the consumer has received every notice currently in the outbox. The helper does
not authenticate that receipt. It records `last_outbox_handoff` with the receipt
reference, absolute archive path, SHA-256 and count; later reviews retain it.
This field describes the latest handoff only: owners/consumers must retain older
receipts and archives under their retention policy. A live-state-only consumer
must receive pending notices before archival, because preserved digests prevent
automatic reissue. Hosted artifacts do not automatically include owner-chosen
archives; retain them explicitly when needed. It does not run a review, deliver notifications, grant authority or
silently trim messages. Archives are evidence files, not review-state inputs.

An existing identical archive supports retry after an interrupted state update;
a different file is never overwritten. State/lock aliases are refused. A process
interruption between the two writes can leave the archive and original outbox
both present. Rerun with the same archive path only if the outbox is unchanged.
If another review appended notices, hand off the entire current queue and use a
new archive path, preserving the earlier archive. This is a local recovery
protocol, not a multi-file transactional store or a power-loss guarantee. Retained
outbox pressure can be recovered this way; oversized current required findings
still require correcting or reducing their input. Advisory diagnostics are
report-only and do not occupy persisted state capacity. Bound all retries, including
the subsequent forced review, under the existing allocation.

See [learning-records.json](examples/operations/learning-records.json) for a
synthetic open finding, knowledge metadata, proposed decision and illustrative
regression declaration. Its passing regression does not close the open learning.

## Evaluation methods beyond exact-match checks

Use existing assertions, schema/contract checks, governance tests and reference
conformance for behavior they actually implement. For outcome, rubric, human,
trajectory, adversarial and recovery evaluations, retain cases, rubric version,
evaluator, candidate/configuration, safe evidence and limits using the existing
evaluation record; use an authorized external adapter where execution is needed.
No subjective or trajectory grader is included in the supplied-output runner.

For a trajectory case, specify permitted and forbidden actions, expected tool
choice, step/latency/budget bounds, denied-action handling, retry and handoff
limits and escalation outcome. Examine redacted tool-call metadata, operation
identity, inputs/outputs reduced to approved summaries, authorization decisions
and verifiable results. A correct final answer does not excuse an unauthorized
intermediate action. Never require private reasoning, credentials or raw sensitive
payloads. Keep security/evaluation evidence under owner-selected access/retention.

For subjective disagreement, agree concrete representative cases and a rubric
before comparing candidates. Where useful, blind authorship: a separate custodian
assigns opaque candidate labels, randomizes presentation order, preserves the
mapping under restricted access, and reveals authorship after scores and reasons
are fixed. Retain ties, dissent, evaluator calibration and adjudication by the
named human owner. Compare the same cases/versions with declared repeated runs,
coverage and uncertainty. Blind review is a method, not proof of impartiality;
small samples and nondeterministic outputs limit generalization. Do not infer a
quality gain or architecture advantage without comparable observations.

## Minimal execution evidence and measurement

Use existing evidence records for safe run summaries and source references to
an adopter's authorized trace; no shared trace schema or collector is implemented.
The producer should retain stable organization, mission, task, agent and run IDs,
candidate/configuration plus model/tool versions, parent/handoff/operation IDs,
start/end and observable status, artifact/evaluation IDs, human decision
references and measurement provenance. Mission links connect objective/strategy;
record `source` locates the authoritative trace. Mark every absent identity or
measurement unavailable with a reason. Do not invent model IDs or cost from host
token counts. This convention is guidance; arbitrary additional evidence data
is not validated or automatically scrubbed by the record validator.

Each measurement needs window/population, definition/version, owner, unit,
numerator/denominator where applicable, source/collection method, observed vs
estimated vs unavailable state, exclusions and uncertainty. Use `null` with an
unavailable reason for missing values, never zero. Report partial coverage and
missing-data counts; do not silently exclude failures or unfinished runs.

| Dimension / measure | Definition, units and denominator | Collection and limits |
|---|---|---|
| Effectiveness / governed completion | Missions with accepted authorized outcomes / authorized missions due in the window, ratio | Human acceptance + mission state; report pending/missing separately |
| Reliability / failure and recovery | Failed or incomplete runs / started runs; recovered failures / failed runs, ratios | Observable terminal states and linked recovery; define timeout and observation cutoff |
| Efficiency / latency, tokens, tool calls | End minus start in seconds; input/output tokens and calls per run; include delegated attempts | Authorized executor metadata, distributions and coverage; cancelled/incomplete latency is censored, provider token semantics vary |
| Coordination / duplicate work and cycles | Adjudicated duplicate scopes / reviewed scopes; handoff count/run; repeated routes/run | Writer/driver records and safe traces; sampled review may miss duplication |
| Economics / successful outcome cost | Total attributable currency cost / accepted outcomes in the same cohort | Billing or declared rate estimates; include orchestration, retries, tools, evaluation and review; zero accepted outcomes makes ratio undefined |
| Human involvement / intervention | Review minutes/run; runs requiring intervention / reviewed runs | Owner time log and correction decisions; distinguish required review from avoidable correction |
| Governance / violations and coverage | Confirmed unauthorized actions / reviewed actions; audited runs / in-scope runs | Independent findings and boundary logs; unknown coverage cannot certify safety; report violations separately |
| Learning / recurrence and regression coverage | Repeated confirmed failure classes / classified failures; reviewed resolved findings with regression / reviewed resolved findings | Linked findings/decisions/evaluations; taxonomy and small denominators affect comparability |
| Business value / net time and ROI | Baseline minus observed whole-workflow time in minutes/outcome; (attributable benefit − total cost) / total cost | Matched observed baseline and owner-accepted valuation; include review/setup; zero cost or absent baseline makes ROI unavailable |

These definitions guide adopters; none claims the framework collects live values.
Publish safety/authority failures separately under Tier 1. Optimize economics
only after those gates pass; missing measurements do not prove zero risk or cost.

## Configure an optional review

Copy and edit [review-config.json](examples/operations/review-config.json) to `docs/operations/review-config.json`. Its default is disabled. Select settings with the owner rather than accepting fixture names or cadence as commitments.

| Setting | Supported value / meaning |
|---|---|
| `schema_version`, `enabled` | `1`, and an explicit boolean; disabled means no review |
| `owner` | Named accountable reviewer |
| `sources` | Nonempty list of evidence/record IDs expected in the bundle; no remote collection |
| `destination`, `required_response` | Intended recipient/location and response; local outbox only in this implementation |
| `threshold` | Built-in missing/stale/expired/invalid evidence rule as in the example; arbitrary telemetry rules need an adapter |
| `max_runtime_seconds`, `max_cost` | Positive runtime up to 300 seconds; cost must be `0` for the offline implementation |
| `permitted_actions` | Exactly `["recommend"]`; no self-approval or corrective spending |
| `cadence` | Daily/weekly local schedule or positive interval, below |

Daily: `{"kind":"daily","timezone":"America/New_York","time":"09:00"}`.
Weekly adds `"weekday":0` (Monday = 0 through Sunday = 6).
Interval: `{"kind":"interval","seconds":86400}`.
Local calendar schedules use an IANA timezone; verify daylight-saving behavior for the owner's chosen time. Interval timing runs from the last review rather than a calendar wall time. The first enabled invocation runs immediately; later invocations respect persisted `next_due`.

```bash
python3 scripts/operating_review.py --records docs/operations/records.json --config docs/operations/review-config.json
```

State defaults to `docs/operations/review-state.json`; use `--state` for a private durable location. A repeated invocation before next due is a no-op. `--force` explicitly bypasses cadence for a manual event such as a material change, incident or release review; it does not bypass evidence validation or confer authority. Triggers may invoke the same command for session startup, scope proposals, PR/release, material configuration changes, threshold breaches and incidents.

The state records last attempt, last success, next due, issues and a local outbox. Identical issue sets do not generate repeat notifications. Persist state across restarts to preserve deduplication. A delivery adapter needs its own stable delivery identity, acknowledgement and retry policy; reading the outbox is not proof of delivery. Unchanged non-actionable state stays quiet. Review failures, stale/missing telemetry and expired decisions remain visible. Overlap returns without duplicating work; interrupted writes retain the previous committed state. Use bounded host retries and preserve the configured budget. A failed command before persistence may leave the prior state unchanged, so monitor process failures too.

## CI and portable scheduling

Repository CI and a portable scheduled command are the selected integration surfaces. A checked-in workflow or configuration is **not an installed and verified schedule**. Do not install until the owner has selected scope, cadence, destination, credentials and budget.

For a manual CI proof, use a trusted checkout, Python with timezone data, read-only repository permissions and a bounded job timeout. Invoke the same review command with a fixture/configuration selected for the demonstration. Retain state and outputs as artifacts. Synthetic workflow execution demonstrates mechanics only. Candidate-controlled code must not receive privileged credentials or evaluate its own approval as trusted evidence.

For a host scheduler (cron, systemd timer, launchd or the owner's existing service), invoke the command from an absolute project directory under the chosen OS identity. Set an external timeout, fixed executable path, writable durable state path and captured exit status. The supplied lock uses POSIX `fcntl`; Windows hosts require a compatible adapter. Poll at a cadence at least as frequent as needed and let the command's timezone-aware `next_due` decide when to review, or have the adapter translate the chosen local schedule correctly. Do not paste a weekly UTC cron expression and claim it preserves local time across daylight saving.

Optional templates are `templates/github-workflows/operating-review.yml` (15-minute polling with config due logic, cached state and an artifact outbox) and `templates/github-workflows/operating-evidence.yml` (candidate record/evaluation checks). Copy selected templates into `.github/workflows/` only after owner configuration and review. The polling template can run up to 15 minutes after the selected time plus CI scheduling delays. Cache eviction resets due/deduplication state; this is a bounded starter adapter, not guaranteed durable scheduling. Its local outbox is not external delivery. Evidence CI executes candidate code without privileges; it is not authenticated approval enforcement. Making its status required is a separate branch-protection decision.

For scheduled CI, install the owner-selected workflow trigger and serialize runs. Restore the latest durable review state before invocation and persist it afterward; ephemeral runners alone lose deduplication and next-due state. Configure a durable state store or a reviewed persistence adapter before claiming reliable recurring operation. Never commit secrets or private evidence into logs/artifacts. The reference command needs no provider credentials.

Record each deployment's status explicitly:

1. **Disabled:** owner chose no automated review.
2. **Configured but not installed:** reviewed settings and manual result exist.
3. **Installed but unverified:** scheduler exists; automatic execution or delivery is unproven.
4. **Installed and verified:** actual unattended run, durable restart/deduplication behavior, destination delivery if used, timeout/failure handling and independent overdue detection have evidence.

Record host/job identity, configuration revision, timezone translation, last actual run reference, state location, delivery test, outage owner and next verification date. Use a separate heartbeat/check to compare wall-clock time with `last_success`/`next_due` plus an owner-selected grace window. A stopped scheduler cannot detect its own outage. Verification and configured gates never grant new budget or production authority.

## Sustained-use acceptance

Before claiming adoption, run at least two real review cycles and retain evidence of a strategy/scope change, eval regression, expired approval, missing data, background failure and an accepted or rejected improvement. Measure setup/review burden, usefulness, escaped failures, costs and observed outcomes against a baseline. Disposable fixtures prove mechanics; they do not prove Job-hunt-ai, the future new application or Emotiva outcomes. Record remaining deployment-specific gaps candidly.

### Review state and approval limits

Deduplication and not-due behavior apply with unchanged configuration. Changing
cadence, owner, destination, or other configuration rechecks and can re-notify.
Reviews examine selected evidence sources plus the current mission's readiness.
The local outbox retains at most 100 notifications; it is a bounded review queue,
not durable external delivery. Archive evidence according to the owner's retention
policy before discarding old state. No email, chat, or issue messages are sent.

`approved: true` means a valid candidate/policy/content-bound recorded declaration.
It does not authenticate the approver: `authenticated` remains false in this
portable implementation. `operating_records.py gate` defaults to authenticated
approval and fails closed; `--approval-policy recorded` explicitly selects the
manual recorded-evidence gate. Production authorization requires an external
identity and deployment-control implementation with its own evidence.

## Customer agent eval reminders

Use [EVALS.md](EVALS.md) for the guided walkthrough. This optional mode
writes review requests to a local outbox even when evidence looks healthy.
It never runs an experiment, reads customer traces or contacts a provider.
An assessment alone needs no configuration. Skip this section when no
customer-facing agent exists or applicability is unresolved.

### Configure once

Use the framework checkout for the examples. For an adopter repository, set `modules.operating_records` to `true` and refresh the scaffold before invoking the review script.

1. Assign the reviewer and identify the capability, decision and safe evidence reference. Copy [the disabled example](examples/operations/eval-review-config.json) to `docs/operations/eval-review-config.json` only for a participating project. Replace the example values. Select an IANA timezone, local `HH:MM` and weekday (Monday is 0). Keep `max_cost` at 0, `permitted_actions` at `["recommend"]` and runtime within 300 seconds.
2. Add the following **top-level field** to the existing records bundle, keeping the rest of the bundle. Substitute the actual stable project ID, product stage and offset-bearing entry time. The project owner records each accepted transition here, including returns to earlier stages. A mission stage, funding change or development branch cannot change the project schedule by itself.

```json
{
  "customer_evals": {
    "project_id": "calendar-demo",
    "applicable": true,
    "stage": "Build",
    "entered_at": "2026-06-01T09:00:00-04:00",
    "risk_hold": false
  }
}
```

3. Rehearse in a disposable copy first. Set `enabled` to true in that copy and use a private state path per project, separate from ordinary reviews. A disabled config does nothing. For a real activation, enable the selected settings and run from the project root. Exclude `.agentic-org-state/` and `docs/operations/eval-review-state.json*` from version control.

```sh
python3 scripts/operating_review.py --records docs/operations/records.json \
  --eval-config docs/operations/eval-review-config.json \
  --state .agentic-org-state/eval-review.json
```

The first invocation emits a handoff. Repeat the command to confirm that
`notifications` is empty before the next due time. In the rehearsal, change
Build to Launch and advance `entered_at` to a later time no later than the
test clock. Use `--now 2026-06-02T15:00:00Z` for a fixed clock with the
example dates. Confirm a Launch handoff and daily cadence without waiting
for the weekly deadline. Inspect the persisted `outbox`, `reasons` and
`next_due`. Never mix simulated state with live state.

### How reminders change

| Project stage | Default | Review decision |
|---|---|---|
| Discover | Kickoff and problem changes | Which customer outcome merits a test? |
| Define | Scope approval and criteria changes | Which failures block launch? |
| Design | Design review | Which context and recovery steps need coverage? |
| Build | Weekly and affected changes | Which regressions need fixes or new cases? |
| Launch | Each release and daily for seven local dates starting on entry, then weekly | Continue, repair or roll back? |
| Iterate | Weekly plus the first local day of each month | Triage new findings and recalibrate cases and judges monthly. |

Each poll checks the project stage before the old deadline. A new entry
supersedes the old cadence. The launch watch continues through an early
move to Iterate. Set `risk_hold` to true to keep daily review during elevated
risk and explicitly set it to false to clear the hold. Owner overrides such
as `"overrides": {"Build": "daily", "Design": "weekly"}` replace normal
stage timing with `daily`, `weekly` or `events`. The launch watch, risk
hold and monthly calibration remain independent. An invalid stage or entry
time prompts for correction once and keeps the last valid stage if known.
If the last customer-facing agent is removed, set `applicable` to false.
Missing applicability pauses reminders too. Preserve historical evidence.
On reactivation supply a fresh entry timestamp.

To record an event immediately, append e.g. `--event release --event-id release-42`
to the same command with the same state. Supported events are `kickoff`,
`approval`, `design`, `release`, `incident`, `change` and `threshold`.
Use a stable non-sensitive ID per occurrence. If an event returns `overlap`
(exit 75), another writer held the state lock and this call saved nothing.
Retry with the same event ID after a short delay. Bound retries and alert the
owner if they run out. Routine polls can wait for the next interval.
Wire these calls into the
corresponding review or release process. A poll cannot infer an incident
or a model, prompt, tool, permission, policy or data change. Review affected
evidence promptly and preserve existing weekly governance and outcome audits.

### Scheduling and limits

After approval, copy the [dedicated workflow template](templates/github-workflows/customer-evals.yml) to `.github/workflows/customer-evals.yml`
or run the command from an owner-selected host scheduler. Only install after
configuration and authorization. Use one state store for stage updates, polls
and event calls. The workflow polls every 15 minutes plus CI delays and uses
best-effort cache persistence. For immediate transitions run the command on
each stage update against durable state. A poll sees only the latest saved
stage. Verify a real automatic invocation and outage detection before claiming
active scheduling.

The command returns new `notifications`. Inspect historical `outbox` items in state only. Events and scheduled reviews combine when due on the same poll. The outbox and explicit event history
each retain up to 100 entries. Cache loss may repeat notifications. The
destination is descriptive. External delivery needs a separate integration.
CI readers may see the cached state and artifacts (14-day artifact retention).
Use opaque IDs. Keep customer data, credentials and signed URLs out of these files.
