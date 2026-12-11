# Customer evidence ledger

One row per real customer observation: a session you watched, a message a
customer sent, or a usage event they produced. Newest first. The framework
doctor checks every row.

- Record only what a customer did or said. Requests in a build chat, the
  principal's own judgement and agents' ideas go in `docs/operations/DECISIONS.md`.
- Never record a simulated customer, a persona or a desk rehearsal here. Label
  rehearsals as rehearsals and keep them in the mission that ran them.
- Name the source without identifying the person (for example "Customer A,
  owner-operator"). No names, email addresses or raw private content.

| Date | Source (anonymized) | What they did or said | Journey | Decision | Next step |
| --- | --- | --- | --- | --- | --- |
