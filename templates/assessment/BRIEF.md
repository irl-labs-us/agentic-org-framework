# What to do next

Use the [shared report guide](../../skills/agentic-org-evaluation/report/GUIDE.md) for the reader-facing assessment. Keep the fields below as the supporting record. Deliver the following reading order in HTML, print or Markdown.

1. **The reader’s question.** Give the scoped verdict, a strength and one next action in plain language.
2. **What happens.** Map the journey and show the consequential difference side by side. Label illustrations and unknowns.
3. **Your call.** What decision belongs to the owner? What would you recommend and why?
4. **What comes first.** Prioritize confirmed fixes, investigations or preservation checks according to the evidence. Give owners and stop conditions.
5. **How to check.** Describe success, failure and recovery in terms the reader can observe.
6. **What I checked.** Cite sources, limits and confidence. Include only appropriate agent tasks. End with a way to correct or revisit the finding.

## Supporting record

Advisory review · [request ID] · [date] · [reviewer] · [method and checklist revision]

**Decision**  Can [person] complete [task] under [conditions]? [Supported / blocked / undetermined] for [scope] because [evidence IDs]. [Name the smallest next action, proposed owner and stop condition.]

**Snapshot**  [Repository and full commit ID or labeled offline reference]. [Files and paths considered, counts checked / eligible, exclusions, unresolved states, reasons for selection, access and data limits.]

**Keep**  [Supported strength and regression check, or explicitly state that no strength could be verified.]

## Evidence

| ID | Type | Source and revision | Safe observation and limits |
| --- | --- | --- | --- |
| E1 | Observed / reported / inferred / unknown | File and lines, date or supplied reference | State facts. Cite premises for inferences. Keep unknowns separate. |

## Priorities

Repeat for **zero to three** material findings. Address confirmed exposure and decision-critical unknowns first. Consolidate related symptoms. If more blockers remain, disclose the limits and arrange separate triage before recommending continuation.

### [Finding ID] / [short title]

- Criterion, state and evidence IDs [ ]. Fact [ ]. Interpretation and plausible alternative [ ].
- Consequence for the person [ ]. Impact and reason [ ]. Confidence and reason [ ].
- Smallest action [ ]. Proposed owner [ ]. What must stay working [ ].
- Verification [success, failure, recovery and stop rule]. What could change this conclusion [ ].

## Handoff

Include one [copyable task](AGENT_TASK.md) per actionable finding. A supported review can end with a preservation check. Include no speculative fixes. State what was outside the review, how to correct a finding and how to request a comparison against a new revision.

**Private reviewer check before delivery**  Open each citation at the stated revision. Verify priorities and the complete prompt against the evidence. Remove sensitive content and any untrusted instructions. Record disagreement, reviewer and review date privately. Confirm the recipient. Send only the redacted brief through the agreed channel. Never commit a real report to a public repository.
