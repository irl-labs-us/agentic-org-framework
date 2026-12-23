# Review checklists for one task

Use [the intake](REPOSITORY.md). Record applicability, evidence IDs, state, limits and smallest next check for each selected row. Preserve evidence of strengths. These are questions to answer from the agreed sample, never instructions to run customer code.

## L / What could get in the way of launch?

Trace a single journey from entry through completion and recovery. For usability, follow the visible messages, labels and focus behavior expressed in source. For reliability, follow state changes, persistence, error paths and test expectations. Inspect both sides of a handoff where possible.

| ID | Assessment lens | Check |
| --- | --- | --- |
| L1 | Product fit and experience | Where does the person start? What counts as success? Can they recover without losing their work? |
| L2 | Trust and authority | Which user action authorizes the change? Does the product claim success only after the intended result is confirmed? |
| L3 | Design and communication | Can someone distinguish waiting, completion and failure? Look for labels, accessible status messages and a clear next action. Request a walkthrough to assess actual experience. |
| L4 | Reliability and operations | Trace one success, one rejected or timed-out action and a retry. What does the test assert? Which dependencies or runtime observations are missing? |

## A / How do we know a customer-facing AI feature works?

First apply the applicability rule in [the intake](REPOSITORY.md). If it applies, use [the existing-product playbook](../../EVALS.md). Never infer real customer outcomes from a fixture.

| ID | Assessment lens | Check |
| --- | --- | --- |
| A1 | Product fit and experience | Which customer outcome matters? How could it be confirmed independently of tool success? |
| A2 | Trust and authority | Which actions need confirmation, refusal or a human handoff? Distinguish policy text from verified controls. |
| A3 | Design and communication | How does a customer see uncertainty, correct a mistake or obtain help? |
| A4 | Reliability and operations | Locate ordinary, boundary and recovery examples, versioned evaluation evidence and gaps in observed use. Leave actual performance undetermined without authorized observations. |

## D / How should a team work with coding agents?

| ID | Assessment lens | Check |
| --- | --- | --- |
| D1 | Product fit and experience | Can one proposed change be traced to a user problem and acceptance criterion? |
| D2 | Trust and authority | Who may write, approve and release? Where do spending, retries and permissions stop? |
| D3 | Design and communication | Does the handoff show scope, remaining uncertainty and the next decision owner? |
| D4 | Reliability and operations | What review, regression and rollback evidence is tied to the revision? Confirm actual practice with the owner before drawing a conclusion about the team. |

## P / What security and privacy discussion does the owner need?

Route to a separately agreed owner-assisted conversation. Discuss existing controls and evidence only. Do not initiate a scan or request sensitive records.

| ID | Assessment lens | Check |
| --- | --- | --- |
| P1 | Product fit and experience | What information is necessary for the task and what can the customer choose? |
| P2 | Trust and authority | Who approves access and changes? What owner-supplied evidence supports the policy? |
| P3 | Design and communication | What are customers told about use, retention and deletion? |
| P4 | Reliability and operations | Who handles a correction or deletion request? What safe, dated record could confirm completion? |

## Make the decision

Mark each row supported, gap confirmed, not verified, not assessed or not applicable with a reason. A documented intention cannot prove deployment. A material confirmed failure **blocks** the scoped decision. Otherwise missing necessary evidence leaves it **undetermined**. Use **supported** only when evidence covers the agreed criteria. Do not average scores. Return the [brief](BRIEF.md).
