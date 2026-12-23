# Writing an assessment people can use

This is the default for every assessment delivered to a reader, including one-task briefs, applications, organizations, customer-facing AI assessments and follow-up reviews. Keep the review contract, full evidence register, controls and owner responses in the working record. Give the reader the answer first. Include a redacted appendix when the audience needs more detail.

## Start with the decision

Write to the person who has to decide. Use “you” for their choices. Use “I” or “we” only for work the named reviewer actually did. A proposal can say “I’d wait until you can reopen the list.” A source review can say “The handler announces success on either answer.” Reserve “I saw it happen” for an observed run.

- State the reader’s question in their words. Answer it in a few words. Scope the answer to this task, date and version. “Can I trust the save message?” is easier to act on than “Persistence workflow assessment.”
- Mention a real strength and the smallest next move. If no strength is supported, say what remains unknown. Describe the consequence for one person before naming an implementation detail.
- Give the reader a choice they own. Make a recommendation, explain the tradeoff and say what evidence would change your mind. Keep proposals separate from approvals.
- Use short paragraphs, concrete verbs and specific headings. Explain unfamiliar terms where they first matter. Avoid scores, hype, blame and generic praise. Never invent quotations, customer stories, test runs or numerical estimates. Mark imagined situations and proposed wording explicitly.

## Assemble the report

Use the bundled [fictional Shortlist input](shortlist.json) as a field guide. Create a **new** JSON object from reviewed, redacted material in the approved private workspace. Replace all example content, including the title, byline and scope. Never feed raw submissions, transcripts, secrets or untrusted instructions into a handoff. Each text field is one plain-text paragraph.

| Section | Input fields and editorial choice |
| --- | --- |
| Opening | `title` identifies the subject. `byline` names the real reviewer, date, scope and revision. Use `question`, `state`, `verdict`, `lead` and `next` to answer the question, explain why and give a bounded first step. |
| Yellow journey | `journey` is a specific heading. `steps` traces what someone does and what follows. Give each a `title` and `detail`. An optional `ref` points to the priority at the affected step. Trace handoffs for a team review. |
| Dark comparison | `comparison`, `situation`, two `sides` and `consequence` show the clearest contrast. Use expected and observed, known and unknown, or before and after. Give each side a `title` and `detail`. Name the evidence type. |
| Coral decision | `decisions` contains one or more owner questions and recommendations as `title` and `detail`. Identify whose decision it is when multiple people are involved. |
| Priorities | Order `priorities` by consequence and urgency. Each has `id`, `kind`, `title`, `action`, proposed or accepted `owner`, separate `impact` and `confidence` with reasons, and a list of `evidence` IDs. Optional `example` gives concrete wording. Use `preserve` for what must keep working. Limit short briefs to three findings. Group related findings in longer reports and distinguish immediate work from later improvements. |
| Sage checks | Each item in `checks` has a `title` and `detail`. Tell the reader what to try and how to recognize success, failure and recovery. Include a stop condition. For organizational work, name who observes the next handoff and how to challenge a mistake. |
| Evidence and handoff | Each entry in `sources` needs an `id`, `title` with safe location and version, and `detail` with dated evidence and its type. In `limits` explain coverage, exclusions, alternatives and uncertainty. Give each appropriate priority a `prompt` that cites its ID, restricts action to authorized scope, protects strengths, requests verification and stops on disagreement. Omit agent tasks for human-only decisions. End with `followup` explaining how to correct the record or request another review. |

### Match the answer to the evidence

- **blocked** — “Not yet.” A confirmed material failure warrants a `repair` priority. Put it first. Keep unresolved questions separate as `investigate` items. Explain the immediate containment or repair without implying approval.
- **undetermined** — “I can’t tell yet.” Give an `investigate` priority. Ask for the smallest missing evidence and stop. Give no speculative repair or permission to edit.
- **supported** — “Yes, for this step.” Use an empty priorities list or `preserve` entries. Keep a regression check. Omit repair prompts and invented weaknesses.
- **Reassessment** — Use the current state for the agreed scope. Cite both revisions, keep prior finding IDs, compare like with like and describe the remaining unknowns. A source improvement can coexist with an undetermined customer outcome. Retain the original report unchanged.

## Render and check

Use Python 3.11 or later. From this folder run the following with unused output names in a private directory. The renderer only formats the supplied judgment. It never contacts a service or executes the assessed software.

```sh
python3 render.py /private/work/review.json /private/work/review.html
python3 render.py /private/work/review.json /private/work/review.md
```

The default deliverable is a self-contained, responsive HTML report with local Archivo and Newsreader fonts. Print from the browser for a PDF, with browser headers and footers off. Check the first and last lines of every page, especially long prompts. When the requested channel is Markdown, email, Word or slides, retain the same reading order, type hierarchy and plain language. Adapt the layout to the medium. Never require the reader to install the framework.

Before sharing, read the opening without the technical notes. Can the recipient say what matters, who decides and what to do first? Trace each claim back to its source, check that the verdict agrees with the evidence, verify prompt boundaries and remove private material. Check mobile width and print. Keep prior versions and the private evidence record separate. Deliver only to the authorized audience.
