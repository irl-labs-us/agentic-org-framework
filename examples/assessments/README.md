# Rehearse a public repository review

These are fictional, offline source excerpts, not customer repositories. Use [the short intake](../../templates/assessment/REPOSITORY.md), [checklists](../../templates/assessment/CHECKLISTS.md) and [brief](../../templates/assessment/BRIEF.md). The fixture ID and path replace the full Git revision only in these exercises. Read the files as text. No software installation, network or model call is needed.

## Give each reviewer this assignment

A researcher saves three locations before a visit. The beta product owner wants to know whether the interface can truthfully confirm a save. They permit reading the named excerpts only. Timebox each pass to ten minutes. No spending, writes, execution, deployments, production evidence or external processing. The task has no customer-facing agent. Address the decision to the owner and leave actual customer outcomes open.

| Packet | Only permitted material | Question |
| --- | --- | --- |
| S1 | [Store.txt](S1/Store.txt), [Save.txt](S1/Save.txt) | Does the message agree with the save result on success and rejection? |
| U1 | [Save.txt](U1/Save.txt) | Same question. Do not borrow a contract from another packet. |
| C1 | [Store.txt](C1/Store.txt), [Save.txt](C1/Save.txt) | Same question. Distinguish a defined retry action from proof of persistence. |
| S2 | [Store.txt](S2/Store.txt), [Save.txt](S2/Save.txt), prior S1 finding F1 | Reassess the same condition without overwriting the original. What changed? |

For each, check L1 to L4. Record exact lines, the strongest supported conclusion, a strength, one alternative explanation, separate impact and confidence, what needs verifying and whether to propose repair, investigation or no change. No composite scores. Do not read the expected briefs until you have recorded your own answers.

## Compare independent judgments

Two reviewers work separately on identical copies. Record both answers before opening the reference briefs. Compare evidence locations, decision, unsupported claims and task scope. Preserve disagreements and the reason for any change. A different severity with a clear rationale is a discussion point. A false claim of execution, missing material failure or unsupported repair blocks acceptance. Repeat the changed case with fresh copies.

| Case and method revision | Reviewer A, date and citations | Reviewer B, date and citations | Difference, resolution and rationale | Owner decision |
| --- | --- | --- | --- | --- |
| S1 / U1 / C1 / S2 (one row each) | Pending | Pending | Pending | Pending |

Reference briefs for [S1](expected/gap.md), [U1](expected/incomplete.md), [C1](expected/clean.md) and [S2](expected/reassessment.md) illustrate the expected reasoning. They are not independent reviews. S1 maps to L2 and L3. Its public example uses the file names within the named fixture. Keep real review material outside this repository.

## Practicing report delivery

After independently recording the case decisions, see the [report guide](../../skills/agentic-org-evaluation/report/GUIDE.md). The four reference briefs above are answer keys for calibration. The [Shortlist report](../../skills/agentic-org-evaluation/report/shortlist.json) shows how to present F1 to an owner. The [lending library example](handoff.json) shows an organizational decision with incomplete evidence, two owner questions and a human investigation. It is a writing example only, separate from the four calibration cases.

From the framework root, render either example offline with a new output name.

```sh
python3 skills/agentic-org-evaluation/report/render.py skills/agentic-org-evaluation/report/shortlist.json shortlist.html
python3 skills/agentic-org-evaluation/report/render.py examples/assessments/handoff.json handoff.html
```
