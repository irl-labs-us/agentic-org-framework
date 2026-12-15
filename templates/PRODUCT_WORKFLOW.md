# Product handoff across tools

Use the existing mission, issue or case. Give one owner responsibility for the complete customer journey. Use one place for work status and link to the artifacts that support it. These defaults are optional. Existing project choices, customer privacy rules and review requirements take precedence.

## Tool choices

| Stage | Preferred tool when authorized | What to keep | Offline alternative |
|---|---|---|---|
| Plan and prioritize | Linear | One issue with the outcome, owner, dependencies, acceptance criteria and links | Existing repository mission or issue |
| Define a substantial change | ChatPRD, optional | A versioned brief linked from the issue, with assumptions, exclusions and testable outcomes | A section of the mission |
| Explore an interface | Magic Patterns | A reference to the selected prototype revision and reviewed states | Local mockup or annotated screenshots |
| Verify delivery | GitHub | Pull request, exact revision, tests, unresolved findings and independent review | Local Git diff and test report while preparing the PR |

No installation, invitation, export, account connection, sync or spending is implied. Use synthetic examples. Keep personal data, secrets and private project content out of external tools unless separately authorized and permitted. If a tool is unavailable, continue in the existing record. Never mirror a backlog by default.

## From issue to release

1. Identify the observed customer problem or preventive risk. Name the intended outcome, one accountable owner, dependencies and scope exclusions. For Linear, use the existing issue key and link the PR back to it. If a write fails, check for an existing issue before retrying. Keep status changes with the owner.
2. Give each acceptance criterion an ID, an observable result and a way to disprove it. Treat a ChatPRD draft as a proposal. Review it against customer evidence, record decisions in the mission, and preserve criterion IDs through edits. If requirements change, recheck the affected designs and tests.
3. For UI changes, confirm the owner's design system, accessibility needs and tooling preferences before prototyping. Review loading, empty, error, recovery and returning-user states as applicable. Attach a reference to the selected version. A prototype cannot authorize implementation.
4. At review, link each criterion to evidence on the current revision. Record failures and unknowns explicitly. Carry unresolved objections across tools. Revalidate after a revision changes. Keep provider approval, Low risk requirements, CI, staging verification and final owner decisions separate from tracker status.
5. At handoff, record the next owner, unresolved decisions and verification outcome in the original record. Track recurring causes, correction rounds and active work separately from waiting. Confirm the customer outcome after release before closing the work.

## Optional offline rehearsal

In the framework or generated project root, run the following with the synthetic example.

```sh
python3 -I scripts/validate_product_handoff.py templates/product-handoff.example.json
```

The sample describes a fictional Linear issue and a GitHub PR. Use one primary issue key in the designated workspace or a repository mission ID. The optional brief and prototype references are local labels. Prefix a GitHub PR number with its owner and repository. Each criterion has one current observation, with a local test or report reference and a result of `pass`, `fail` or `unknown`.

The script checks a disposable snapshot for completeness, duplicate identifiers and mismatched revisions. It reads a local JSON file and prints a diagnostic. It cannot authenticate evidence, inspect remote state or approve a release. Even a recorded failure is a valid observation. No project needs to maintain this JSON or run this command in CI.
