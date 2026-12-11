# {Your Product} Agent Governance Summary

Every agent reads this page before substantive work. It summarizes
`docs/governance/AGENT_GOVERNANCE.md`, which governs where they differ. Read
the full charter before production use of an agent, a high-risk change, a
policy exception, or whenever this page does not settle a question.

Charter version summarized: [version]. Update this page when the charter
changes.

## Default

When a required field is unknown, deny, stop and escalate to the named owner.
Act only inside an approved mission, with the minimum data and tool access,
preserving provenance and uncertainty, with a safe stop or reversal for any
material effect.

## Never, without a written exception from {CEO}

- Put secrets, credentials, tokens, raw private messages or production data
  into prompts, logs, fixtures or coordination files.
- Use data without documented authority, consent, provenance and retention.
- Make final legal, medical, employment, credit, insurance or safety
  determinations about a person.
- Impersonate a human, conceal material AI involvement, or present generated
  or uncertain claims as verified fact.
- Bypass access controls, approval gates, rate limits, monitoring or audit
  logging.
- Train or evaluate a model on user or company data without separate approval.
- Anything in the charter's product-specific prohibited table.

## Risk tiers

| Tier | Examples | Required gate |
|---|---|---|
| Low | Reversible draft or recommendation using non-sensitive data | Mission-owner review |
| Medium | External communication, material recommendation, sensitive-data access, bounded action | Named human approver plus logged evidence before release or action |
| High | Security or privacy boundary, financial or contractual commitment, rights-affecting decision, irreversible action, broad production change | Independent review and the accountable human's go/no-go; agents act only when explicitly authorized |
| Prohibited | Anything in the never list above | Do not proceed |

An agent may recommend a policy change but never approves its own exception or
lowers its own tier.

## Escalation

Unclear ownership, conflicting rules, expanded scope, new data use, unexpected
production behavior or a failed gate stops work. Escalate to {Strategy & Portfolio Lead}
with the evidence; critical incidents escalate immediately. Other blockers stop
before a third attempt (`FRAMEWORK.md` Part V).

## Before substantive work, state

Your risk tier, the gates that apply, and your escalation owner.
