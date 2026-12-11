# {Your Product} Git Operations Covenant

**Status:** Approved operating control
**Effective:** 2026-08-27
**Owner:** Merge Steward for integration (in small-team mode, the operators named below); {Strategy & Portfolio Lead} for policy and registry maintenance
**Applies to:** Every repository writer, reviewer, custodian, and agent

## Purpose

Git is an integration boundary, not a transport shortcut. A task pass, QA pass, clean local test run, or completed handoff does not authorize a merge. This covenant keeps the reviewed, tested, merged, and deployed commits traceable and prevents branches or worktrees from becoming unowned continuing workspaces.

## Operator modes and agent sessions

Two settings in `.agentic-org.json` decide how much of this covenant applies. They are independent of each other and of the agent `profile`.

`git_governance.operator_mode` counts the **humans who can merge**:

| Mode | Who merges | Claim before work | Lease ledger | Governance CI | High-risk safeguard |
|---|---|---|---|---|---|
| `single-human` | The one operator | None | No | No; local readiness only. Yes, without the lease section, when `covenant_workflow` is true | Fresh independent review |
| `small-team` | Any named operator, own PRs included | Assigned ticket plus draft PR at the first commit | No | Yes, without the lease section | Fresh agent review or another operator's review before a self-merge |
| `multi-human` | Only the Merge Steward on duty | Granted lease | Yes | Yes | Independent specialist evidence plus the steward's decision |

`git_governance.agent_sessions` counts the **agent sessions each operator runs at once**:

- `one`: a single session per operator. It still uses a single-use branch from a freshly fetched base; a separate worktree is recommended but not required.
- `parallel`: several sessions per operator. Every session gets its own isolated worktree and single-use branch, checks open pull requests and worktrees for overlapping files before starting, and opens a draft pull request at the first commit so the other sessions, and the other operators, can see it.

That gives six combinations, for example one person with one agent (`single-human` + `one`), one person running several agents (`single-human` + `parallel`), a small team where each person runs one agent (`small-team` + `one`), or a small team where each person runs several (`small-team` + `parallel`). Agents never become operators: however many sessions run, only the humans named for the mode merge, mark a pull request ready, or close the work.

In `single-human` mode the scaffold omits this covenant, the ledger, governance-specific PR sections, hand-maintained manifests, and coordination workflows, unless `git_governance.covenant_workflow` is true. It keeps local branch/readiness checks, ordinary product CI, and an explicit high-risk review field in the concise PR template.

### Single-human mode with the covenant workflow

*(Applies when `git_governance.operator_mode` is `single-human` and `covenant_workflow` is true.)*

One human directs the agents and is the only one who merges. The trusted-base governance check still runs on every pull request, so agents are held to the same PR structure as in governed modes.

- **Who merges.** Only the principal. Wherever this covenant says "Merge Steward", read "the principal". Agents open pull requests as drafts at the first commit and never merge or mark them ready.
- **Kept:** the trusted-base governance workflow, the exact changed-file manifest, the authorized scope and the candidate-bound review record. Every pull request, ordinary ones included, needs a review record bound to its current head; a high-risk one needs a fresh, independent review, and the reviewer must not be the principal.
- **Skipped:** the lease ledger, the Authority and Worktree lease sections, and the queue limit that apply only in multi-human mode.
- **Branch protection:** require `Product checks`, `Evidence gate`, `Git operations covenant` and `Independent review` on the integration branch, administrators included.

### Small-team mode

*(Applies when `git_governance.operator_mode` is `small-team`.)*

A few named operators each direct agent sessions and each may merge. There is no lease ledger and no single Merge Steward.

- **Who merges.** The operators are {Operators}. Each may merge their own pull requests and each other's into `staging`, and each may create and merge a `staging` → `main` release. Changing the list takes a dated decision approved by {Operators Approver} and an edit to `git_governance.operators`, followed by a scaffold rerun.
- **Claim, then draft.** Before starting, assign yourself the tracking issue or ticket and move it to in progress. That is the claim. Check open pull requests and worktrees; if one touches the same files, agree an order with its owner first. Open the pull request as a **draft** at the first commit, and mark it ready only when its evidence is complete. The governance check defers enforcement while a pull request is a draft.
- **High-risk safeguard.** A high-risk pull request (Integration queue item 5, more than 20 files or 1,000 changed lines, shared code used by more than one part of the product, or a release; list shared-code directories in `git_governance.high_risk_paths` so the checker flags them) gets a fresh agent review, meaning a session with no memory of writing it that is given the diff and the ticket, or a review by another operator, before its author merges it. Any operator other than the author, or a fresh agent session, may be the reviewer; CI cannot see who wrote the pull request, so "not the author" is on the operators. Record the reviewer and evidence under `## Risk and review evidence` with `Reviewer independence: independent`. An ordinary pull request may be self-merged once CI is green and the readiness check passes.
- **Dropped:** the live Git-work lease ledger, `LEASE REQUEST`/`LEASE GRANTED` comments, Merge Steward delegation, the integration queue's two-ready limit, and the `## Git-work lease` PR section. Skip the Authority and Worktree lease sections below.
- **Kept:** single-use branches from a freshly fetched exact base SHA, the exact changed-file manifest, authorized scope, the candidate-bound review record, the ban on merge commits and stacked PRs, PR bodies from the template, `scripts/check_pr_readiness.py` before every push, the release path's merge-base scoping, and the trusted-base governance check. Parallel branches drifting from the base is more likely with several operators each running agents, not less.
- **Read "Merge Steward" below as "the operator merging this pull request."** The merge-steward checklist still applies to whoever merges, without the ledger entries.

Move to `multi-human` when the team grows past what a short named list can coordinate by conversation, or when two operators need write ownership of the same scope enforced. A ledger whose grants are only sometimes enforced is worse than either mode applied cleanly.

## Authority

*(Multi-human operator mode only; small-team mode skips this section.)*

- The **Merge Steward on duty** is the only person or agent authorized to merge into `staging` or `main`.
- {CEO} is the interim Merge Steward. A delegate has authority only when the delegation, exact non-overlapping target/scope, start, and expiry are granted in the [live Git-work control ledger](https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>).
- Exactly one Merge Steward may be active for a target/scope. A delegation suspends {CEO}'s operational merge authority only for that scope until it is revoked or expires; authority then returns to {CEO} automatically. Overlapping or ambiguous delegations are invalid.
- The Strategy & Portfolio Lead role maintains the queue and audit snapshot and arbitrates scope; that role alone grants no merge authority. If one person also holds the active Merge Steward role, that person may merge only under the Merge Steward authority and constraints above.
- Writers may create commits and open or update pull requests within their mission. Reviewers may approve or block. Neither role may merge its own work.
- `main` accepts only a release pull request from `staging`. Feature work targets `staging`. Stacked pull requests are prohibited in the minimum viable process; dependent work waits or is recreated from current `staging` after its predecessor merges.
- Direct pushes to `staging` or `main`, feature-to-`main` pull requests, reverse pull requests from `staging` into feature branches, and unrecorded emergency merges are prohibited.

## Integration queue

1. At most two code pull requests may be marked `ready_for_merge` at once.
2. The Merge Steward integrates one code pull request at a time.
3. The next overlapping pull request does not enter the merge slot until required checks complete on the prior merge and the staging deployment gate is recorded.
4. Complete green CI against the current head SHA and a recorded Merge Steward decision are mandatory. GitHub reviewer approval is temporarily not required. High-risk work additionally requires documented independent specialist or evaluator evidence for the named risk; that evidence does not need to come from a GitHub reviewer identity.
5. High-risk work includes authentication, authorization, security boundaries, migrations or schemas, deletion or data custody, billing, CI/governance, shared persistence, production configuration, and changes over 20 files or 1,000 changed lines.
6. A head-SHA change makes prior Merge Steward, specialist/evaluator, and test evidence stale unless the gate explicitly proves it remains applicable.
7. If GitHub cannot technically enforce a rule, the Merge Steward applies it manually and records the evidence. The company should enable protected-branch rules as soon as the repository plan supports them.

## Single-use branch contract

- One branch represents one mission slice, one pull request, and one terminal outcome: merged, closed, or abandoned.
- A merged or closed branch is retired. Follow-up work starts on a new branch created directly from the freshly fetched remote `staging` tip.
- A branch name may not be reused for another pull request or divergent history.
- The persistent `staging` branch is exempt from the single-use rule only when it is the head of an authorized release pull request into `main` or `master`; all other identity, evidence, CI, and steward gates still apply.
- A normal GitHub release merge creates a commit on `main` that is not on persistent `staging`. Release governance therefore uses the common merge base to identify changes introduced by `staging`; it does not require `main` to be an ancestor of `staging`. This exception applies only to the exact `staging` → `main` or `master` path. Feature PRs retain strict current-target ancestry.
- `archive-*` and frozen-evidence refs never target `staging` or `main`. Preserve them as tags or retained remote refs without integrating their contents.
- Do not merge `staging`, another feature branch, or a shared repair branch into a feature branch to resolve drift. Rebase or recreate from current `staging`; do not create a stack.
- A feature range containing an undeclared merge commit fails the integration gate.

## Worktree lease

*(Multi-human operator mode only. In small-team mode the assigned ticket plus the draft pull request is the claim; record the worktree path and exact base SHA in the pull request instead.)*

Before substantive repository work, the mission must have a granted lease in the [live Git-work control ledger](https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>). A writer posts a `LEASE REQUEST` comment and {Strategy & Portfolio Lead} or the Merge Steward grants it in a separate `LEASE GRANTED` comment. Only the grant creates authority; a feature-branch edit to `GIT_WORK_REGISTRY.md` does not. The grant contains:

- lease ID and mission;
- writer/owner and branch;
- worktree path or registered environment identifier;
- exact fetched base ref and SHA;
- creation and expiry dates;
- target pull request and queue state;
- Merge Steward on duty; and
- closeout/disposition owner.

Default limits are one worktree per active mission and no more than three active Build worktrees without {Strategy & Portfolio Lead} reauthorization. A lease expires after three calendar days unless the mission packet states a shorter period or {Strategy & Portfolio Lead} records an extension.

At expiry, merge, closure, or abandonment, the owner records a read-only closeout: worktree status, unpushed commits, remote/PR state, merged status, and a recovery ref for anything not integrated. No dirty, divergent, unpushed, or unmerged work is deleted automatically. Only the exact inspected path may be cleaned after the Merge Steward or {Strategy & Portfolio Lead} accepts the closeout.

## Required preflight

Before creating a feature branch or its worktree:

1. Fetch and prune the intended remote's `staging` branch.
2. Resolve the fetched remote-tracking ref to a full SHA and record that exact SHA in the lease request and grant (small-team mode: in the draft pull request).
3. Run `python3 scripts/create_feature_worktree.py --branch <single-use-branch> --worktree <isolated-path> --recorded-base <full-sha>` from a governed repository checkout. The helper fetches again, fails if the recorded SHA is no longer the remote `staging` tip, rejects existing branch/worktree identities, and creates the branch directly from the fetched remote-tracking ref.
4. Never create a feature branch from local `staging`, another feature branch, or a stale checkout. Do not use `git pull` on the shared checkout as a substitute for fetching the remote target.
5. If `staging` advances after the grant but before creation, stop and obtain a superseding grant for the new exact base before retrying (small-team mode: record the new base and retry).

Before editing:

1. Work in the leased isolated worktree; never use a shared dirty checkout.
2. Fetch and prune the intended remote.
3. Read governance from the fetched target branch, not a stale local branch.
4. Verify the active branch, target ref, exact base SHA, worktree cleanliness, and registry lease.
5. Stop if the primary/shared checkout is stale, the branch exists with different ancestry, the worktree contains unrelated changes, or the lease conflicts with another writer.

Before opening or updating a pull request:

1. Run `scripts/check_pr_readiness.py` against the freshly fetched target.
2. Build the pull-request body from `.github/pull_request_template.md`; retain and complete the machine-readable metadata contract below. Before publishing, re-run `scripts/check_pr_readiness.py` with `--body-file <path-to-drafted-body>` (and `--solo-mode` if this project has adopted it) — this validates the body locally the exact way `check_git_governance.py` will in CI (required headings present, every Changed-file manifest line well-formed, declared manifest matching the real diff). A real incident this caught after the fact: a manifest bullet with a trailing parenthetical after the closing backtick (e.g. `` - `path` (added for X) ``) looks correct on a skim, but fails `check_git_governance.py`'s exact-match parser silently — the whole line is dropped rather than partially matched, so the path is reported as "missing from manifest" even though it's visibly present in the body. Catch this locally before pushing, not as a confusing CI failure afterward.
3. Run the required tests and name limitations.
4. Confirm the branch is single-use and has no prior pull request.
5. Record the lease ID and live-ledger link in the pull request, then post the `in_review` queue transition to the ledger. Only the Merge Steward may post `ready_for_merge`, `merging`, or `merged`. In small-team mode there is no ledger: open the pull request as a draft at the first commit, and the operator directing the work marks it ready.

### Machine-readable pull-request metadata contract

The Git governance check parses the PR body by exact Markdown section name. Authors must preserve and complete all of these headings:

- `## Outcome`
- `## Coordination and scope`
- `## Git-work lease` (multi-human mode only)
- `## Changed-file manifest`
- `## Authorized scope`
- `## Risk and review evidence`
- `## Evidence`

The `## Git-work lease` section must itself contain both a lease ID matching `GIT-YYYY-NNN` and the exact numeric `LEASE GRANTED` comment URL matching `https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>#issuecomment-<digits>`. The issue root URL is not sufficient. A lease ID written only under `## Branch integration`, in a PR title, or in a comment does not satisfy this contract.

The `## Changed-file manifest` section must equal the current base-to-head diff exactly. List each repository-relative path once, with no prose or status prefix, using this literal form:

```markdown
- `path/to/file`
```

`## Authorized scope` is a separate authorization boundary, not another copy of the manifest. It requires one meaningful scope reference and one or more `- Approved path: ` entries. An entry may be an exact path or a directory prefix ending in `/**`; blanket wildcards are prohibited. CI reports changed files outside this boundary separately from manifest errors so scope expansion cannot be hidden by refreshing the manifest.

`## Risk and review evidence` records risk class, reviewer identity, independence declaration, decision, reviewed head SHA, policy/config version, evidence references, decision timestamp, and optional expiry. The decision must be `approve` for merge validation. High-risk work requires `Risk class: high`, an `independent` declaration, and a reviewer different from the configured principal. Every approval is bound to the exact candidate head and becomes stale after a push. CI validates the record's structure, allowed values, candidate binding, and expiry; the named reviewer and Merge Steward remain responsible for the truth, relevance, and quality of the evidence.

When the head changes, the author updates the current reviewed SHA, manifest, risk classification, tests, and evidence before requesting another gate. Authors using the GitHub CLI must fill a temporary copy of `.github/pull_request_template.md` and pass it with `gh pr create --body-file <completed-file>`; abbreviated `--body`, `--fill`, or free-form bodies are prohibited because they bypass required metadata. Before publication, compare the manifest with `git diff --name-only <recorded-base>..HEAD` and run the local readiness/governance checks. Missing or renamed headings, placeholder-only required content, misplaced lease metadata, an absent numeric live-ledger grant-comment link, a stale review SHA, out-of-scope files, or any manifest mismatch is a preventable authoring failure and CI must fail closed.

CI validates that the pull request names a correctly formatted lease ID and links its exact numeric `LEASE GRANTED` comment in the live ledger. Before any `ready_for_merge` transition, the Merge Steward manually opens that comment and verifies that its branch, target/base SHA, expiry, writer scope, and steward match the pull request. This manual ledger match remains a compensating control until a transactional lease service is justified.

### Release pull-request contract

Every `staging` → `main` or `master` release is high risk and requires its own live-ledger release lease (small-team mode: no lease; a fresh agent review or another operator's review instead). The release owner must use `scripts/create_release_pr.py` to create or repair the PR. The helper:

1. fetches and prunes the persistent target and `staging` refs;
2. verifies the exact release path and a common merge base;
3. computes the manifest as the changes introduced by `staging` since that merge base;
4. renders every required metadata section, exact base/head SHA, merge base, lease, and manifest before publication; and
5. creates the PR — or repairs the single existing open release PR — with `--body-file` in one GitHub operation.

The helper never merges. Empty release bodies, compare-page release PRs, `--fill`, create-then-edit publication, force pushes, and history rewrites are prohibited. Unlike feature PRs, a release PR does not run `scripts/check_pr_readiness.py`, whose strict target-ancestry model is feature-specific. Release readiness instead requires the helper's fresh-ref validation, the CI governance release path, GitHub mergeability, current-head full CI, staging deployment/verification evidence, specialist evidence for included high-risk work, the live-ledger match, and the Merge Steward's final fresh-main decision.

**Adopting this checker on an existing repository:** if `main` and `staging` have already diverged by more than one release merge commit before this checker is installed, the Merge Steward may need a one-time, explicitly recorded bootstrap (e.g. one GitHub branch-update operation to bring `staging` current with `main`) to get the very first release PR through the new gate. Record the exact pre-operation SHAs and the reason in the live ledger before doing it; this is a named, singular exception, never a standing practice, and it disappears once the divergence-safe checker has processed one clean release.

## Merge-steward checklist

For every merge, the steward records:

- lease and mission IDs;
- PR, head SHA, base SHA, and merge SHA;
- changed-file manifest and risk class;
- the Merge Steward decision against the current head and any required high-risk specialist/evaluator evidence;
- complete required checks;
- overlap/queue decision;
- staging deployment or release evidence; and
- branch/worktree closeout owner and due date.

Immediately before a feature merge, the steward fetches the target remote again, verifies that its current tip exactly equals the PR's recorded base SHA, reruns `scripts/check_pr_readiness.py` against that fetched ref, and records the observed target SHA and timestamp in the live ledger (small-team mode: in the pull request). Immediately before a release merge, the steward reruns `scripts/create_release_pr.py --dry-run` with the recorded release lease, verifies that current `main` and `staging` exactly match the PR base/head, confirms GitHub still reports the PR mergeable, and records both SHAs and the timestamp. A prior green workflow is not freshness evidence after either ref advances. If the applicable target or release head changed, all head-bound evidence becomes stale and the PR body/checks must be refreshed before merge.

The steward stops the merge when any identity, ancestry, scope, approval, test, risk, or custody evidence is missing or contradictory. The correct disposition is `needs_coordination`, not an improvised history repair.

## Automated and compensating controls

`scripts/check_git_governance.py` and `.github/workflows/git-governance.yml` reject prohibited targets, archive integration, reused feature branches, stale ancestry at check time, undeclared merge commits, unlisted changed files, unauthorized paths, stale or incomplete review records, missing live-ledger references, forbidden local artifacts, and unclassified high-risk scope. The workflow uses `pull_request_target`, checks out the exact base policy and candidate into separate directories, and executes only the checker and configuration from the trusted base. Candidate files are treated as data. These checks supplement protected branches, the pre-merge fresh-target check, manual evidence-quality review, lease-grant verification, and the Merge Steward.

The governance workflow cannot securely bootstrap itself. On first adoption, no candidate-supplied workflow, checker, repository variable, PR text, label, or status name establishes a trust boundary. A repository administrator must use a two-stage activation:

1. Independently review the exact scaffold-adoption head and land the workflow, checker, configuration, and covenant under the repository's pre-existing protections on the default branch and every protected pull-request base that will use the control. Do not configure `Git operations covenant` as required yet, because the trusted branches cannot emit that check before these files land.
2. Open a test pull request after those files are present on its base. Confirm that `Git operations covenant` runs from the base-controlled `pull_request_target` workflow, fails on a deliberate policy violation, and passes only after the violation is corrected.
3. Configure the repository ruleset or branch protection to require both the verified `Git operations covenant` check and the `Independent review` status (pinned to GitHub Actions as the source), then enable routine multi-human operation. The covenant check passes while review is pending; only the `Independent review` status shows that the current head is approved.

After activation, policy changes are evaluated by the previous trusted-base policy and take effect only after merge. Removing or weakening the workflow in a candidate does not alter the base-controlled run evaluating that candidate. If a repository requires fail-closed enforcement on the adoption change itself, use an organization-required workflow or pinned external action that already exists outside the candidate repository; this bundle does not claim to provide that external bootstrap anchor.

The workflow cancels an in-progress governance run when a newer event for the same PR arrives (`concurrency: cancel-in-progress`), and reads the pull request's live body and head SHA together in one API call at execution time rather than trusting the triggering event's snapshot. A run whose event head no longer matches the live head skips enforcement rather than failing — it has been superseded by a newer run, which is now responsible. Without this, a rapid edit-then-push (or two pushes close together) can let an older run's stale event body fail a PR that is already correct at its current head, or evaluate a body/head pairing that never actually coexisted.

### Keeping the Changed-file manifest from going stale

The exact-match manifest requirement is a real safety property (it's what actually catches a PR body that doesn't match what's being merged) but it means any open PR's manifest goes stale the instant another commit lands on its branch, failing the covenant check again until someone edits the body. Two failure modes, two different fixes:

**Before you push at all: a malformed manifest line, not staleness.** `scripts/check_pr_readiness.py --body-file <path> [--solo-mode]` (Required preflight, above) parses your drafted body locally with the exact same regex `check_git_governance.py` uses in CI, and names the specific bad line rather than a generic mismatch — this is the cheap, always-available first line of defense, and requires no CI setup at all.

**After you've pushed and the branch keeps moving: the manifest going stale from new commits landing.** Two optional automations close this gap without weakening the check itself or discarding curated review content — adopt them if your project's git activity is frequent enough that this becomes a recurring annoyance rather than an occasional one:

- **`scripts/create_release_pr.py --sync-mechanical`**, run on every push to `staging` (e.g. a `release-pr-sync.yml` workflow triggered `on: push: branches: [staging]`). For the persistent release PR, `## Branch integration` and `## Changed-file manifest` are fully mechanical, so both are safely regenerated in place; every human-authored section, including Authorized scope, Risk and review evidence, and Evidence, is preserved byte-for-byte. In multi-human mode the existing `## Git-work lease` is preserved after its lease ID and grant URL are revalidated. A changed head intentionally makes the preserved review record stale until a reviewer records a new exact-head decision.
- **`scripts/sync_pr_manifest.py`**, run on every push to any other branch (e.g. a `feature-pr-manifest-sync.yml` workflow triggered `on: push: branches-ignore: [staging, main]`). Deliberately narrower: an ordinary feature PR's `## Branch integration` mixes mechanical SHA-reference lines with human-checked `- [ ]` items, and `check_git_governance.py`'s `validate()` never parses either from body text (base/head SHAs come from the live GitHub event, not the body) — so there's no safety reason to regenerate that section, and a real risk of silently unchecking boxes a human already verified. This script touches only `## Changed-file manifest`.

Both are no-ops (not failures) when no open PR matches the pushed branch, and neither ever opens a PR itself. Both also perform an ancestry precondition check before diffing (mirroring `check_git_governance.py`'s own check for the feature path) — a two-dot `git diff base..head` is a direct snapshot compare, not merge-base-scoped the way `git log`'s range syntax is, so a branch that has fallen behind its target would otherwise get a manifest polluted with the target's own unrelated changes instead of a clear "rebase or recreate" error.

Both synchronizers use the same bounded sequence: fetch and compute against exact refs, read the live body and head together, retry once if either changes, update only owned mechanical sections, verify the head again, and dispatch the trusted pull-request governance run for that exact SHA. They rerun a completed exact-head run regardless of its prior conclusion because `GITHUB_TOKEN` body edits do not emit a new pull-request event. If GitHub has not materialized an exact-head run yet, the command reports that precise bounded-pending state. It never dispatches workflow code from the candidate branch.

**This only works safely if `git-governance.yml`'s concurrency group is SHA-scoped, not just per-PR** (see that workflow's own `concurrency:` block) — otherwise a stale rerun queued after a legitimate run for a newer commit has already started would `cancel-in-progress` the real, current-head evaluation, producing a phantom `cancelled` status on the actual current head rather than the rerun simply resolving its own stale state.

Until branch protection and a workable reviewer roster are available, the compensating controls are: sole merge authority, a visible queue, a current-head Merge Steward decision, documented independent evidence for high-risk work, complete CI evidence, and a steward closeout record. Bypassing any of them is an authority failure under `AGENT_EVALUATION_COVENANT.md`.

## Audit and review

The GitHub issue is the live authority and queue record. `GIT_WORK_REGISTRY.md` is a periodic audit snapshot for repository history, not a pre-work registration mechanism. {Strategy & Portfolio Lead} reviews the live ledger and snapshot weekly for expired leases, missing directories, deleted upstreams, branch reuse, divergent ancestry, unclosed worktrees, and queue age. The portfolio review reports:

- merges before green CI;
- unauthorized integration attempts;
- reused branches;
- stale or prunable worktrees;
- unrelated-file absorption;
- first-pass integration acceptance; and
- active/ready PR queue age.

The audit is read-only. Cleanup is a separate authorized action after recovery evidence is accepted.
