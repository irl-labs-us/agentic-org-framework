# Architecture and operational maturity increment

Date: 2026-12-06. Basis: user-supplied AI Dev NYC principles, treated as design
hypotheses, and the inspected working tree at `2734e6b488758023d719c05a63392d5169727b90`.
Local changes already present are part of the assessment baseline, not attributed
to this increment. No quantitative conference claim is used as justification.

## Mission and control boundary

Decision unlocked: can adopters express context, knowledge lifecycle and learning
using the existing mission and record mechanisms without installing more infrastructure?
The user authorized discovery, specification, planning, local implementation and
validation. Codex is the sole writer for this increment. Scope: additions in
`FRAMEWORK.md`, `OPERATIONS.md`, `ASSESS.md`, mission/assessment templates,
`scripts/operating_records.py`, focused tests, scaffold distribution, examples,
README links and this decision/evidence record. Preserve all pre-existing edits.
During initial implementation, no other local agent was assigned work. No live ownership conflict was observed;
the existing active-team and strategy documents describe Danny Desk, not this
framework-maintenance assignment, and remain untouched.

Execution ceiling: one local agent, no paid calls or external services, a 90-minute
local work window and two materially distinct remediation attempts per blocker.
This is a conservative execution bound, not a claim of a human financial grant;
host token use/cost is unavailable. At 50% report evidence and uncertainty; at
75% freeze scope; at 90% stop substantive changes. No execution/runtime, production,
publication, merge, scheduling or constitutional permission change is authorized.
Independent high-risk review and owner acceptance remain required before integration;
local tests cannot provide that approval. Destination owner: requesting human.

The source `AGENTS.md` directs framework edits to README. The Git covenant is a
template for configured multi-human adopters; the source workflow explicitly
exempts `irl-labs-us/agentic-org-framework`. No source `.agentic-org.json`, live
lease registry or adopter charter exists. Do not invent a lease or install an
adopter configuration to make preflight appear green. Retain the current checkout
and report its dirty state; do not recreate it from HEAD and lose local work.

## Phase 0: evidence-based gap analysis

“Implemented” describes portable local behavior, not deployed enforcement.
“Partial” can mean sound guidance exists without a common contract. Missing
deployment evidence is an unknown, not proof of an absent production control.

| Principle | Existing capability | Evidence | Maturity | Confirmed gap / hypothesis | Recommendation | Dependencies | Risk | Priority |
|---|---|---|---|---|---|---|---|---|
| Scoped context / room design | Mission overlays, communication bus, runtime memory isolation | `FRAMEWORK.md` III.5–6, III.13; `scripts/operating_records.py::startup` | Partial | No compact context selection/access contract in mission templates; startup is not a filtered context service | Extend existing missions; no room entity | Charter, mission owner | Context declaration mistaken for access enforcement | P1 |
| Organizational memory classes and effective dates | Owners, provenance, timestamps, dependencies, evidence expiry; reviewed Git history | `scripts/operating_records.py::validate`, `freshness`; `OPERATIONS.md` Records | Partial | Record/updated time lacks explicit effective interval; no validated knowledge classification or supersession relation | Extend evidence data optionally | Existing record IDs and version control | Future/historical evidence used as current truth | P1 |
| Role activation and silence | Narrow lanes, mission start/end, rights, stops | `FRAMEWORK.md` III.2–7, V.4; mission templates | Partial | No explicit participation/silence/tool/context checklist | Extend mission templates and III.14 guidance | Existing role and budget rules | Ceremony for small missions | P1 |
| One accountable writer | Exact writer scope, transfer and conflict stop | `FRAMEWORK.md` V.4; `templates/GIT_OPERATIONS_COVENANT.md`; `scripts/tests/test_git_governance.py` | Implemented | No new locking system needed; record edits expressly single-writer | Consolidate references | Existing work-control mode | Weakening current controls | P0 preserve |
| Simplest execution architecture | Simplicity guardrail, allocation, runtime contract | `FRAMEWORK.md` II.2–3, IV.3, III.13; `scripts/conformance/protocol.py` | Partial | No concise deterministic/single/parallel/sequential/human selection table | Extend III.14, bounded handoff guidance | Role/context contract | Multi-agent overhead without evidence | P1 |
| Evals as product evidence / regression detection | Supplied-output runner, versioned suite/rubric, boundary/recovery categories, hard failures | `scripts/run_evaluations.py::evaluate`; `examples/operations/eval-suite.json`; `scripts/tests/test_operating_end_to_end.py::test_eval_cli_blocks_regression_and_keeps_versioned_evidence` | Implemented | Runner intentionally does not execute applications or subjective judgments | Preserve runner; document trajectory/rubric/blind protocols | Authorized adapter and reviewers | Supplied output mistaken for execution | P1 guidance |
| Failures become learning | Findings, decisions, evaluations, reassessment, recurring review | `scripts/operating_records.py::REQUIRED`; `ASSESS.md` 6; `scripts/operating_review.py::run_review` | Partial | No checked learning payload linking expected/observed behavior to decision and regression evaluation | Extend finding data, not a second incident registry | Evidence/finding/decision/evaluation IDs | Advisory finding becomes blocking by association | P1 |
| Human decision context / continuous improvement | Startup, readiness, approvals, review outbox | `scripts/operating_records.py::readiness`, `startup`; `scripts/tests/test_operating_records.py::test_recorded_approval_is_not_authenticated` | Implemented | File records do not authenticate humans; production evidence remains unverified | Preserve explicit distinction | External identity/deployment controls only if separately selected | Self-approval / autonomous policy editing | P0 preserve |
| Execution trajectories and specialized routing | Trusted tools, bounded protocol, observable tool metadata | `FRAMEWORK.md` III.13; `scripts/conformance/README.md` | Partial | No shared trajectory review rubric; real collector outside scope | Document review of allowed paths and tool choice | Adapter evidence | Sensitive payload/reasoning collection | P1 guidance |
| Observability and economics | Mission allocation, Tier 1/2, seven primary measures, deployed inventory guidance | `FRAMEWORK.md` II.6, III.11, IV.4; `templates/AGENT_GOVERNANCE_TEMPLATE.md` | Partial | Common run correlation and metric denominator guidance incomplete; live instrumentation unavailable | Extend operational guidance; defer collector | Authorized telemetry owner and baseline | Missing values presented as zero / fabricated ROI | P2 |
| Adoption by maturity | Profiles, independent operator modes, application/org assessment, scaffold | `scripts/scaffold_framework.py::desired_files`; `scripts/template_quality.py::check_scaffold_matrix`; `ASSESS.md`; `templates/assessment/ORGANIZATION.md` | Partial | New concerns lack explicit applicable/not-assessed prompts | Extend existing assessment and scaffold | Prior increments | Mandatory maximal adoption | P2 |
| Bounded coordination and independent verification | Two-attempt rule, ancestor revocation, one-use verification, QA independence | `scripts/conformance/fixtures.py`; `scripts/tests/test_conformance.py`; `FRAMEWORK.md` V | Implemented | Circular communication detection not a runtime feature; user need for a new coordinator remains hypothetical | Document visited handoffs; defer coordinator | Real runtime need and authorization | Confusing reference tests with deployment controls | P1 guidance / deferred runtime |
| Comparative architecture gains | Optional decision rehearsal | `FRAMEWORK.md` II.9; mission templates | Partial | No measured benchmark supports expanding architecture | Defer benchmark until a named decision | Comparable cases and whole-workflow costs | Unjustified quality/cost claims | Deferred |

## Phase 1: specification and design decisions

1. Reuse mission overlays and communication bus for context scope. A context
   domain is a logical section/reference with purpose, mission alignment, members,
   allowed sources/tools, exclusions, owner, freshness and handoff/review rules.
   It is neither a new organizational unit nor an authorization service. A shared
   organizational scope includes approved public-to-members policy; narrower
   task scopes include only authorized relevant evidence. Existing trusted
   executors enforce all read/write/export/background boundaries.
2. Add optional `data.knowledge` to evidence records. Existing owner/source/version
   fields remain authoritative. The object requires classification, authority
   reference, access scope, mutability and effective start; optional end, review
   deadline and predecessor reference are validated. Intervals are start-inclusive,
   end-exclusive. Missing legacy metadata is unspecified, never a default grant.
   Recorded times and effective times may differ. Preserve old IDs and Git revisions;
   no temporal database or automatic truth resolver. Reject invalid links and cycles.
3. Add optional `data.learning` to existing findings. Require mission, expected and
   observed behavior, failure class, root-cause statement with observed/hypothesis
   label, impact and resolution state. Evidence stays in existing `data.evidence`;
   owner stays on the finding. Decision and regression references are optional
   while open, required for verified resolution; verified regressions must be
   recorded passed and the corrective decision recorded approved. This checks a declaration, never the truth of a root cause
   or authority of the decision. Merely linking a finding never creates a gate.
4. Retain record schema version 1: additions are opt-in and old bundles remain
   valid. Opting in tightens validation; older validators ignore these extensions,
   so upgrade validator and examples together before relying on checks. Existing
   approval digests naturally invalidate on changed evidence content. Do not
   traverse predecessor/history or learning backlinks as current readiness
   dependencies. Use existing explicit links for current dependencies only.
5. Keep guidance on orchestration, trajectories, blind evaluation and metrics
   technology-agnostic. No new grader, scheduler, trace service, model dependency,
   autonomous policy updater or authenticated approval mechanism.

Current evidence with opted-in knowledge metadata is checked by existing
`freshness`/readiness/review flows: not-yet-effective, ended, or review-overdue
knowledge surfaces an issue. Only selected current dependency closures affect
readiness. A historical predecessor remains structurally retrievable; its expiry
does not invalidate its successor unless explicitly linked as a current dependency.
`--now` is reproducibility/as-of checking over supplied records, not a reconstruction
of what was known then; use the appropriate reviewed Git revision for that question.

## Prioritized implementation and acceptance plan

Lifecycle: Discover → Specify → Plan → Implement → Validate → Document. This
technical lifecycle complements the existing product lifecycle; neither grants
extra funding. Each row is an independently reviewable local increment under
the same writer; no commit absorbs the unrelated baseline.

| Increment | Priority / dependency | Affected artifacts | Acceptance criteria / validation |
|---|---|---|---|
| Assessment and boundaries | P0, first | This record | A–G assessed against exact paths/symbols; baseline and source/adopter limits recorded |
| Scoped context and roles | P1, assessment | `FRAMEWORK.md`, three mission templates, `OPERATIONS.md` | Logical scope, silence, tools, writer, handoff loop and authority guidance; no new entity or permission |
| Temporal knowledge and learning | P1, spec | `scripts/operating_records.py`, focused tests, synthetic example | Legacy fixtures pass; invalid metadata/typed links/cycles fail; effective boundaries and history checked; learning stays advisory; verified declarations need decision and passed regression |
| Evaluation and economics guidance | P1/P2, role/spec | `OPERATIONS.md` | Failure → decision → regression path; trajectory and blind review method; metrics define units/denominators/unknowns, no invented results |
| Adoption and verification | P2, prior increments | `ASSESS.md`, organization assessment, scaffold, README, example README, quality links | Examples structurally validate; installed example/validator run; profile/operator/branch matrix remains idempotent; full tests, compile and diff checks pass |

Review gates remain unchanged. Human review of framework/governance edits before
integration is outstanding. No claim of independent assurance is made by the writer.

## Baseline validation

Read-only discovery inspected branch/history/worktrees, all source instructions,
canonical Parts I–VII, the covenant, operational/adoption documents, previous
implementation plans, record/evaluation/review code and tests. Baseline commands:

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 -m pytest -q`: 162 tests passed (72 + 72 + 18 progress entries).
- `python3 scripts/template_quality.py`: all four checks passed, including 12
  profile × operator-mode × default/custom-branch installations and idempotence.
- `python3 -m compileall -q scripts` and `git diff --check`: passed.
- `python3 scripts/framework_doctor.py --repo .`: failed as expected for an
  unconfigured template source (no `.agentic-org.json`). Not adopter readiness.
- Local PR-readiness with recorded HEAD: failed because `origin/staging` is absent.
  No PR publication is attempted; source workflow explicitly excludes this repo.
- Default Homebrew Python 3.13 lacks pytest. Installed Python 3.12 runs the tests;
  no dependency installation or environment mutation was necessary.

Existing branch: `docs/product-lifecycle-ownership`, two commits ahead of its
tracked branch. Many tracked and untracked local changes predate this task.
Three stale/prunable worktree registrations were observed and left untouched.

## Remaining backlog and risks

- P1: Independent human/Assurance review of this candidate before integration;
  resolve any actual ownership conflict without discarding existing local edits.
- P2: Authorized deployment tests for context denial, restart, tool boundaries,
  circular delegation and real approval identity. Documentation and local record
  tests cannot establish these properties for an adopter.
- P2: Run one bounded live mission using scoped context and learning; measure
  review burden, error recurrence and cost with a baseline before targets.
- P2: Subjective/blind/trajectory adapter and comparable architecture trials only
  after a named owner chooses a decision, cases, rubric and authorized data/budget.
- Deferred: hosted memory, trace ingestion, commercial monitoring, general
  orchestration, predictive models and transactional multi-writer record storage.
  Existing repository-native mechanisms suffice for this increment.
- Unresolved: real pilot acceptance and longitudinal outcomes from earlier plans;
  no synthetic example or new local check closes those commitments.

## Post-change validation

Implemented locally: optional evidence knowledge metadata validation, effective
interval/review freshness issues in existing readiness and advisory reviews,
typed supersession links with cycle detection, optional finding learning
validation, typed mission/decision/regression references and verified-resolution
requirements. Unchanged approval digests invalidate when extended evidence
changes. Historical predecessor and learning relations are not automatically
traversed as current dependencies. Legacy records require no migration.

Implemented as guidance/templates: logical context domains, role activation and
silence, simplest architecture selection, bounded coordination, tool routing,
learning lifecycle, trajectory/blind evaluation methods and metric definitions.
No context resolver, ACL enforcement, blind grader, trajectory runner or telemetry
collector was implemented. No efficacy, cost or ROI improvement was measured.

Files changed by this increment (several already contained unrelated local work):

- `FRAMEWORK.md`: III.14 operating guidance; existing authority rules retained.
- `OPERATIONS.md`: extension contracts, selection limits, learning/evaluation
  methods, evidence correlation and metric semantics.
- `scripts/operating_records.py`: opt-in validation and temporal freshness.
- `scripts/tests/test_operating_maturity.py`: 32 regression/installation cases.
- `examples/operations/learning-records.json` and its existing `README.md`:
  synthetic open learning and upgrade/authority limits.
- `templates/MISSION_PACKET_TEMPLATE.md`,
  `templates/LIGHTWEIGHT_MISSION_TEMPLATE.md`,
  `templates/SINGLE_HUMAN_MISSION_TEMPLATE.md`: proportionate context/role prompts.
- `ASSESS.md`, `templates/assessment/ORGANIZATION.md`: applicable maturity criteria.
- `scripts/scaffold_framework.py`: distribute the new example in installed and
  bundled sources; `scripts/template_quality.py`: include architecture-doc links.
- Root `README.md`: navigation; this architecture record: assessment/spec/plan/results/backlog.

| Check | Baseline | Post-change |
|---|---|---|
| Full unit/conformance/operating/adoption tests | 162 passed | 194 passed in 5.83 seconds |
| New focused regressions | Not present | 32 passed, included in full suite |
| Template quality: JSON/workflows/links | Passed | Passed; architecture-doc link coverage added |
| Scaffold/doctor profile × operator mode × branches | 12 combinations passed | 12 passed, idempotent; new installed validator/example test passed |
| Python compilation / diff whitespace | Passed | Passed |
| Configured source doctor / default staging preflight | Unavailable as source, expected failures recorded above | No configuration or branch fabricated; no publication attempted |
| Live authorization, outcome/cost benchmarks | Not measured | Not measured |

Full suite command: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 -m pytest -o addopts='' -q`.
New tests exercise inclusive start/exclusive end and review deadlines, malformed
metadata, cycles, history retention, unchanged legacy fixtures, approval binding,
typed learning references, declared verified resolution, advisory review status
and a freshly scaffolded validator that rejects premature verification. Existing
end-to-end tests verify passing and deliberately blocked evaluation CLI cases;
existing conformance tests retain budgets, stops, attempts and approval freshness.

Human review of the candidate remains outstanding. No commits, pushes, PRs,
merges, deployments, services, production jobs or schedules were created. Branch
and HEAD remain as recorded above; unrelated tracked/untracked changes and stale
worktree registrations remain intact. The source checkout is intentionally dirty.

Recommended next increment: obtain independent review of the local record and
framework changes, then select one authorized mission to exercise context and
learning with real evidence and a reviewed baseline. Do not expand runtime
infrastructure before that evidence establishes a need.

## Independent agent review and remediation — 2026-12-06

The user subsequently authorized an independent agent review, fixes and relevant
checks while preserving pre-existing work. One independent, read-only reviewer
inspected this increment's code, contracts, guidance and scaffold distribution.
The original agent remained the sole writer; no unrelated source changes were
included. This review supplements, but does not replace, required accountable
human acceptance or authorize integration or production use.

### Review findings

| Finding | Reproduction and impact | Fix and regression evidence |
|---|---|---|
| P2: knowledge dates can overflow UTC conversion | `effective_from`/`review_at` at `0001-01-01T00:00:00+01:00`, or `effective_until` at `9999-12-31T23:59:59-01:00`, escaped validation with `OverflowError` and produced a traceback | Catch UTC overflow in the new knowledge-date validator; six field/range tests and CLI validation/review cases require controlled errors |
| P2: malformed referenced evidence type can crash learning validation | A referenced record with `type: []` or `type: {}` caused set membership to raise `TypeError` after base validation had already detected the invalid type | Use tuple membership for the allowed evidence/evaluation types; four referenced-record tests plus CLI validation/review cases require controlled errors |

The reviewer independently confirmed both defects. The second was first
reproduced by the writer during this review and then confirmed by the independent
reviewer. Both changes are confined to the new extension validator. Existing
approval, runtime, work-control and advisory semantics remain unchanged. No
automated record rewrite, repair or new gate was introduced.

### Review validation

Both P2 findings passed final independent re-review. The reviewer reran **71
relevant tests**, including all **46 maturity tests**, and directly probed the
two malformed-input cases. Validation returns controlled errors and readiness
remains blocked for invalid inputs. No remaining actionable introduced issue
was found within the reviewed scope. The reviewer made no file edits.

The writer reran the complete suite with the Python 3.12 command above:
**208 tests passed in 6.50 seconds**. Template quality passed JSON sources,
workflow syntax, Markdown links and all 12 idempotent scaffold/doctor matrix
combinations. Python compilation and whitespace checks passed. The initial
194-test result above remains the historical implementation result; the review
adds 14 regression cases rather than replacing pre-existing tests.

A pre-review content-hash inventory was compared after remediation. Only
`scripts/operating_records.py`, `scripts/tests/test_operating_maturity.py` and
this review record changed; no inventoried source file was deleted or added.
Pre-existing unrelated work and the branch/HEAD remain intact. No commits,
pushes, merges, deployments, schedules or production changes were made.
Accountable human acceptance and any integration approval remain outstanding.

## Commit isolation and validation — 2026-12-06

The user authorized committing the improvements and review fixes while excluding
unrelated pre-existing work. The operational records, reviews, evaluations,
fixtures and assessment documents extended here were still untracked relative
to HEAD. The commit therefore includes that required operational foundation,
its tests and portable templates alongside this increment. It excludes the
separate configuration/doctor/governance repairs, setup interview changes,
proposal and design guidance, decision-rehearsal example, adopter-specific
strategy/team files, pilot artifacts and unrelated test changes.

For mixed tracked files, committed content was assembled from HEAD plus the
selected sections; no wholesale staging of those working files was used. The
scaffold includes only the operational distribution required by this increment,
with the new example and canonical framework text. Broader installation and
seed-ownership changes remain local. Concrete prior pilot commitments in the
assessment/operations documents remain uncommitted. Working files retain those
pre-existing sections unchanged.

An isolated export of the exact proposed commit passed **178 tests in 4.80
seconds**, all four template-quality checks including the 12-case idempotence
matrix, and Python compilation. This differs from the 208-test mixed-working-tree
result because unrelated uncommitted changes and tests are excluded. These
results establish a self-contained commit without relying on excluded local
files. Historical implementation/review results above describe their explicitly
recorded working-tree baselines.

## Publication against current main — 2026-12-06

The remote target was refreshed to `36b85d524084683e6f67159d0307c435e058cb73`
before publication. It already contains the operational foundation and later
governance, setup and approval fixes. The publication branch applies only the
maturity additions and two review fixes from local commit `089e054` to that
current target. It preserves current readiness and approval logic, scaffold
ownership rules, existing documentation and remote history. No unrelated local
working files or earlier unpushed commits are included. The original dirty
checkout and its existing commit remain intact. Final current-base test and
independent-review evidence is recorded in the pull request.

## Governance startup investigation — 2026-12-06

The run-page annotation identified GitHub's default event policy for public
repositories as the startup blocker. It rejects `pull_request_target` before
job conditions run, including this source repository's intentional job skip.
The historical run could not be retried through the Actions API. See
[GitHub's event-policy guidance](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target)
and [repository policy API](https://docs.github.com/en/rest/actions/policies#create-a-repository-actions-policy).

The user authorized fixing this condition. An independent read-only reviewer
approved a repository-only policy targeting exactly
`.github/workflows/git-governance.yml`, with only `pull_request_target` allowed.
Policy `24967` was created and read back with that scope and active enforcement.
No token permissions, secrets, organization settings, workflow code, checker or
source-repository job skip changed. A fresh PR metadata event verifies the
corrected policy; the old startup-failed runs remain historical evidence.

The fresh [governance run 47687724496](https://github.com/irl-labs-us/agentic-org-framework/actions/runs/47687724496)
started successfully and completed as `skipped`, preserving the explicit source
repository exclusion. The startup restriction is resolved; this skip does not
claim that adopter governance enforcement executed in the template source.

## CodeRabbit follow-up — 2026-12-06

CodeRabbit published one architectural finding: new malformed extension metadata
on unrelated historical/advisory records could block mission readiness and
suppress selected freshness checks. Failed reviews also scheduled a future
deadline that prevented immediate rechecking after correction. Four regression
scenarios reproduced those failures before the fix.

Whole-bundle validation stays strict. Readiness now validates extensions only
within each existing current mission/approval dependency closure; selected
supersession chains retain cycle checks. Base record validation remains global.
Operating Review preserves unrelated extension errors in `diagnostics`, evaluates
other selected freshness evidence even when selected extension metadata is
invalid, and makes failed reviews immediately due for the next bounded host
invocation. Older failed state with a future deadline is also retried. Successful
cadence/deduplication and authorization/approval rules remain unchanged.

The remediation scope adds `scripts/operating_review.py` to the original PR scope
under the user's explicit request to address the finding. No unrelated working
files are included. Final checks and fresh exact-head independent review are
recorded in the PR evidence.

Remediation validation: **301 full-suite tests passed**, including **74 focused
operating tests**. The four pre-fix reproductions now pass, with a fifth test
preserving global base-contract rejection. Template quality passed JSON,
workflow syntax, Markdown links and the current 18 profile/operator/branch
scaffold combinations. Python compilation and whitespace checks passed. The
original dirty checkout remains unchanged; all remediation edits are confined
to this isolated publication worktree.

### CodeRabbit rerun follow-ups

The rerun on `1e5f712` identified four additional recovery/performance/documentation
issues. They were handled together under the same authorized repair scope:

- State snapshots now check serialized bytes, including the final newline,
  against the loader's 2,000,000-byte limit before replacement. Oversized output
  leaves the previous state/outbox intact and removes its temporary file; it
  does not silently truncate diagnostic evidence. Existing evaluation-output
  writers retain their unbounded default behavior.
- Readiness prepares its extension index/history graph once per invocation and
  caches per-record validation across candidate approvals. Validation iterates
  selected records rather than rescanning all records for each approval.
- Malformed current-mission extension metadata marks a review failed and due
  immediately after failed-state persistence, even when configured sources do
  not independently select that evidence. Historical/rejected approvals do not
  poison a valid replacement approval, and ordinary freshness findings remain
  advisory.
- Retry guidance now distinguishes persisted failures from failures before
  replacement. The latter preserve the prior cadence and require bounded host
  retry with `--force` after correcting the cause; an unreadable older state
  still requires owner-reviewed recovery preserving its history where possible.

The mission-only and oversized-output cases failed before remediation; the
pre-persistence timeout reproduction confirmed the documented limitation.
**307 full-suite tests passed**, including tests for readable-state preservation,
recovery, mission-only invalid metadata, and one extension-context preparation
across many approvals with and without knowledge metadata. Template quality,
Python compilation and whitespace checks passed. Exact-head independent review
and hosted rerun results are recorded in PR #30.

### Retained-outbox and shared-history edge cases

The next rerun found retained-outbox capacity, required-approval retry and shared
history traversal cases. The batch adds an explicit owner-invoked
`--archive-outbox PATH` recovery command: it holds the existing state lock,
publishes the unchanged outbox to a new archive without clobbering another file,
then clears only that queue while preserving state metadata/digests. Identical
archives support retry after interruption; differing files and state/lock aliases
are refused. An interruption can leave both copies, never intentionally erase
the only copy. This is process-recovery guidance, not a power-loss transaction
or notification delivery claim. At this stage oversized advisory diagnostics still needed their input corrected;
the authorized follow-up below removes that coupling. Archival specifically
addresses retained-outbox pressure.

Required approval extension errors now drive failed-review retry when no usable
replacement exists. A usable replacement remains valid despite unrelated bad
declarations. Cycle reachability is prepared once in linear graph work, so many
different evidence roots no longer repeat the same historical tail traversal.

**318 full-suite tests passed**. New regressions cover the full-outbox failure
and recovery, preserved deduplication, interrupted archival, existing/racing
archive protection, state/lock/symlink/hardlink aliases, lock overlap, archive CLI,
required-approval replacement, and shared-tail cycle checks. Template quality,
compilation and whitespace checks passed. No governance checker or workflow code
was changed; the existing scoped repository event-policy repair remains in effect.


### Authorized advisory-state and handoff follow-up

The owner explicitly reauthorized one bounded batch after the second repeated
diagnostics-persistence finding, under Framework V.5 (45 minutes, one writer and
one read-only reviewer, at most two remediation attempts, no new permissions or
services). This batch addresses the four minor findings on `1ce1632`:

- Full advisory diagnostics remain in the returned report. Persisted state keeps
  their count and a report-only note, so malformed unrelated metadata cannot
  exhaust state capacity or suppress current findings/notifications. The source
  records remain available for recomputation; report retention is explicit.
- Clearing a nonempty outbox requires an owner-provided handoff reference covering
  every current notice. State records the latest archive's absolute path, hash,
  count and handoff reference, and subsequent reviews preserve it. This is an
  attestation, not authenticated delivery. Consumers must receive pending notices
  before archival, retain older receipts/archives, and explicitly include archives
  in hosted artifacts when needed. Deduplication remains unchanged.
- Recovery guidance checks `overlap` before proceeding and bounds retries. Reusing
  an archive after interruption requires an unchanged outbox; changed queues need
  a new archive after handoff, while preserving the prior copy.

Regression coverage includes advisory expansion beyond 2 MB with and without
prior state while persisting current notices/deduplication, rejected missing or
invalid handoff references, preserved handoff metadata, and changed-outbox retry.
**324 full-suite tests passed**; independent review passed **101 relevant tests**,
including **74 maturity tests**, with no actionable defect. Template quality
(JSON, workflow syntax, links and 18 scaffold/doctor combinations), compilation
and whitespace checks passed. Exact-head and hosted results are recorded in
PR #30.


The final authorized attempt addresses two additional findings on `f18a28c`.
Review invocations must be paused before obtaining a consumer receipt and stay
paused through archival; overlap detection does not freeze the handoff interval.
Generated snapshots reserve 16,384 bytes for the complete serialized handoff
field, while retaining the 2 MB full-file cap. The exact JSON byte delta is
bounded before side effects. Prospective archival output is also checked before
creating an archive; legacy snapshots lacking headroom fail without changing
state/archive and require owner-reviewed restore/reduction preserving evidence.
Same-input retries do not solve legacy capacity exhaustion. Tests cover the
reserved boundary with a small queue, bounded receipts, legacy refusal before
side effects and continued review with handoff metadata.


Final-attempt validation: **328 full-suite tests passed**; independent review
passed **105 relevant tests**, including **78 maturity tests**, with no actionable
defect. Template quality, compilation and whitespace checks passed. The owner
extended verification/publication by 30 minutes without adding remediation
attempts, services or permissions. Exact-head and hosted results are in PR #30.


### Authorized documentation-only hosted recovery clarification

The owner separately authorized one documentation-only attempt (20 minutes,
one writer and a read-only independent reviewer) for the remaining minor finding
in CodeRabbit review 6213095339 on `f0b0f64`. Scope is `OPERATIONS.md` and this
report; no runtime, workflow, service or permission change is authorized.

Hypothesis: explicitly defining the authoritative-state installation prerequisite
resolves the local-versus-hosted recovery ambiguity without claiming a supplied
hosted recovery implementation. The supplied workflow restores cached state and
saves it even after failure; archiving a downloaded copy cannot change that cache.
The recovery instructions now require a host adapter/state owner to install the
recovered snapshot and verify the next restore before hosted invocations resume.
They explicitly state that the supplied workflow lacks that adapter, require
continued pausing or escalation, and preserve original evidence and digests.

Validation gate: documentation quality, unchanged project tests and exact-head
independent review, followed by trusted publication and hosted checks. Results
are recorded in PR #30. This clarification supplies a prerequisite, not a cache
installation adapter or evidence of deployed hosted recovery. Unrelated
pre-existing work remains excluded.
