# Selective upgrades and legacy maintenance

Use a verified framework release or commit. Record the source revision and existing
generated ownership hashes before adoption. Review a dry run in an isolated copy.
Stop on a configuration mismatch, a locally modified file or unexpected ownership
loss. Verify all affected modes, run the doctor, repeat the upgrade to confirm it
is idempotent and rehearse restoring the matched previous installation. Keep
project safeguards and local instructions. Only the owner can approve adoption.

The shared core contains path risk classification, readiness and the engineering
standards. Product releases can proceed on a verified baseline independently.
An applicable safety, security or approval-integrity defect still blocks release.
The [product workflow](templates/PRODUCT_WORKFLOW.md) and its synthetic example
are optional, offline guidance. They add no service or required check.

For new single-human work, compare evidence only after confirming there is no
inherited decision history and all earlier objections have been reconciled.
A replacement branch or PR is not a clean start. Keep the comparison disabled
for in-flight migrations and governed projects. Never clear a legacy record by
editing its text or switching providers. Roll back by disabling the optional
comparison and preserving current checks and objection history.

For small-team and multi-human installations, the covenant and writers remain
supported for maintenance. Preserve their approval records. In PR prose use
fenced examples for multiline code containing HTML comment markers. Legacy
automation deliberately stops on ambiguous input. Regenerate the shared legacy
parser copies from trusted framework source with
`python3 -IS scripts/sync_review_parser.py`. Review the diff and run the drift test.

# Single-human repositories can keep the covenant

A new `git_governance.covenant_workflow` setting lets a single-human
repository run the trusted-base covenant: the governance workflow and
scripts, `GIT_OPERATIONS_COVENANT.md`, a single-human covenant PR template
and the git-governance, authorized-scope and candidate-bound-review
controls. It defaults to `false` in single-human mode and is always on in
small-team and multi-human mode.

If your single-human repository kept `.github/workflows/git-governance.yml`
on purpose, set `covenant_workflow` to `true`: the doctor stops reporting
"must not install coordination workflow", and the scaffold manages the
covenant files. Your preserved PR template stays yours. Setting the key
changes the policy revision; repositories that don't set it keep theirs.

Opting in also:

- makes matching, previously unowned governance files framework-owned, so
  removing the key later plans their removal;
- sets `core.hooksPath` on `--apply` so the local governance preflight runs;
- requires a review record bound to the current head on every pull request,
  ordinary ones included;
- calls for branch protection on the integration branch requiring
  `Git operations covenant` and `Independent review`, as well as
  `Product checks` and `Evidence gate`.

`modules.manifest_sync` stays unavailable in single-human mode.

# Optional modules are off unless you turn them on

Two new switches in `.agentic-org.json` default to `false`:

- `modules.operating_records`: `scripts/operating_records.py`,
  `scripts/operating_review.py`, `scripts/run_evaluations.py`, the operating
  workflow templates, and the seed `docs/operations/records.json` and
  `review-config.json`.
- `modules.conformance`: `scripts/conformance/` and
  `scripts/tests/test_conformance.py`.

The scaffold also stops copying `examples/` and `templates/assessment/` into
product repositories; they stay in the framework as reference.

**Before upgrading**, run the scaffold's dry run. A `BLOCKED` line names a
script that a workflow, build file, shell script or remaining Python import
still uses, and `--apply` refuses to proceed while any remain; the doctor
reports the same. For a module script, set the named switch to `true`. For a
file the framework no longer ships (such as an in-repository
`scripts/framework_doctor.py` left from before the clone route), remove the
reference, or keep the file as your own with `--preserve-existing`. A retired
framework test (under `scripts/tests/`) depends on framework files the upgrade
removes, so delete the CI step that runs it rather than keeping it.
`BLOCKED` lines can appear in rounds: keeping one file can reveal another it
imports, so rerun the dry run until none remain. Removing an active workflow
the framework never shipped (one your repository added, even if an earlier
scaffold recorded it as generated) is also `BLOCKED`, since that can drop a
required check or gate: keep it with `--preserve-existing PATH`, or confirm removal with
`--allow-remove PATH`. The scripts a blocked workflow runs stay protected.

Your `records.json` and `review-config.json` are seed-once and never removed,
though the manifest no longer lists them. `docs/operations/CURRENT_CONTEXT.md`
is also seed-once, so delete its `operating_review.py` line if you leave the
module off. The policy revision changes on upgrade even if you edit nothing,
because the configuration now records the two new switches.

# Dollar budgets and a customer-only evidence ledger

Rerunning the scaffold adds two seed-once files and keeps your `NOW.md`:

- `docs/operations/EVIDENCE_LEDGER.md`: one six-field row (date, anonymized
  source, what they did or said, journey, decision, next step) per real
  customer observation. The doctor checks format: it rejects a row with a
  missing field, an invalid date or an email address. It also screens the
  source for obvious non-customer labels (a build chat, an AI agent, a persona,
  a rehearsal, the founder) and asks you to review those rows; it cannot tell
  whether a source is a real customer, so that judgement stays with a person.
- `docs/operations/DECISIONS.md`: build-chat requests and the principal's own
  decisions, which are not customer evidence.

Move existing records accordingly: copy each real customer observation from
your feedback JSONL into the ledger, and each `build_chat` record into
`DECISIONS.md`. A `beta_walkthrough` goes in the ledger only if a real
customer ran it; one the team ran is a rehearsal and stays in the mission that
ran it, labeled as such. Synthetic records go in neither. The richer feedback record and
its harness remain available for products with an in-app feedback pipeline.

`NOW.md` is preserved, so add its budget block by hand (copy the `## Budget`
section from `templates/NOW_TEMPLATE.md`), set the allocation in US dollars,
and have a person enter spend to date from the agent tool's usage report at
each handoff. Until the block exists the doctor reports the budget as
unconfigured. It then reports, but does not enforce, the checkpoint the
entered spend has reached; amounts it cannot read as US dollars (such as
`400k` or `USD 400`) are reported rather than guessed. A mission with no dollar
allocation does not start (`FRAMEWORK.md` §II.1).

# Product repositories no longer carry a copy of the framework

Rerun the scaffold from a current clone of the framework (or the installed
plugin's folder), not from the copy inside your repository:

```bash
python3 <framework>/scripts/scaffold_framework.py --target .          # review the REMOVE lines
python3 <framework>/scripts/scaffold_framework.py --target . --apply
python3 <framework>/scripts/framework_doctor.py --repo .
```

It removes, when unedited since the scaffold wrote them, the
`.agentic-org-scaffold/` bundle, `FRAMEWORK.md`, `OPERATIONS.md`, `ASSESS.md`,
`MIGRATIONS.md`, `scripts/scaffold_framework.py`, `scripts/framework_doctor.py`
and `scripts/tests/test_agentic_org_framework.py`. An edited copy is reported
as a conflict, and `--apply` then writes nothing: move any local change into
your own documents and delete the file, or pass `--preserve-existing PATH` to
keep it as yours (the scaffold then stops tracking it). Edits made inside the
old `.agentic-org-scaffold/` bundle no longer affect what is generated. The generated `docs/coordination/AGENT_STARTUP.md` links the
specification in the framework repository, and `.agentic-org.generated.json`
records the version and hash of the specification it was generated from.
Product checks, the evidence-gate checker, `scripts/framework_config.py` and
any governance checker your operator mode uses stay in your repository, because
your CI runs them.

A repository created from the GitHub template still holds the framework's own
source files, which the scaffold never owned, so the upgrade leaves them. Once
the scaffold and doctor are removed, these break a bare `pytest`: delete
`scripts/template_quality.py`, `scripts/build_plugin_skills.py`,
`scripts/install_skills.py`, and every test in `scripts/tests/` except
`test_conformance.py`, or remove `scripts/tests` from `testpaths` in
`pyproject.toml`. Also delete `.claude-plugin/`, `.codex-plugin/`,
`.agents/plugins/` and `skills/`, which make your repository advertise itself as
the `agentic-org` plugin, and `templates/`, `examples/`, `SETUP.md` and the
framework README if you no longer need them.

# One-page governance summary and the Claude Code plugin

Rerunning the scaffold adds a seed-once
`docs/governance/AGENT_GOVERNANCE_SUMMARY.md`. Agents now read that page before
substantive work, and the full charter before production use, a high-risk
change or a policy exception, or whenever the summary does not settle a
question (`FRAMEWORK.md` §III.11). This narrows a policy, so the principal
approves it:

1. In `docs/governance/AGENT_GOVERNANCE.md` (kept as the owner wrote it),
   replace the closing paragraph that begins "Before substantive work, each
   agent confirms it has read the current charter" with the new paragraph from
   `templates/AGENT_GOVERNANCE_TEMPLATE.md`, and record the change as a new
   charter version in its version table. Until then the charter, which governs,
   still requires the full read.
2. Copy the charter's product-specific prohibited rows into the summary, set
   "Charter version summarized" and keep it current with each charter version.
   The doctor reports the summary as unconfigured until its version is set.

Install the skills to give agents the specification on demand: the
`agentic-org` plugin in Claude Code, or
`python3 scripts/install_skills.py --dest <skills folder>` for Codex and any
other agent that reads a skills folder (see README, "Install the skills in any agent").

# Shorter startup reading

Rerunning the scaffold regenerates `AGENTS.md` and
`docs/coordination/AGENT_STARTUP.md`. Agents now read the strategy, `NOW.md`,
the current context and the agent governance charter at startup (plus the
covenant and lease registry in governed modes), follow a short "Always" block
(Appendix E handshake, two-attempt stop, budget checkpoints), and open other
parts of `FRAMEWORK.md` and `docs/CONTROL_MATRIX.md` by task. Keep
`docs/operations/CURRENT_CONTEXT.md` short: it is read by every session.

# Single-human repositories: branch protection and product checks

Single-human mode now generates a short pull-request checklist in `AGENTS.md`
instead of the covenant's review-record ritual, stops installing
`scripts/refresh_pr_review.py`, and installs a seed-once
`.github/workflows/product-checks.yml` in every mode.

After applying the scaffold:

1. Replace the configuration step in `.github/workflows/product-checks.yml`
   with the product's test and lint commands. Until then the check fails on
   purpose, and `framework_doctor.py` reports it as unconfigured. An existing
   file at that path is kept; its job must be named `Product checks`, or a
   required check of that name never reports.
2. Protect the integration branch so `Product checks` and `Evidence gate` must
   pass before merge, for example:

   ```sh
   gh api -X PUT repos/OWNER/REPO/branches/BRANCH/protection --input - <<'JSON'
   {"required_status_checks": {"strict": false, "contexts": ["Product checks", "Evidence gate"]},
    "enforce_admins": true, "required_pull_request_reviews": null, "restrictions": null}
   JSON
   python3 scripts/framework_doctor.py --repo . --github
   ```

   `enforce_admins: true` keeps an agent running with an admin token from
   merging past failing checks. Branch protection does not limit who merges;
   that stays the principal's job by agreement.

3. If the repository inherited the covenant from the GitHub template, remove
   what single-human mode no longer uses: `.github/workflows/git-governance.yml`,
   `docs/coordination/GIT_OPERATIONS_COVENANT.md`,
   `scripts/check_git_governance.py`, `scripts/create_feature_worktree.py`,
   `scripts/create_release_pr.py`, `scripts/refresh_pr_review.py`,
   `scripts/governance_preflight.py`, `.githooks/pre-push` and the preflight
   hook entries in `.claude/settings.json`; then run
   `git config --unset core.hooksPath` in each clone. Remove `Git operations
   covenant` and `Independent review` from required checks if they were set.
   The doctor already reports an inherited covenant workflow as an error in
   single-human mode. If the scaffold reports `CONFLICT` for
   `scripts/refresh_pr_review.py` because the installed copy was edited,
   delete it and rerun the scaffold.

High-risk changes still get a fresh-context review before push. New single-human
PRs link the native review on the `Review evidence link` line. Leave existing PRs
and old objections intact. A link cannot grant approval.

# Upgrading to the evidence gate

The `evidence_gate` module is on by default, including for configurations that
omit it. Rerunning the scaffold installs `docs/operations/NOW.md` (seed-once, so
owner edits are kept), `scripts/check_evidence_gate.py` and
`.github/workflows/evidence-gate.yml`, and adds an `## Evidence gate` section to
the generated pull-request template.

After applying:

1. Set `Current gate:` in `docs/operations/NOW.md` to a short id and describe the
   evidence that opens it. Until a gate is set, every pull request needs an
   override approved by the principal.
2. Merge the adoption pull request with an override (reason: adopting the
   evidence gate). The workflow skips its check until the checker exists on the
   base branch.
3. Optionally add `Evidence gate` to the base branch's required status checks.
4. The content-derived policy revision changes, because the configuration now
   includes `modules.evidence_gate`. Refresh `Policy/config version` on open
   pull requests with `python3 scripts/framework_config.py --repo .` from the
   upgraded base, and re-issue operating approval records that pin the old
   revision. This is a policy change, not a mechanical update.

To opt out, set `"evidence_gate": false` under `modules` in `.agentic-org.json`
and rerun the scaffold. The section, workflow and checker are then not
generated; remove previously installed copies yourself. If `Evidence gate` is a
required status check, remove it from branch protection first, or pull requests
wait for a check that never reports.

# Upgrading to operational framework 0.2

Review changes against the installed source version and keep a Git commit or
backup of configuration, generated manifest, owner records, and scripts first.
Run the new release's scaffold from its source checkout against the adopter:

```sh
python3 /path/to/new-framework/scripts/scaffold_framework.py --target /path/to/adopter
python3 /path/to/new-framework/scripts/scaffold_framework.py --target /path/to/adopter --apply
python3 /path/to/adopter/scripts/framework_doctor.py --repo /path/to/adopter
```

Review the dry run before applying. Customized generated files remain conflicts;
review equivalence before using `--preserve-existing`. Existing governance and
strategy documents become seed-once owner records and retain edits. New operational
records start empty and scheduling disabled. Example approvals are synthetic and
must never be copied as real authorization. Keep decision history in version
control; increment record versions and preserve prior approved snapshots.

The generated manifest retains schema v1 compatibility and adds seed ownership
and the specification digest. The source bundle supports offline reruns; upgrades
must invoke the new release's scaffold, not the installed old bundle.

Configured Git review records now use a content-derived policy revision. Reissue
review evidence against the trusted base configuration using
`python3 scripts/framework_config.py --repo /path/to/trusted-base`. A previously
recorded schema label alone will fail; updating the label is a review decision,
not a mechanical manifest-sync operation. Framework policy paths are always high
risk, even when custom path lists omit them.

The default `high_risk_paths` no longer include `backend/` or `supabase/` paths
carried over from the first pilot. Every `lightweight` configuration that omits
`high_risk_paths` resolves to the new defaults and so gets a new policy revision on
upgrade, even with no other change; reissue review evidence. Add the old entries
explicitly if they still apply. The always-high-risk
policy paths now also cover the readiness, worktree, release and manifest-sync
scripts and the Git covenant and registry; this does not change policy revisions.

Opt-in workflows live under `templates/github-workflows/`. Scheduling requires an
owner-selected cadence and explicit workflow/scheduler activation. Preserve review
state across portable invocations. GitHub cache is best effort; eviction can cause
a fresh review and repeated findings, and GitHub schedule delays are possible.
The persisted outbox and artifact are evidence outputs, not external notifications.

To roll back, restore the reviewed pre-upgrade files and manifest together from
backup/version control. Preserve newer owner decisions and review evidence as a
separate archive. Do not reuse an old approval for a changed candidate or policy.
Production approval remains outside the portable record checker: it cannot
verify an approver's identity or deployed execution boundaries.

## Pending review is no longer a failed check

The `Git operations covenant` check now fails only on real defects. When a PR is
well formed but has no approval recorded for its current head, the checker exits
78 and the workflow publishes a pending `Independent review` commit status instead
of failing; the status turns green once an approval for that exact head is
published. The workflow therefore needs `statuses: write`. Adopters that require
the covenant in branch protection must also require the `Independent review`
status, or an unreviewed PR will look green; `framework_doctor.py` reports the
missing context. Covenant failures for merge commits and for undeclared high-risk
scope now name the offending commits or the reason the scope is high risk.

## Local governance preflight

`scripts/governance_preflight.py` runs the trusted base's covenant checker before
GitHub does. `.githooks/pre-push` blocks a push the covenant would reject (merge
commits, a branch behind its base, forbidden files, a reused branch, or an open
PR whose scope or risk class no longer matches). `.claude/settings.json` turns on
the hooks at Claude Code session start and checks `gh pr create`/`gh pr edit`
bodies before they reach GitHub. After upgrading, run
`python3 scripts/governance_preflight.py install` in each clone (scaffold
`--apply` does this for the target). If the project already has
`.claude/settings.json`, the scaffold keeps it; merge the two hook entries into it
(`framework_doctor.py` reports when they are missing). `install` never replaces a
different `core.hooksPath` (husky, lefthook, ...); call
`python3 scripts/governance_preflight.py pre-push "$@"` from that hook instead.
The scaffold installs the preflight only for governed operator modes; a
single-human project that keeps the covenant workflow by choice copies
`scripts/governance_preflight.py`, `.githooks/pre-push` and `.claude/settings.json`
by hand. A pending review is
never blocked; tool or network problems warn and allow, so the hosted check stays
the enforcement point.
