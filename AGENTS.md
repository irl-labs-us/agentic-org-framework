# Agent instructions for this repo

If the user asks to set up, adopt, or configure the Agentic Organization Framework for their project — or opens this repo after using it as a GitHub template — read `SETUP.md` and follow it exactly: interview the user one section at a time, don't skip ahead, and write the resulting files to the paths it specifies.

For everything else (questions about the framework itself, editing `FRAMEWORK.md`, reviewing the governance scripts), `README.md` is the map of what's in this repo.

## After every agent push to a feature PR

The pushing agent owns the following steps on PR creation and every subsequent push, including rebases, amendments and pushes to drafts. Finish them in the same task without waiting for the owner to ask.

1. Read the open PR and the owner's approved scope. Run `python3 scripts/refresh_pr_review.py PR --head FULL_PUSHED_SHA` in the repository checkout. Use the configured remote with `--remote` when appropriate. If the feature branch is behind its target, reconcile the base safely before refreshing.
2. Dispatch a fresh, read-only independent reviewer for the exact base and head printed by the command. Provide the authorized scope, full diff, prior findings and test evidence. Request an explicit decision, evidence and remaining limitations. The pushing agent must obtain this review even for drafts. When the head changes, restart at step 1. When the reviewer is unavailable, report the pending review.
3. Record the reviewer's actual result in a temporary Markdown file using the covenant's review fields: risk class, reviewer, reviewer independence, decision, reviewed head SHA, policy/config version from the trusted base, evidence references, decision timestamp and expiry. Publish with `python3 scripts/refresh_pr_review.py PR --head FULL_PUSHED_SHA --review FILE`. Leave blocked findings visible and resolve them before requesting another review. A new file outside the authorized scope needs a scope decision.
4. Watch the GitHub checks for the published head. Diagnose failures, repair stale metadata, and verify the final check result. Preserve the PR's draft state and existing merge authority throughout.
