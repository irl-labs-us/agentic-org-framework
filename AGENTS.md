# Agent instructions for this repo

If the user asks to set up, adopt, or configure the Agentic Organization Framework for their project — or opens this repo after using it as a GitHub template — read `SETUP.md` and follow it exactly: interview the user one section at a time, don't skip ahead, and write the resulting files to the paths it specifies.

For everything else (questions about the framework itself, editing `FRAMEWORK.md`, reviewing the governance scripts), `README.md` is the map of what's in this repo.

## Before every push to a feature PR

Each push resets review. An `approve` decision counts only for the exact head SHA it names, so every new head needs a fresh review. While that review is outstanding, the `Git operations covenant` check still validates the PR's structure, scope, manifest and declared risk class. If those pass, the check is green and a separate `Independent review` status stays pending (yellow). That status turns green once a complete, valid approval for the current head is published. A red covenant check is a real defect: a missing or malformed section, a missing or wrong risk class on high-risk scope, a malformed `Reviewed head SHA`, a scope or manifest mismatch, an invalid review record for the current head, or a `needs-work` or `block` decision for the current head.

1. Finish the work locally first. Run the project's tests and `python3 scripts/check_pr_readiness.py --target-ref <remote>/<integration branch> --recorded-base <full fetched base SHA>`, and fix every problem you already know about before pushing. Push once per review round, not once per fix. Keep the branch linear: to pick up new integration-branch commits, rebase onto it and push with `--force-with-lease`; never merge the integration branch into a feature branch, because the covenant rejects merge commits. Declare `Risk class: high` before the first push when the change is high risk: it touches a policy file (`AGENTS.md`, `CLAUDE.md`, `FRAMEWORK.md`, `.agentic-org.json`, `.github/`, the governance scripts, `docs/governance/`, `docs/strategy/`, `docs/operations/`, `docs/coordination/GIT_OPERATIONS_COVENANT.md` or `docs/coordination/GIT_WORK_REGISTRY.md`) or a path in the project's own list. The full list is `MANDATORY_HIGH_RISK_PATHS` in `scripts/framework_config.py` plus `git_governance.high_risk_paths` in `.agentic-org.json`; the `lightweight` profile defaults that key to `DEFAULT_HIGH_RISK_PATHS`, which adds `AGENTS.md`, `.github/` and other `docs/coordination/` files. Also high risk: any file whose path contains `auth`, `security`, `billing` or `delete` (case-insensitive, e.g. `prototype/author-notes.js`), more than 20 files or more than 1,000 changed lines, or it is a release PR. When this check fails, its message names which rule applied.
2. When a reviewer returns `needs-work` or `block`, address all of the findings in local commits and re-verify. Then push once and request one fresh review of that head.
3. A pending `Independent review` status is not a failure; wait for review as described below. Before acting on a covenant failure, compare the PR's recorded `Reviewed head SHA` with the current head. If no review is recorded, or the SHAs differ, review is pending. (Older checkers reported a stale `needs-work` or `block` decision before the SHA mismatch; that is still pending.) A pending review is not a defect. Do not push again, reuse an earlier approval, or manually rerun checks before an approval is published. Follow the steps below. Only a `needs-work` or `block` recorded for the current head is a real finding; handle it as in item 2.
4. Do not change governance scripts, workflows, `.agentic-org.json` or the covenant to make a failing check pass. If the gate itself seems wrong, report the exact failure and your proposed change to the owner and wait for approval. Policy changes go in their own PR.

## After every agent push to a feature PR

The pushing agent owns the following steps on PR creation and every subsequent push, including rebases, amendments and pushes to drafts. Finish them in the same task without waiting for the owner to ask.

1. Read the owner's approved scope. Load the publisher from the PR's trusted base into a temporary file outside the candidate tree. Run it from the repository checkout using isolated Python. The shell example uses a numeric PR number in `pr` and the repository's configured remote in `remote` (normally `origin`).

   ```sh
   base=$(gh pr view "$pr" --json baseRefOid --jq .baseRefOid) &&
   git fetch --no-tags "$remote" "$base" &&
   publisher=$(mktemp) &&
   git show "$base:scripts/refresh_pr_review.py" > "$publisher" &&
   pushed=$(git rev-parse HEAD) &&
   python3 -I "$publisher" "$pr" --remote "$remote" --base "$base" --head "$pushed"
   ```

   If installing the helper for the first time, use the independently inspected rollout copy after its review, or refresh the manifest directly with trusted Git and GitHub CLI commands. If the branch is behind its target, reconcile the base safely first.
2. Dispatch a fresh, read-only independent reviewer for the exact base and head printed by the command. Provide the authorized scope, full diff, prior findings and test evidence. Request an explicit decision, evidence and remaining limitations. The pushing agent must obtain this review even for drafts. When the head changes, restart at step 1. When the reviewer is unavailable, report the pending review.
3. Record the reviewer's actual result in a temporary Markdown file using the covenant's review fields: risk class, reviewer, reviewer independence, decision, reviewed head SHA, policy/config version from the trusted base, evidence references, decision timestamp and expiry. Publish with `python3 -I "$publisher" "$pr" --remote "$remote" --base "$base" --head "$pushed" --review FILE`. Leave blocked findings visible and resolve them before requesting another review. A new file outside the authorized scope needs a scope decision.
4. After an approval, the publisher waits for the current covenant to pass, reruns older failed covenant checks on that head one at a time, and verifies the results. A repeat failure needs diagnosis. Watch the remaining GitHub checks for the published head. Diagnose failures, repair stale metadata, and verify the final check result. Preserve the PR's draft state and existing merge authority throughout.
