# Writing an assessment people can use

This is the default for every assessment delivered to a reader, including one-task briefs, applications, organizations, customer-facing AI assessments and follow-up reviews. Keep the review contract, full evidence register, controls and owner responses in the working record. Give the reader the answer first. Include a redacted appendix when the audience needs more detail.

## Start with the decision

Write to the person who has to decide. Use “you” for their choices. Use “I” or “we” only for work the named reviewer actually did. A proposal can say “I’d wait until you can reopen the list.” A source review can say “The handler announces success on either answer.” Reserve “I saw it happen” for an observed run.

- State the reader’s question in their words. Answer it in a few words. Scope the answer to this task, date and version. “Can I trust the save message?” is easier to act on than “Persistence workflow assessment.”
- Mention a real strength and the smallest next move. If no strength is supported, say what remains unknown. Describe the consequence for one person before naming an implementation detail.
- Give the reader a choice they own. Make a recommendation, explain the tradeoff and say what evidence would change your mind. Keep proposals separate from approvals.
- Use short paragraphs, concrete verbs and specific headings. Explain unfamiliar terms where they first matter. Avoid scores, hype, blame and generic praise. Never invent quotations, customer stories, test runs or numerical estimates. Mark imagined situations and proposed wording explicitly.

## Read the opening aloud

- Ask one question in the reader’s words. Aim for 12 words or fewer. Let the byline carry the date and revision.
- Aim for six words or fewer in the verdict. Answer the actual question. Choose your own words each time. Put the boundary in the very next sentence if it does not fit. Keep urgent warnings up front.
- Give the reader two short paragraphs. In the first, say what someone can do and where the evidence ends. In the second, say what you would do first and why. Aim for 40 words or fewer per paragraph. Use a real label from the product where it helps.
- Replace internal shorthand like “Tier 1” with the actual decision. Instead of “The CTA is below the initial viewport,” say “On a phone, you have to scroll to see ‘Request a review’.” Save screen measurements and evidence IDs for “What I checked.” Never infer that a person missed the link from its position alone.
- Read just the question, answer and two paragraphs. Could the owner repeat the answer, its limit and the next move? Cut repetition before cutting a qualification. Word targets are editing aids. Preserve precise names and essential caveats.

## Sound like a person throughout

Imagine the reader sitting across from you. What would they ask next? Use that question to choose the next sentence. Keep the tone direct, kind and candid. Match the stakes. A simple “I’d wait” can be more helpful than a long list of qualifications.

| Where | If the draft says… | Try a concrete answer… |
| --- | --- | --- |
| Opening | “The supplied evidence supports a scoped rollout.” | “I’d invite the first five readers. We haven’t tried a larger group yet.” |
| Choice | “The owner should prioritize discoverability.” | “I’d put ‘Join the list’ beside the date. That gives readers a place to sign up while they’re looking at the event.” |
| Check | “Validate persistence after a state transition.” | “Close the list and open it again. Is the book still there?” |
| Limits | “Downstream delivery remains unverified.” | “I stopped before sending, so I can’t tell you whether the email arrived.” |
| Follow-up | “Reassess after material changes.” | “When you change the message, send me the new wording and I’ll check it against the same example.” |

These are writing examples only. Keep the actual evidence, owner, scope and commitments accurate. Use “you” for the reader and “I’d” for your recommendation. Identify the AI reviewer. If someone else ran the test, say what their record shows. Never imply personal experience, invent a quote or promise work you cannot do.

- Start with the person and a verb. Use the name on the button or the words someone hears. Explain an unfamiliar term once if the reader needs it.
- Let each section earn its space. Give one reason for your advice, one meaningful tradeoff and what would change your mind. Keep optional ideas separate from work that must happen first.
- Keep the evidence easy to read too. Name the source and what it shows. Say what is unknown where it matters. Avoid repeating the full scope, date and method in every paragraph. Keep critical warnings, consent boundaries and stop conditions explicit.
- Read the opening, one check and the final note together. Replace any sentence that could fit every report with something specific to this reader. Leave out commentary about the framework or the act of writing a report.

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

Use Python 3.11 or later and locate `render.py` beside this guide in the **active** skill. Use the same procedure in Codex and Claude Code. Save a single reviewed UTF-8 JSON object in an authorized private workspace. Keep the input outside the delivery folder. From the skill’s report folder, substitute actual absolute paths for this example.

```sh
python3 render.py --both "/private/work/review.json" "/private/work/delivery-01"
```

The parent must exist and the delivery folder must be new. One command validates the data, writes both files offline, checks their bytes and lists their paths. It never runs the assessed software. If the name is taken, choose another. If validation fails, correct the reported fields using evidence and retry. Never erase a previous delivery. For a requested single file, use `python3 render.py INPUT.json OUTPUT.html` or `OUTPUT.md` as before.

**Restricted sessions.** If you cannot save the input but an approved command can receive standard input, use `python3 render.py --both - "/private/work/delivery-01"` with the reviewed JSON as data. Never interpolate report text into a shell command. If you cannot run the renderer, return only the complete JSON object to the authorized caller for rendering, without code fences, tool logs or commentary. In an interactive conversation, explain the limitation before the handoff. Do not request broader permissions or claim successful delivery. The caller can save the object privately and run the same command. Check both files before sharing. Never send raw evidence or private working notes as the fallback.

The default deliverable is a self-contained, responsive HTML report with local Archivo and Newsreader fonts. Print from the browser for a PDF, with browser headers and footers off. Check the first and last lines of every page, especially long prompts. When the requested channel is Markdown, email, Word or slides, retain the same reading order, type hierarchy and plain language. Adapt the layout to the medium. Never require the reader to install the framework.

Before sharing, read the opening without the technical notes. Can the recipient say what matters, who decides and what to do first? Trace each claim back to its source, check that the verdict agrees with the evidence, verify prompt boundaries and remove private material. Check a narrow screen and print preview. For a PDF, use the requested paper size, or check both US Letter and A4 when the audience is mixed. Use normal scale with browser headers and footers off. Enable background graphics to keep the color bands. Page numbers depend on browser support.

Scan each page boundary. Keep the heading with the first example, the comparison together when it fits and the closing note with the last task or evidence. If a page has only a few lines, trim repetition or shorten an unwieldy heading and render a new copy. Keep meaningful limitations and every required check. For long tasks, verify the first and last instruction and the stop condition in print. Never shrink the whole report or hide content to hit a page count.

Keep prior versions and the private evidence record separate. Deliver only to the authorized audience.
