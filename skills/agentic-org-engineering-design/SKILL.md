---
name: agentic-org-engineering-design
description: "Design a material change, trace ownership and dependencies, or challenge a high-risk design before implementation."
---

<!-- Generated from FRAMEWORK.md (eee28714e126) by scripts/build_plugin_skills.py. Do not edit. -->

### V.7 Engineering design

Choose the lightest sufficient process before work. Existing policy determines risk and required approvals. These practices add engineering checks and never lower a gate. Prohibited work stays prohibited.

- **Routine** changes are localized, reversible and low risk. State the expected result and check it directly. A wording correction can use one sentence in the existing review.
- **Standard** changes affect behavior or cross a component boundary. Name the outcome, authoritative writer, affected readers, failure modes and a test that could disprove the design. Record this in the existing mission or PR. Trace the customer journey through save, reload and downstream use where applicable.
- **High-risk** changes follow the project’s risk rules. Before implementation an independent reviewer challenges the design, a counterexample and a safe rollback or disable path. Record the decision and unresolved risks. Require independent review of the implementation as well. Escalate unclear authority to the accountable owner.

For defects, establish what failed, the causal mechanism, why existing checks missed it and where else that mechanism applies. Distinguish observations from hypotheses. For features, identify what existing behavior must survive. Ask which revision a reader can trust, what a retry can repeat and who may overwrite or delete state. Prefer an existing authority over another copy. Give each shared edit one writer. Separate unrelated product, infrastructure and policy changes into cohesive reviews with explicit dependencies.
