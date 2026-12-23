# What should Shortlist fix before launch?

Fictional sample · Shortlist beta · Launch readiness · 23 December 2026

## A failed save looks successful

**Blocked for this step.** A researcher chooses three locations and saves them for a visit. The interface can say “Saved” after the service rejected the request. Fix that message before relying on the shortlist.

### What we checked

We read two supplied excerpts from fictional snapshot S1. We compared the success and rejection paths. We didn’t run the app, inspect a live database or observe customers. Recovery after a rejection remains unverified.

- **E1 · Store.txt, lines 1 to 3.** The save operation returns true when it persists the list and false when it rejects it.
- **E2 · Save.txt, lines 1 to 4.** The handler waits for the result, ignores its value and announces “Saved” in both cases.

### Why this comes first

**F1 · Incorrect confirmation.** A researcher could close the page and lose the list. Impact is high because the message invites them to leave. Confidence is high in the mismatch between these two excerpts. Another layer might retain a draft. We can’t tell how often anyone loses work.

**Keep** the wait for the response and the confirmation on success. **Change** the failure path so it keeps the selection visible and offers a retry. The engineer responsible for saving lists should verify both outcomes.

### Try this with your coding agent

> Check the shortlist save handler against finding F1 in snapshot S1. In a local test, select three locations and simulate a rejected save. If the current handler already handles rejection or the return contract differs, stop and explain. If confirmed and approved, change only the handler and its tests. Show “Saved” only on success. On failure keep all three selections, announce the error and offer a retry. Check that retrying successfully saves one list. Report the diff and test results. Stop if the fix requires a storage change. Do not deploy or use customer data.

### How to check the change

Try a successful save, a rejected save and a successful retry in an authorized test environment. Check the message and the saved list after each step. Ask for a second review with the new revision and finding F1. A code change alone cannot establish how customers experience it.
