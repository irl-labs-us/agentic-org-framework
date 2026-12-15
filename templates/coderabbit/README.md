# Optional authenticated CodeRabbit review

This package provides a read-only preview. Default framework installation does not activate it. Run `python3 scripts/preview_coderabbit.py --config PATH` in the framework checkout with a reviewed adopter configuration. Compare output digests with the adopter's files. Treat differing content as a review item and preserve existing settings. Never pipe this output into a workflow installation.

The policy pins the repository, the integration and release branches, the CodeRabbit bot and App identities and the exact check name. The reviewer must approve the current head through GitHub and its matching App check must succeed. The event bridge only wakes the verifier. Only trusted-base code can publish advisory status. The historic rolewise-governance-record:v1 comment marker remains for compatibility with existing evidence. A comment cannot confer native approval.

Single-human projects preview the advisory guard. Governed projects additionally preview the covenant publisher and revalidation script. The optional covenant depends on the reviewed checker and framework configuration. Evaluate it separately from any existing publisher. Never run two publishers for the same status. Require independent review of templates, permissions and the resulting code before the owner decides on initial adoption. Review workflow changes on each trusted base separately.

Hold on unknown coverage, a moved base or head, unresolved independent decisions, expired evidence or changes to protected controls. A pull request above the GitHub endpoint's 250-commit ceiling requires a smaller reviewable diff or another independently verified method of proving complete coverage. A pending result is never an approval. Recheck immediately before an owner decision. Roll back by holding release and restoring the previously reviewed bundle and configuration together under independent review.

## Refreshing a pending check

If the native review arrived before the App finished and the advisory status is still pending, select **Run workflow** on the trusted default branch for **Authenticated AI review** and, if installed, **Git governance**. Enter the positive decimal pull request number in `pr`. Each workflow reads the live evidence again. A refresh grants no approval.

A status can outlast a time-limited decision. For evidence with a finite deadline, the workflow keeps applicable statuses pending while the proof is valid and rejects expired proof on revalidation. Check the live verifier before any decision. If a required check remains pending, hold the change. Never override it based on the result of an older run.
