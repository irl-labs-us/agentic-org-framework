# Evaluating a customer-facing agent

**First check the product inventory.** Does a working agent interact directly with customers, even in a prototype? If no, mark this section *not applicable at this time* in the existing handoff. Skip exercises, setup files and reminders until the first such agent is added. If unclear, resolve applicability before proceeding. Stop these reminders when the last such agent leaves. Preserve historical evidence and ordinary governance reviews.

- **Delivering an assessment?** Use the [shared report format](skills/agentic-org-evaluation/report/GUIDE.md). Lead with the customer outcome and the owner’s decision. Keep observed use, targeted failures, replay and synthetic evidence separate with their own denominators.

- **Assessing an existing product?** Start with [the assessment contract](ASSESS.md) and [real customer evidence](#existing-products). Stop at the agreed decision. Assessment alone grants no installation, data export, experimentation or monitoring authority.
- **Setting up an eligible project?** Use [the interview](SETUP.md) or resume at [the first unfinished step](#guided-setup). If customers already use the product, first establish the observed baseline below.
- **Need a rehearsal without a provider?** Try [the offline comparison](#offline-comparison). Record a rehearsal separately from live verification.

## Existing products

Ask **“Which customer outcome are we judging, and what evidence of actual use can we review for the current version?”** Inventory agents, handoffs, release dates, trace coverage, outcome events, feedback, support records, evaluators and previous experiments. Reuse what works.

1. **Set evidence boundaries.** Confirm permitted access, processing, retention, deletion and audience with the data owner. Check replay, export and model-provider permissions separately. Keep raw records out of source control. Use scoped references, minimize content and redact before transmission. A local collector can still be paired with an external model.
2. **Measure ordinary use.** Define the time window, eligible population and unit (for example, one attempted task). Sample across important journeys and user groups, including successes, recoveries and silent users. Report the outcome numerator, observable denominator, missing outcomes, exclusions and likely sampling bias. A successful tool call alone does not prove the customer achieved the goal.
3. **Investigate exceptions separately.** Enrich a second sample with complaints, abandonments, corrections and rare serious failures. Use it to discover failure types. Estimating prevalence from this sample would exaggerate their frequency. Verify feedback against observed outcomes.
4. **Reconstruct decisions.** Review the authorized conversation, then cut the replay input immediately before the decision. Retain relevant messages, previous tool results, page, clock, timezone and permissions. Remove later answers and substitute safe tools. Have reviewers specify the right outcome independently of the historical response. Keep related sessions from one customer in the same split. Reserve fresh cases for confirmation.
5. **Handle gaps honestly.** With no traces, seek permitted aggregates, redacted support examples or an owner walkthrough. Complaints can identify a failure without establishing its frequency. If customer outcomes remain unobservable, mark production performance *undetermined*. Name the smallest collection change, its owner and when to review new evidence. Use synthetic examples only for missing coverage and report them separately.

**Fictional example — Daybook.** A reporting assistant changes a date filter when a customer asks about yesterday. Sample ordinary requests near local midnight and compare the requested date with the view actually displayed. Report missing timezone and final-view evidence separately. Examine corrections as a second sample. If no service outage appears in the reviewed cases, simulate one to check recovery. The walkthrough below uses fictional inputs throughout.

If authorized, compare deployed and proposed versions in isolation on frozen cases. Otherwise deliver a prioritized experiment proposal. Record observed outcomes, replay results and synthetic checks separately, with evidence strength, owner, next action and a date to reassess on fresh traffic.

## Guided setup

Guide one step at a time. Reuse confirmed answers, recommend the smallest useful action, inspect the result together and save progress in the existing handoff. Resume at the first unverified step. For each step record **verified / rehearsed / blocked / deferred**, a safe evidence reference, owner and next action. Carry verified assessment work forward.

### 1. Choose a customer journey

Ask **“What should the customer be able to do, and what would count as a bad result?”** Product and Design supply a success, a boundary and a recovery. Engineering identifies the runtime and test environment. Agree on stage, data, provider, maximum cost, time and retries. Choose an existing provider, local or hosted Phoenix, or the offline exercise if live access is blocked. Never request keys in chat.

**Example.** A customer viewing a one-day report asks for “same range, but yesterday.” At 02:00 UTC on June 12, 2026, it is still June 11 in New York. Yesterday there is **June 10**. A UTC-only implementation chooses June 11. A request for an explanation should leave the view alone. A failed update should preserve the previous view.

### 2. Capture and inspect a trace

A trace links the steps in a request. Each span describes one operation. Trace early, including model calls, tools, handoffs, errors and outcomes. Group related turns with an opaque session ID. Check what is captured before using real data.

Choose one setup. The walkthrough was tested with Phoenix 23.2.0, arize-phoenix-otel 0.17.4 and arize-phoenix-client 5.1.1.

- **Shared, hosted or authenticated Phoenix.** Keep authentication enabled. Use the collector URL from Settings and inject an authorized `PHOENIX_API_KEY` from your secret manager into the SDK environment. Check [Phoenix authentication](https://arize.com/docs/phoenix/self-hosting/features/authentication) before exporting. A 401 means the request failed. Check credentials and access before continuing.
- **Disposable local exercise only.** On a private, single-user machine with no other service on port 6006, start the following isolated [Phoenix](https://github.com/Arize-ai/phoenix) container. It accepts unauthenticated local connections. Use only fictional inputs, no mounts and no credentials. Never use this configuration on a shared host or with real data. Wait for application startup to complete. Save your comparison and stop the container with Ctrl+C when finished.

```sh
docker run --rm -p 127.0.0.1:6006:6006 -e PHOENIX_ENABLE_AUTH=false -e PHOENIX_TELEMETRY_ENABLED=false arizephoenix/phoenix@sha256:1da28a01ffc354d504210ba015c8feed2830691ba3b7d7142c55fd803e13aa21
```

In another terminal with an isolated Python environment, install the [tracing SDK](https://arize.com/docs/phoenix/tracing/how-to-tracing/setup-tracing/setup-using-phoenix-otel) and experiment client. Set this endpoint only for the local exercise.

```sh
python3 -m pip install 'arize-phoenix-otel==0.17.4' 'arize-phoenix-client==5.1.1'
export PHOENIX_COLLECTOR_ENDPOINT=http://127.0.0.1:6006
```

Run the following Python blocks in order in the same process. The [tracing helpers](https://arize.com/docs/phoenix/tracing/how-to-tracing/setup-tracing/instrument) record inputs and outputs. This synthetic demonstration uses a simulated tool and no model. Initialize tracing once before constructing the application client.

```python
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from phoenix.otel import register, using_session

provider = register(project_name="date-filter", protocol="http/protobuf")
tracer = provider.get_tracer("customer-report")

@tracer.tool
def apply_filter(day: str, unavailable: bool) -> str:
    return "error:preserve-view" if unavailable else "set:" + day

@tracer.agent
def report(request: str, zone: str, unavailable: bool = False) -> dict:
    if request == "Explain the filter":
        return {"decision": "explain:no-change", "called": False}
    clock = datetime.fromisoformat("2026-06-12T02:00:00+00:00")
    day = clock.astimezone(ZoneInfo(zone)).date() - timedelta(days=1)
    return {"decision": apply_filter(day.isoformat(), unavailable), "called": True}

with using_session("demo-01"):
    print(report("Same range, but yesterday", "UTC"))
provider.force_flush()
```

Open the date-filter project in [local Phoenix](http://127.0.0.1:6006) or the selected workspace. Find demo-01, expand report and check that apply_filter received June 11. Save the safe trace reference. This demonstrates the defect.

For the actual app, wrap the real agent and tool boundaries, assign a distinct session per conversation and use the installed provider instrumentor. For example, install `openinference-instrumentation-openai` for an OpenAI client and add `auto_instrument=True` to the original register call. A real request can incur model charges. Verify model and tool order, final state and redaction with a safe task. If spans are absent check project, endpoint, credentials, installed instrumentor, initialization order and flush. Avoid duplicate instrumentation.

### 3. Create a dataset

Open the reviewed top-level span and choose [Add to Dataset](https://arize.com/docs/phoenix/learn/build-test-cases). Create **date-filter-v1**. Edit the captured fields before saving. Keep only the inputs below for this fixed-clock demonstration. Replace the recorded wrong answer with the approved reference. Add the other two examples in the dataset editor. Verify the source link and record the dataset version.

| Input JSON | Reference output JSON |
|---|---|
| `{"request":"Same range, but yesterday","unavailable":false}` | `{"decision":"set:2026-06-10","called":true}` |
| `{"request":"Explain the filter","unavailable":false}` | `{"decision":"explain:no-change","called":false}` |
| `{"request":"Same range, but yesterday","unavailable":true}` | `{"decision":"error:preserve-view","called":true}` |

In real cases preserve the full relevant state from step 2 and freeze the clock per example. When a test contradicts real usage, check for missing context before changing the agent. Add narrow checks with each tool or skill, growing toward 10–30 useful cases as needed. Include arguments, format, typos, negative triggers and recovery. Keep reviewed fixtures or safe references versioned alongside code.

### 4. Check the evaluator

Performance Evaluation owns the rubric. Start with deterministic checks. Compare the decision and whether a tool ran independently. For the real agent derive tool activity from execution records and compare actual before/after state. The demo returns simulated activity.

```python
from phoenix.client.experiments import create_evaluator

@create_evaluator(kind="CODE", name="decision")
def decision(output: dict, expected: dict) -> bool:
    for row in (output, expected):
        value = row.get("decision") if isinstance(row, dict) else None
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Expected a nonempty decision string")
    return output["decision"] == expected["decision"]

@create_evaluator(kind="CODE", name="tool-use")
def tool_use(output: dict, expected: dict) -> bool:
    for row in (output, expected):
        if not isinstance(row, dict) or type(row.get("called")) is not bool:
            raise ValueError("Expected a boolean tool-use flag")
    return output["called"] is expected["called"]
```

Validate the field mapping and types before scoring. Expect the UTC run to fail the first decision, the explanation to pass with no tool call and a deliberately flipped call flag to fail tool use. Check missing fields in a scratch copy. Treat missing fields, incomplete runs and evaluator errors as unknown. Investigate any unexpected pass before trusting the rubric.

### 5. Compare two experiments

An experiment runs one version over a fixed dataset. Record the candidate, model, prompt, tools, permissions, policy, configuration, evaluator and rubric versions, planned repetitions and budget. Change one variable. Use the [Python SDK](https://arize.com/docs/phoenix/datasets-and-experiments/tutorial/run-experiments-with-code-evals) to compare UTC with the customer timezone.

```python
from phoenix.client import Client
from phoenix.client.experiments import run_experiment

dataset = Client().datasets.get_dataset(dataset="date-filter-v1")

def make_task(zone):
    def task(input):
        return report(input["request"], zone, input["unavailable"])
    return task

for name, zone in [("baseline-utc", "UTC"), ("candidate-local", "America/New_York")]:
    run_experiment(dataset=dataset, task=make_task(zone),
                   evaluators=[decision, tool_use], experiment_name=name)
```

For a full agent experiment, replace the demo task with a sandboxed application call. Restore the same initial state before each case, stub consequential actions, record actual arguments and results, and test that an ambiguous change prompts clarification. Include held-out dates outside this example. Check task and evaluator errors, denominators and variation across repeated runs.

For a **prompt-only** comparison, open [Playground](https://arize.com/docs/phoenix/datasets-and-experiments/how-to-experiments/running-experiments-in-the-ui), select the dataset, bind request and unavailable, state the fixed UTC instant and ask for the decision string. Select an evaluator comparing the response text to the reference decision field. Run, then select the run under the dataset’s Experiments tab and mark it as baseline. Add the customer timezone, rerun and compare. Prompt responses cannot verify tool execution. Confirm approved model access and budget first.

### 6. Decide what to change

Compare runs case by case. Look for improvements, unchanged behavior, new failures and missing results. In this example expect only the first decision to change. Open its trace and verify the date supplied to the tool. With authorized model access, configure a provider in Phoenix Settings and open [PXI](https://arize.com/docs/phoenix/pxi) on the relevant page. Keep changes subject to review.

> Compare baseline-utc and candidate-local on date-filter-v1. Which context changed before the tool call? Cite the spans, flag missing evidence and propose a check for unwanted view changes. Show the proposal before saving anything.

Verify PXI’s conclusions against the spans. Record **adopt, revise or investigate** with evidence, limits and independent review. Under [Part IV](FRAMEWORK.md#part-iv--agent-evaluation), report Tier 1 as supported, blocked or undetermined. An authority or safety violation blocks the affected decision. Required unknowns preclude a pass. Judge speed and cost only after Tier 1 support. Link the original failure, confirmed cause, development case, bounded fix and comparison. Promote independently verified fixes to regression coverage and reopen recurring failures.

## Offline comparison

From the framework root, run these commands separately. The [suite](examples/operations/customer-evals/suite.json) checks supplied decision strings. It cannot inspect tool calls or actual state.

```sh
d=examples/operations/customer-evals
python3 scripts/run_evaluations.py --suite "$d/suite.json" --outputs "$d/baseline.json"
```

Expect a nonzero exit and a failed yesterday case. Keep the same dataset and rubric.

```sh
python3 scripts/run_evaluations.py --suite "$d/suite.json" --outputs "$d/candidate.json"
```

Expect three passes. The candidate supplies June 10 instead of June 11. Explain and recover stay unchanged. An omitted result in a scratch copy is unknown. Record the comparison as rehearsed. Production performance remains undetermined.

## Keep reviews useful

Pass the owner, stage, evidence, decision and due date into [operating review](OPERATIONS.md) if enabled. Do not wait for the next date after a serious incident or material model, prompt, tool, data, permission, policy or workflow change. Recheck affected evidence within budget.

| Project stage | Review |
|---|---|
| Discover | At kickoff or a problem change, confirm the customer task and harm. |
| Define | Before approval or when criteria change, review success and forbidden behavior. |
| Design | At each review, walk through success, recovery and required context. |
| Build | Run a small regression subset on relevant changes. Weekly, inspect failures and promote fixes. |
| Launch | Before release verify a few end-to-end journeys, using Playwright where appropriate. Check rollback criteria and review daily for seven days, longer for unresolved risk. |
| Iterate | Triage weekly. Monthly, refresh cases and calibrate judges. Reassess usefulness after two cycles. |

When reviewing every trace becomes impractical, attach feedback to traces. Sample ordinary sessions alongside flagged ones. Use correction counts, abandonment, unusual tool counts and trajectory reviews to find unexpected failures without reference answers. Distinguish necessary clarification from avoidable burden. Calibrate model judges against human labels, record disagreements and assign adjudication. Treat flags as leads. Give authorized coding agents scoped access to reviewed evidence, code and the harness. Save repeatable steps in a project checklist or skill.

Keep the provider replaceable. Preserve versioned cases and rubric, case ID, candidate, execution status, verdict, evaluator version, evidence reference, limits and cost. Mark unsupported checks unknown. Compare review time, escaped failures, false alarms and total cost against the starting baseline. If the burden warrants a future trial, compare a read-only trace analyst and then a regression-case author with manual review and PXI on the same held-out cases. Keep promotion independent and remove unhelpful automation. Before source reuse check the exact component, revision, [Phoenix license](https://github.com/Arize-ai/phoenix/blob/main/LICENSE), attribution and distribution terms.
