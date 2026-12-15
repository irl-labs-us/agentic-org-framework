#!/usr/bin/env python3
"""Plan or apply an idempotent Agentic Organization Framework installation."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from framework_config import FrameworkConfig, FrameworkConfigError, load_framework_config

MANIFEST_NAME = ".agentic-org.generated.json"
SEED_ONCE = {
    "docs/governance/AGENT_GOVERNANCE.md",
    "docs/governance/AGENT_GOVERNANCE_SUMMARY.md",
    "docs/strategy/STRATEGY.md",
    "docs/operations/CURRENT_CONTEXT.md",
    "docs/operations/NOW.md",
    "docs/operations/DECISIONS.md",
    "docs/operations/EVIDENCE_LEDGER.md",
    ".github/workflows/product-checks.yml",
    "docs/operations/records.json",
    "docs/operations/review-config.json",
}

# Files an adopter commonly has already. An existing copy is kept, not a conflict;
# framework_doctor reports when it lacks the framework's entries.
ADOPTER_MERGED = {".claude/settings.json"}

REPO_URL = "https://github.com/irl-labs-us/agentic-org-framework"
SPECIFICATION_URL = REPO_URL + "/blob/main/"
# Optional operating-records module: its scripts and its inactive workflow templates.
OPERATING_RECORDS = (
    "scripts/operating_records.py",
    "scripts/operating_review.py",
    "scripts/run_evaluations.py",
    "scripts/eval_reminders.py",
    "templates/github-workflows/customer-evals.yml",
    "templates/github-workflows/operating-review.yml",
    "templates/github-workflows/operating-evidence.yml",
)
CONFORMANCE = (
    "scripts/conformance/__init__.py",
    "scripts/conformance/README.md",
    "scripts/conformance/fixtures.py",
    "scripts/conformance/protocol.py",
    "scripts/conformance/reference_adapter.py",
)


@dataclass(frozen=True)
class PlannedChange:
    action: str
    path: str
    content: bytes | None = None


def _hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _module_blocks(text: str, name: str, enabled: bool) -> str:
    """Keep a marked template block for an enabled module; drop it otherwise."""

    pattern = re.compile(
        rf"<!-- {name}:start -->\n(?P<body>.*?)<!-- {name}:end -->\n\n?",
        re.DOTALL,
    )
    return pattern.sub(lambda match: match.group("body") if enabled else "", text)


def _render(text: str, config: FrameworkConfig, *, replace_branches: bool = False) -> str:
    ledger_template = "https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>"
    if config.git_governance.ledger_url:
        text = text.replace(ledger_template, config.git_governance.ledger_url)
        text = text.replace(
            "<lease-ledger-issue-number>",
            config.git_governance.ledger_url.rsplit("/", 1)[-1],
        )
    else:
        mode_label = "small-team" if config.small_team_mode else "solo-operator"
        text = text.replace(ledger_template, f"N/A ({mode_label} mode)")
        text = text.replace("<lease-ledger-issue-number>", "not-applicable")
    replacements = {
        "{Operators}": _operator_list(config),
        "{Operators Approver}": config.git_governance.operators_approver
        or "N/A (not small-team mode)",
        "{Merge Authority}": (
            f"any of {_operator_list(config)}; high-risk work gets a fresh agent review "
            "or another operator's review first"
            if config.small_team_mode
            else config.leadership.principal
        ),
        "{Your Product}": config.product_name,
        "{CEO}": config.leadership.principal,
        "{Strategy & Portfolio Lead}": config.leadership.strategy_lead,
        "{Assurance Owner}": config.leadership.assurance_owner,
        "<org>/<repo>": config.repository.slug,
        "__INTEGRATION_BRANCH__": config.repository.integration_branch,
        "__RELEASE_BRANCH__": config.repository.release_branch,
        "__REMOTE__": config.repository.remote,
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = _module_blocks(text, "evidence-gate", config.modules.evidence_gate)
    if replace_branches:
        text = re.sub(r"\borigin(?=/|\s)", config.repository.remote, text)
        text = re.sub(r"\bstaging\b", config.repository.integration_branch, text)
        text = re.sub(r"\bmain\b", config.repository.release_branch, text)
    return text


def _operator_list(config: FrameworkConfig) -> str:
    operators = config.git_governance.operators
    if not operators:
        return "N/A (not small-team mode)"
    if len(operators) == 1:
        return operators[0]
    return ", ".join(operators[:-1]) + " and " + operators[-1]


def _engineering_standard(source: Path, title: str = "Engineering review and correction rounds") -> str:
    """Publish the same short standard in startup and the generated Git skill."""
    spec = (source / "FRAMEWORK.md").read_text(encoding="utf-8")
    heading = f"\n#### {title}\n"
    if spec.count(heading) != 1:
        raise FrameworkConfigError("Expected one engineering review standard in FRAMEWORK.md")
    standard, end, _ = spec.split(heading)[1].partition("\n#### ")
    if not end or not standard.strip() or "\n#" in standard:
        raise FrameworkConfigError("Missing or incomplete engineering review standard")
    return standard.strip()


def _startup(config: FrameworkConfig, source: Path) -> str:
    lines = [
        "# Agent startup",
        "",
        f"The framework's specification (`FRAMEWORK.md`, `OPERATIONS.md`, `ASSESS.md`, `MIGRATIONS.md`) is not copied into this repository. It lives at {REPO_URL}; `.agentic-org.generated.json` records the version and revision this repository was generated from. The rules below are complete without it.",
        "",
        "Read these before substantive work. They are short on purpose:",
        "",
        "- `docs/strategy/STRATEGY.md` (owner-approved strategy; drafts authorize no work)",
    ]
    if config.modules.evidence_gate:
        lines.append(
            "- `docs/operations/NOW.md` (current evidence gate; work outside it needs an override approved by the principal)"
        )
    lines.append("- `docs/operations/CURRENT_CONTEXT.md` (current mission and unresolved decisions)")
    lines.append(
        "- `docs/governance/AGENT_GOVERNANCE_SUMMARY.md` (one-page risk tiers, gates and escalation; the full charter governs, FRAMEWORK.md §III.11)"
    )
    if config.governed_mode:
        lines.append("- `docs/coordination/GIT_OPERATIONS_COVENANT.md` (required before repository work in this operator mode)")
    if config.multi_human_mode:
        lines.append("- `docs/coordination/GIT_WORK_REGISTRY.md` (hold a lease before repository work)")
    lines.extend(
        [
            "",
            "## Always",
            "",
            "- Before substantive work, state the coordination handshake (`FRAMEWORK.md` Appendix E): your team name, role and lane; the assignment you own and whether it is standing or a mission overlay; how it supports the strategy; who will accept and use the result; the work and owners it depends on or affects; that you route ownership, scope and strategy conflicts through the Strategy Lead and escalate proposed strategy changes rather than adopting them; that you optimize first for strategy alignment, authorized goal completion, evidence, safety, quality and low correction burden, then efficiency; that you prefer the smallest sufficient solution and justify added complexity; that you will not hide problems or avoid required review to improve a metric; that you have read the governance summary (and the full charter where it requires); and your risk tier, required gates and escalation owner.",
            "- A blocker gets at most two materially distinct attempts. Before a third, stop and send an escalation packet (`FRAMEWORK.md` Appendix B, §II.3): the failing gate or blocker stated precisely; hypotheses tried in order and why each was rejected; commands and tests run with their outputs; files or state changed; spend entered for every agent, evaluator and retry; remaining options ranked, including disabling or narrowing; and the smallest safe handoff a new owner could pick up.",
            "- No mission starts without a dollar allocation. Checkpoints use the spend a person entered from the agent tool's usage report, never your own estimate: report at 50%, freeze scope at 75%, stop substantive work at 90%; at 100% the phase stops. Sub-agents, retries and rescues draw from the same allocation (§II.1, §II.2).",
            "- Record only real customer observations in `docs/operations/EVIDENCE_LEDGER.md`; build-chat requests and your own ideas go in `docs/operations/DECISIONS.md` (§III.9).",
            "",
            "## Engineering review and correction rounds",
            "",
            _engineering_standard(source),
            "",
            *([] if config.governed_mode else [
                "## Single-human review requirements",
                "",
                _engineering_standard(source, "Single-human review requirements"),
                "",
            ]),
            "## Read when the task needs it",
            "",
            "Open only the part that applies; do not reread the whole specification before each assignment. If the framework's skills are installed (the `agentic-org` plugin for Claude Code, or `scripts/install_skills.py` for Codex and any agent that reads a skills folder), the matching skill, such as `agentic-org-git` or `agentic-org-debugging`, loads the same section.",
            "",
            "| When you are | Read |",
            "| --- | --- |",
            "| Starting, scoping or stopping funded work | `FRAMEWORK.md` Part II: §II.2 circuit breakers, §II.3 two-attempt rule, §II.10 evidence gates |",
            "| Blocked, debugging or after a second failed attempt | `FRAMEWORK.md` Part V and Appendix B |",
            "| Branching, committing or opening a pull request | `FRAMEWORK.md` §III.8 |",
            "| Designing a new app's first interface | `FRAMEWORK.md` §III.12 |",
            "| Evaluating or reviewing agent work | `FRAMEWORK.md` Part IV |",
            "| Proposing foundational or platform work | `FRAMEWORK.md` Part VI |",
            "| Deploying an agent to production, making a high-risk change or seeking a policy exception, or when the governance summary does not settle a question | `docs/governance/AGENT_GOVERNANCE.md`, `FRAMEWORK.md` §III.11 and §III.13 |",
            "| Checking which controls are enforced | `docs/CONTROL_MATRIX.md` |",
        ]
    )
    if config.modules.customer_feedback:
        lines.append("| Doing customer-facing work | `docs/customer-feedback/BUILD_AGENT_INSTRUCTIONS.md` |")
    if config.modules.ai_output_discipline:
        lines.append("| Producing AI-generated user-facing output | `docs/design/AI_OUTPUT_DISCIPLINE.md` |")
    lines.extend(["", "## How this repository is operated", ""])
    lines.extend(_operating_rules(config))
    lines.extend(
        [
            "",
            "This file is generated from `.agentic-org.json`. To upgrade or check this repository, run the framework's scripts against it from a clone of the framework or the installed plugin's folder: `python3 <framework>/scripts/scaffold_framework.py --target .` and `python3 <framework>/scripts/framework_doctor.py --repo .`.",
            "",
        ]
    )
    return "\n".join(lines)


def _operating_rules(config: FrameworkConfig) -> list[str]:
    integration = config.repository.integration_branch
    if config.small_team_mode:
        rules = [
            f"- Operator mode `small-team`: {_operator_list(config)} may each merge into "
            f"`{integration}`, including their own pull requests. There is no lease ledger and "
            "no single Merge Steward. Agents never merge or mark a pull request ready.",
            "- Claim work before starting: assign the tracking issue or ticket to the operator "
            "directing the work. Open the pull request as a draft at the first commit so the "
            "other operators can see what is in flight.",
            "- A high-risk pull request needs a fresh agent review (a session with no memory of "
            "writing it) or another operator's review, recorded under Risk and review evidence, "
            "before its author merges it.",
        ]
    elif config.multi_human_mode:
        rules = [
            "- Operator mode `multi-human`: only the Merge Steward on duty merges. Hold a "
            "granted lease in the live ledger before substantive repository work.",
        ]
    else:
        rules = [
            f"- Operator mode `single-human`: {config.leadership.principal} is the only person "
            f"who merges into `{integration}`. Agents never merge or mark a pull request ready.",
        ]
    if config.parallel_sessions:
        rules.extend(
            [
                "- Agent sessions `parallel`: give every agent session its own isolated "
                "worktree and single-use branch. Never share a checkout between sessions.",
                "- Before starting, list open pull requests and worktrees. If another session, "
                "yours or anyone else's, touches the same files, agree an order with its owner "
                "first: one writer per file scope.",
                "- Open the pull request as a draft at the first commit so concurrent sessions "
                "are visible to everyone directing agents.",
            ]
        )
    else:
        rules.append(
            "- Agent sessions `one`: each operator runs one agent session at a time. Before "
            "starting a second concurrent session, switch `git_governance.agent_sessions` to "
            "`parallel` and rerun the scaffold."
        )
    return rules


def _gate_guidance(config: FrameworkConfig) -> str:
    if not config.modules.evidence_gate:
        return ""
    return (
        "Check `docs/operations/NOW.md` before starting. If the requested work does\n"
        "not serve the current gate, say so and ask the principal before doing it.\n"
        "Every pull request names the gate it serves in `## Evidence gate`; work\n"
        "outside the gate needs an override the principal approved, recorded in that\n"
        "section. Never write an override the principal has not given.\n\n"
    )


_COVENANT_PUSH_GUIDANCE = '## Before every push to a feature PR\n\nEach push resets review. An `approve` decision counts only for the exact head SHA it names, so every new head needs a fresh review. While that review is outstanding, the `Git operations covenant` check still validates the PR\'s structure, scope, manifest and declared risk class. If those pass, the check is green and a separate `Independent review` status stays pending (yellow). That status turns green once a complete, valid approval for the current head is published. A red covenant check is a real defect: a missing or malformed section, a missing or wrong risk class on high-risk scope, a malformed `Reviewed head SHA`, a scope or manifest mismatch, an invalid review record for the current head, or a `needs-work` or `block` decision for the current head.\n\n1. Finish the work locally first. Run the project\'s tests and `python3 scripts/check_pr_readiness.py --target-ref <remote>/<integration branch> --recorded-base <full fetched base SHA>`, and fix every problem you already know about before pushing. Push once per review round, not once per fix. Keep the branch linear: to pick up new integration-branch commits, rebase onto it and push with `--force-with-lease`; never merge the integration branch into a feature branch, because the covenant rejects merge commits. Declare `Risk class: high` before the first push when the change is high risk: it touches a policy file (`AGENTS.md`, `CLAUDE.md`, `FRAMEWORK.md`, `.agentic-org.json`, `.github/`, the governance scripts, `docs/governance/`, `docs/strategy/`, `docs/operations/`, `docs/coordination/GIT_OPERATIONS_COVENANT.md` or `docs/coordination/GIT_WORK_REGISTRY.md`) or a path in the project\'s own list. The full list is `MANDATORY_HIGH_RISK_PATHS` in `scripts/framework_config.py` plus `git_governance.high_risk_paths` in `.agentic-org.json`; the `lightweight` profile defaults that key to `DEFAULT_HIGH_RISK_PATHS`, which adds the other `docs/coordination/` files. Also high risk: any file whose path contains `auth`, `security`, `billing` or `delete` (case-insensitive, e.g. `prototype/author-notes.js`), more than 20 files or more than 1,000 changed lines, or it is a release PR. When this check fails, its message names which rule applied.\n2. Get the independent review before you push when you can. Commit the work, then have the reviewer review that exact local commit against the fetched base. If it returns `needs-work` or `block`, address all of the findings in local commits, re-verify, and request one fresh review of the new commit. Push only a head the reviewer has approved, then publish that approval right away ("After every agent push" below). A `needs-work` or `block` recorded on the PR shows as a red check; one fixed locally never does.\n3. A pending `Independent review` status is not a failure; wait for review as described below. Before acting on a covenant failure, compare the PR\'s recorded `Reviewed head SHA` with the current head. If no review is recorded, or the SHAs differ, review is pending. (Older checkers reported a stale `needs-work` or `block` decision before the SHA mismatch; that is still pending.) A pending review is not a defect. Do not push again, reuse an earlier approval, or manually rerun checks before an approval is published. Follow the steps below. Only a `needs-work` or `block` recorded for the current head is a real finding; handle it as in item 2.\n4. Do not change governance scripts, workflows, `.agentic-org.json` or the covenant to make a failing check pass. If the gate itself seems wrong, report the exact failure and your proposed change to the owner and wait for approval. Policy changes go in their own PR.\n5. The local governance preflight runs the trusted base\'s covenant checker before GitHub does. Run `python3 scripts/governance_preflight.py install` once per clone (Claude Code does this at session start); after that, `git push` is blocked when the covenant would fail: merge commits, a branch behind its base, forbidden files, a reused branch, or an open PR whose scope or risk class no longer matches the branch. Write every PR body to a file and check it with `python3 scripts/governance_preflight.py check-body --body-file <file>` before `gh pr create` or `gh pr edit` (Claude Code\'s hook does this automatically and rejects `--fill` or shell-substituted bodies). When the preflight blocks you, fix the branch, or fix the PR body\'s scope or risk class with `gh pr edit` (keep its manifest for the head GitHub already has; the publisher refreshes it after the push), then push. Never bypass it with `--no-verify`.\n\n## After every agent push to a feature PR\n\nThe pushing agent owns the following steps on PR creation and every subsequent push, including rebases, amendments and pushes to drafts. Finish them in the same task without waiting for the owner to ask.\n\n1. Read the owner\'s approved scope. Load the publisher from the PR\'s trusted base into a temporary file outside the candidate tree. Run it from the repository checkout using isolated Python. The shell example uses a numeric PR number in `pr` and the repository\'s configured remote in `remote` (normally `origin`).\n\n   ```sh\n   base=$(gh pr view "$pr" --json baseRefOid --jq .baseRefOid) &&\n   git fetch --no-tags "$remote" "$base" &&\n   publisher=$(mktemp) &&\n   git show "$base:scripts/refresh_pr_review.py" > "$publisher" &&\n   pushed=$(git rev-parse HEAD) &&\n   python3 -I "$publisher" "$pr" --remote "$remote" --base "$base" --head "$pushed"\n   ```\n\n   If installing the helper for the first time, use the independently inspected rollout copy after its review, or refresh the manifest directly with trusted Git and GitHub CLI commands. If the branch is behind its target, reconcile the base safely first.\n2. Dispatch a fresh, read-only independent reviewer for the exact base and head printed by the command. Provide the authorized scope, full diff, prior findings and test evidence. Request an explicit decision, evidence and remaining limitations. The pushing agent must obtain this review even for drafts. When the head changes, restart at step 1. When the reviewer is unavailable, report the pending review.\n3. Record the reviewer\'s actual result in a temporary Markdown file using the covenant\'s review fields: risk class, reviewer, reviewer independence, decision, reviewed head SHA, policy/config version from the trusted base, evidence references, decision timestamp and expiry. Publish with `python3 -I "$publisher" "$pr" --remote "$remote" --base "$base" --head "$pushed" --review FILE`. Leave blocked findings visible and resolve them before requesting another review. A new file outside the authorized scope needs a scope decision.\n4. After an approval, the publisher waits for the current covenant to pass, reruns older failed covenant checks on that head one at a time, and verifies the results. A repeat failure needs diagnosis. Watch the remaining GitHub checks for the published head. Diagnose failures, repair stale metadata, and verify the final check result. Preserve the PR\'s draft state and existing merge authority throughout.\n'

_SINGLE_HUMAN_PUSH_GUIDANCE = "## Before opening or updating a pull request\n\n1. Finish the work locally. Run the project's tests and `python3 scripts/check_pr_readiness.py --target-ref <remote>/<integration branch> --recorded-base <full fetched base SHA>`, and fix what they find before pushing. Push once per review round, not once per fix. Keep the branch linear: rebase onto the integration branch and push with `--force-with-lease`; never merge the integration branch into a feature branch.\n2. Apply the Single-human review requirements in `docs/coordination/AGENT_STARTUP.md` before coding and again on the final diff. A high-risk change gets a fresh-context review before you push: a read-only session that did not write the change reviews the exact local commit against the fetched base. High risk means sign-in, security, stored data, money, deletion, deployment, or a policy file (`AGENTS.md`, `CLAUDE.md`, `FRAMEWORK.md`, `.agentic-org.json`, `.github/`, `docs/governance/`, `docs/strategy/`, `docs/operations/` or the framework scripts). Fix its findings in local commits and get one fresh review of the new commit. Link the independent review on the pull request as supporting evidence. Markdown cannot grant approval. Verify the authenticated decision on the pushed revision.\n3. `Product checks` and, when installed, `Evidence gate` must pass on the pushed head. Diagnose a failure before pushing again.\n4. Do not change checks, workflows or `.agentic-org.json` to make a failing check pass. Report the failure and your proposed change to the principal and wait. Policy changes go in their own pull request.\n"


def _push_guidance(config: FrameworkConfig) -> str:
    """The covenant's review-record ritual applies only where several humans merge."""

    return _COVENANT_PUSH_GUIDANCE if config.governed_mode else _SINGLE_HUMAN_PUSH_GUIDANCE


def _agent_guidance(config: FrameworkConfig) -> str:
    mission = (
        "docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md"
        if config.profile == "lightweight"
        else "docs/coordination/MISSION_PACKET_TEMPLATE.md"
    )
    return f"""# Agent instructions

Before substantive work, read `docs/coordination/AGENT_STARTUP.md`. It lists the
few files every session reads and where to look for the rest by task.

For a new app's first interface, follow “First interface for a new application”
in `FRAMEWORK.md` §III.12. Carry forward the owner's design and tool choices.
Confirm or obtain delegation for open choices before invoking a prototyping
skill, and record the source of each consequential decision in the mission.

{_gate_guidance(config)}Use `{mission}` for assignments. Follow the configured Git governance checks
for repository work. Treat human approval and evidence quality as human
decisions even when a record is mechanically validated.

{_push_guidance(config)}"""


def _control_matrix(source: Path, config: FrameworkConfig) -> str:
    raw = json.loads((source / "templates/control-matrix.json").read_text(encoding="utf-8"))
    enabled = {
        "always",
        "agent_governance",
        config.profile,
        config.git_governance.operator_mode,
        f"{config.git_governance.agent_sessions}-sessions",
    }
    if config.governed_mode:
        enabled.add("covenant")
    enabled.update(
        name
        for name in ("customer_feedback", "ai_output_discipline", "manifest_sync", "evidence_gate",
                     "operating_records", "conformance")
        if getattr(config.modules, name)
    )
    rows = [
        row
        for row in raw["controls"]
        if enabled.intersection(
            row["module"] if isinstance(row["module"], list) else [row["module"]]
        )
    ]
    lines = [
        "# Control Matrix",
        "",
        f"Generated from `templates/control-matrix.json` schema {raw['schema_version']} for the `{config.profile}` agent profile, `{config.git_governance.operator_mode}` repository operator mode, and `{config.git_governance.agent_sessions}` agent sessions.",
        "The matrix states where a control is enforced and where human judgment remains authoritative.",
        "Runtime assurance distinguishes policy documented, adapter tested (version and test evidence), and deployment enforced (environment and boundary evidence). Doctor checks artifacts; it does not certify runtime enforcement.",
        "",
        "| ID | Control | Risk addressed | Owner | Evidence | Failure behavior | Status |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        values = [
            row["id"],
            row["control"],
            row["risk"],
            row["owner"],
            row["evidence"],
            row["failure"],
            row["status"],
        ]
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in values) + " |")
    lines.extend(["", "Generated file: edit the versioned source table, then rerun the scaffold.", ""])
    return "\n".join(lines)


def _file_mapping(config: FrameworkConfig) -> dict[str, str]:
    mapping = {

        "templates/STRATEGY_TEMPLATE.md": "docs/strategy/STRATEGY.md",
        "templates/AGENT_GOVERNANCE_TEMPLATE.md": "docs/governance/AGENT_GOVERNANCE.md",
        "templates/AGENT_GOVERNANCE_SUMMARY_TEMPLATE.md": "docs/governance/AGENT_GOVERNANCE_SUMMARY.md",
        "templates/DECISIONS_TEMPLATE.md": "docs/operations/DECISIONS.md",
        "templates/EVIDENCE_LEDGER_TEMPLATE.md": "docs/operations/EVIDENCE_LEDGER.md",
        "scripts/framework_config.py": "scripts/framework_config.py",
        "scripts/check_pr_readiness.py": "scripts/check_pr_readiness.py",
        "templates/github-workflows/product-checks.yml": ".github/workflows/product-checks.yml",
    }
    if config.modules.operating_records:
        mapping.update({name: name for name in OPERATING_RECORDS})
    if config.modules.conformance:
        mapping.update({name: name for name in CONFORMANCE})
        mapping["scripts/tests/test_conformance.py"] = "scripts/tests/test_conformance.py"
    if config.modules.evidence_gate:
        mapping.update(
            {
                "templates/NOW_TEMPLATE.md": "docs/operations/NOW.md",
                "scripts/check_evidence_gate.py": "scripts/check_evidence_gate.py",
                "templates/github-workflows/evidence-gate.yml": ".github/workflows/evidence-gate.yml",
            }
        )
    if config.profile == "lightweight":
        mapping["templates/LIGHTWEIGHT_MISSION_TEMPLATE.md"] = (
            "docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md"
        )
    elif config.lease_required:
        mapping.update(
            {
                "templates/MISSION_PACKET_TEMPLATE.md": "docs/coordination/MISSION_PACKET_TEMPLATE.md",
                "templates/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md": "docs/coordination/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md",
            }
        )
    else:
        mapping.update(
            {
                "templates/SINGLE_HUMAN_MISSION_TEMPLATE.md": "docs/coordination/MISSION_PACKET_TEMPLATE.md",
                "templates/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md": "docs/coordination/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md",
            }
        )
    if config.multi_human_mode:
        mapping[".github/pull_request_template.md"] = ".github/pull_request_template.md"
    elif config.small_team_mode:
        mapping["templates/SMALL_TEAM_PULL_REQUEST_TEMPLATE.md"] = (
            ".github/pull_request_template.md"
        )
    elif config.governed_mode:  # single-human with the covenant workflow
        mapping["templates/SINGLE_HUMAN_COVENANT_PULL_REQUEST_TEMPLATE.md"] = (
            ".github/pull_request_template.md"
        )
    else:
        mapping["templates/SINGLE_HUMAN_PULL_REQUEST_TEMPLATE.md"] = (
            ".github/pull_request_template.md"
        )
    if config.multi_human_mode:
        mapping["templates/GIT_WORK_REGISTRY.md"] = "docs/coordination/GIT_WORK_REGISTRY.md"
    if config.governed_mode:
        mapping.update(
            {
                "templates/GIT_OPERATIONS_COVENANT.md": "docs/coordination/GIT_OPERATIONS_COVENANT.md",
                ".github/workflows/git-governance.yml": ".github/workflows/git-governance.yml",
                "scripts/check_git_governance.py": "scripts/check_git_governance.py",
                "scripts/create_feature_worktree.py": "scripts/create_feature_worktree.py",
                "scripts/create_release_pr.py": "scripts/create_release_pr.py",
                "scripts/refresh_pr_review.py": "scripts/refresh_pr_review.py",
                # Local preflight: the pre-push hook and Claude Code hook run the
                # trusted checker before GitHub does (governance_preflight.py).
                "scripts/governance_preflight.py": "scripts/governance_preflight.py",
                ".githooks/pre-push": ".githooks/pre-push",
                ".claude/settings.json": ".claude/settings.json",
            }
        )
    if config.modules.manifest_sync:
        mapping.update(
            {
                "templates/github-workflows/release-pr-sync.yml": ".github/workflows/release-pr-sync.yml",
                "templates/github-workflows/feature-pr-manifest-sync.yml": ".github/workflows/feature-pr-manifest-sync.yml",
                "scripts/sync_pr_manifest.py": "scripts/sync_pr_manifest.py",
            }
        )
    if config.modules.customer_feedback:
        mapping.update(
            {
                "templates/customer-feedback/FEEDBACK_HARNESS_TEMPLATE.md": "docs/customer-feedback/FEEDBACK_HARNESS.md",
                "templates/customer-feedback/BUILD_AGENT_INSTRUCTIONS_TEMPLATE.md": "docs/customer-feedback/BUILD_AGENT_INSTRUCTIONS.md",
                "templates/customer-feedback/HAPPY_PATH_REGISTRY_TEMPLATE.md": "docs/customer-feedback/HAPPY_PATHS.md",
                "templates/customer-feedback/feedback-record.md": "docs/customer-feedback/templates/feedback-record.md",
                "templates/customer-feedback/happy-path.md": "docs/customer-feedback/templates/happy-path.md",
                "templates/customer-feedback/weekly-review.md": "docs/customer-feedback/templates/weekly-review.md",
                "scripts/customer_feedback_harness.py": "scripts/customer_feedback_harness.py",
                "scripts/build_weekly_feedback_review.py": "scripts/build_weekly_feedback_review.py",
            }
        )
    if config.modules.ai_output_discipline:
        mapping["templates/AI_OUTPUT_DISCIPLINE_TEMPLATE.md"] = "docs/design/AI_OUTPUT_DISCIPLINE.md"
    return mapping


def desired_files(source: Path, config: FrameworkConfig) -> dict[str, bytes]:
    mapping = _file_mapping(config)

    review_line = (
        "- Review: `python3 scripts/operating_review.py --records docs/operations/records.json --config docs/operations/review-config.json` after operational records are configured.\n"
        if config.modules.operating_records
        else ""
    )
    result: dict[str, bytes] = {
        "docs/operations/CURRENT_CONTEXT.md": (
            "# Current operating context\n\nStatus: draft; no mission authorized.\n\n"
            "- Strategy: `docs/strategy/STRATEGY.md`\n"
            "- Current mission: unassigned; owner must link the authorized mission.\n"
            "- Unresolved decisions: strategy approval, mission owner, allocation, and evidence gates.\n"
            + review_line + "\n"
            "Owner-maintained index: update links and decisions at each handoff; summaries do not grant authority.\n"
        ).encode(),
        "AGENTS.md": _agent_guidance(config).encode(),
        "docs/coordination/AGENT_STARTUP.md": _startup(config, source).encode(),
        "docs/CONTROL_MATRIX.md": _control_matrix(source, config).encode(),
    }
    if config.modules.operating_records:
        review_config = json.loads((source / "examples/operations/review-config.json").read_text())
        review_config.update(enabled=False, owner=config.leadership.principal, sources=[])
        result["docs/operations/records.json"] = (
            json.dumps({"schema_version": 1, "current_mission": None, "versions": {}, "records": []}, indent=2) + "\n"
        ).encode()
        result["docs/operations/review-config.json"] = (json.dumps(review_config, indent=2) + "\n").encode()
    for source_name, destination in mapping.items():
        raw = (source / source_name).read_text(encoding="utf-8")
        replace_branches = Path(destination).suffix in {".md", ".yml", ".yaml"}
        rendered = (
            raw
            if Path(destination).suffix == ".py"
            else _render(raw, config, replace_branches=replace_branches)
        )
        result[destination] = rendered.encode()
    return result


def canonical_bootstrap_hashes(source: Path, config: FrameworkConfig) -> dict[str, str]:
    """Hashes accepted only for first-run files copied verbatim from this template."""

    result = {
        destination: _hash((source / source_name).read_bytes())
        for source_name, destination in _file_mapping(config).items()
    }
    result["AGENTS.md"] = _hash((source / "AGENTS.md").read_bytes())
    # GitHub templates contain the multi-human PR file before mode selection.
    result[".github/pull_request_template.md"] = _hash((source / ".github/pull_request_template.md").read_bytes())
    for relative in (".github/workflows/git-governance.yml", ".github/workflows/template-quality.yml"):
        result[relative] = _hash((source / relative).read_bytes())
    return result


def _read_manifest(target: Path) -> tuple[dict[str, str], set[str]]:
    path = target / MANIFEST_NAME
    if not path.exists():
        return {}, set()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        files = raw["files"]
        preserved = raw.get("preserved", [])
        if (
            raw.get("schema_version") != 1
            or not isinstance(files, dict)
            or not isinstance(preserved, list)
            or not all(isinstance(item, str) and item for item in preserved)
        ):
            raise ValueError
        return (
            {str(key): str(value) for key, value in files.items()},
            set(preserved),
        )
    except (OSError, json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        raise FrameworkConfigError(f"invalid {MANIFEST_NAME}; repair or remove it before applying") from exc


def plan_changes(
    target: Path,
    desired: dict[str, bytes],
    *,
    bootstrap_hashes: dict[str, str] | None = None,
    preserve_existing: set[str] | None = None,
) -> tuple[list[PlannedChange], dict[str, str]]:
    owned, recorded_preserved = _read_manifest(target)
    bootstrap_hashes = bootstrap_hashes or {}
    preserve_existing = set(preserve_existing or ()) | recorded_preserved
    changes: list[PlannedChange] = []
    for relative, content in sorted(desired.items()):
        path = target / relative
        if not path.exists():
            changes.append(PlannedChange("create", relative, content))
        elif relative in preserve_existing or relative in SEED_ONCE:
            changes.append(PlannedChange("preserve", relative))
        elif relative in ADOPTER_MERGED and path.read_bytes() != content and owned.get(relative) != _hash(path.read_bytes()):
            # The adopter's own file: keep it; MIGRATIONS.md explains the entries to merge.
            changes.append(PlannedChange("preserve", relative))
        else:
            current = path.read_bytes()
            if current == content:
                changes.append(PlannedChange("unchanged", relative))
            elif owned.get(relative) == _hash(current) or (
                not owned and bootstrap_hashes.get(relative) == _hash(current)
            ):
                changes.append(PlannedChange("update", relative, content))
            else:
                changes.append(PlannedChange("conflict", relative))
    # Only exact source-template workflows may be removed on first adoption.
    removable = dict(owned)
    if not (target / MANIFEST_NAME).exists():
        removable.update({p: h for p, h in bootstrap_hashes.items() if p.startswith(".github/workflows/")})
    for relative, old_hash in sorted(removable.items()):
        if relative in desired or relative in SEED_ONCE or relative in preserve_existing:
            continue
        path = target / relative
        if not path.exists():
            continue
        action = "remove" if _hash(path.read_bytes()) == old_hash else "conflict"
        changes.append(PlannedChange(action, relative))
    preserved = {change.path for change in changes if change.action == "preserve"}
    return changes, {
        relative: _hash(content)
        for relative, content in desired.items()
        if relative not in preserved and relative not in SEED_ONCE
    }


def install_hooks(target: Path) -> None:
    """Point the target clone at its tracked governance hooks, when it has them."""
    if not (target / ".githooks/pre-push").exists():
        return

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True)

    top = git("rev-parse", "--show-toplevel")
    # Only configure the target's own repository, never a parent repository.
    if top.returncode or Path(top.stdout.strip()).resolve() != target.resolve():
        print("HOOKS     not a Git clone yet; run python3 scripts/governance_preflight.py install")
        return
    current = git("config", "--get", "core.hooksPath").stdout.strip()
    if current == ".githooks":
        return
    if current:
        print(f"HOOKS     core.hooksPath is already {current!r}; call "
              "scripts/governance_preflight.py pre-push from that hook")
        return
    git("config", "core.hooksPath", ".githooks")
    print("HOOKS     core.hooksPath set to .githooks (governance preflight)")


def specification_source(source: Path, target: Path | None = None) -> dict[str, str | None]:
    """Name the specification an installation follows, since it is no longer copied in."""

    def git(*args: str) -> str | None:
        result = subprocess.run(["git", "-C", str(source), *args], capture_output=True, text=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    revision = None
    top = git("rev-parse", "--show-toplevel")
    # Only the framework's own clean checkout names a revision; a copy inside another
    # repository, or a clone with local edits, would record the wrong one.
    if (
        top
        and Path(top).resolve() == source.resolve()
        and (target is None or source.resolve() != target.resolve())
        and git("status", "--porcelain") == ""
    ):
        revision = git("rev-parse", "HEAD")
    version = None
    manifest = source / ".claude-plugin/plugin.json"
    if manifest.is_file():
        version = json.loads(manifest.read_text(encoding="utf-8")).get("version")
    spec = source / "FRAMEWORK.md"
    return {
        "specification": SPECIFICATION_URL + "FRAMEWORK.md",
        "version": version,
        "revision": revision,
        "sha256": _hash(spec.read_bytes()) if spec.is_file() else None,
    }


MODULE_OF = {
    **{path: "operating_records" for path in OPERATING_RECORDS},
    **{path: "conformance" for path in (*CONFORMANCE, "scripts/tests/test_conformance.py")},
    "scripts/customer_feedback_harness.py": "customer_feedback",
    "scripts/build_weekly_feedback_review.py": "customer_feedback",
}


SKIP_DIRS = {".git", ".venv", "venv", "env", "node_modules", "site-packages", "__pycache__", "build", "dist"}
SCANNED = re.compile(r"(^|/)(\.github/.*\.ya?ml|Makefile|[^/]*\.mk|[^/]*\.sh|[^/]*\.py|pyproject\.toml)$")


def _candidate_files(target: Path) -> list[str]:
    """Tracked and untracked-but-not-ignored files, so virtualenvs and caches are never read."""

    listed = subprocess.run(
        ["git", "-C", str(target), "ls-files", "-co", "--exclude-standard"],
        capture_output=True, text=True,
    )
    if listed.returncode == 0 and listed.stdout:
        names = listed.stdout.splitlines()
    else:
        names = [
            path.relative_to(target).as_posix() for path in target.rglob("*")
            if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(target).parts)
        ]
    return [name for name in names if SCANNED.search(name) and not SKIP_DIRS.intersection(name.split("/"))]


def _uses(target: Path) -> list[tuple[str, str]]:
    """(where, text) for CI, build and Python files that could run or import a script, comments removed."""

    found: list[tuple[str, str]] = []
    for name in _candidate_files(target):
        path = target / name
        if not path.is_file():
            continue
        kept = []
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.lstrip().startswith("#"):
                continue
            if not name.endswith(".py"):
                line = re.split(r"\s#", line, maxsplit=1)[0]
            kept.append(line)
        found.append((name, "\n".join(kept)))
    return found


def _import_pattern(path: str) -> re.Pattern[str]:
    """Imports of the module itself: by bare name for a top-level script, qualified inside a package."""

    parts = Path(path).with_suffix("").parts[1:]  # drop the leading "scripts"
    names = {".".join(parts[i:]) for i in range(len(parts))} if len(parts) == 1 else {".".join(parts)}
    alternatives = []
    for name in sorted(names):
        dotted = re.escape(name)
        alternatives.append(rf"(?:from|import)\s+(?:scripts\.)?{dotted}(?![\w.])")
        alternatives.append(rf"-m\s+(?:scripts\.)?{dotted}(?![\w.])")
    if len(parts) > 1:
        package, leaf = ".".join(parts[:-1]), re.escape(parts[-1])
        alternatives.append(rf"from\s+(?:scripts\.)?{re.escape(package)}\s+import\s+[^\n]*(?<![\w.]){leaf}(?![\w.])")
    return re.compile("|".join(alternatives))


# Workflows earlier framework versions installed; removing one of these is a framework decision.
RETIRED_WORKFLOWS = {"template-quality.yml", "feature-pr-manifest-sync.yml", "release-pr-sync.yml",
                     "operating-review.yml", "operating-evidence.yml"}


def _framework_workflow_names() -> set[str]:
    source = Path(__file__).resolve().parents[1]
    shipped = {path.name for folder in (".github/workflows", "templates/github-workflows")
               for path in (source / folder).glob("*.y*ml")}
    return shipped | RETIRED_WORKFLOWS


def blocked_removals(
    target: Path, changes: list[PlannedChange], allowed: frozenset[str] | set[str] = frozenset()
) -> list[tuple[str, str]]:
    """Active workflows, and scripts still used by CI, build files or remaining code, that a removal would take."""

    planned = {change.path for change in changes if change.action == "remove"}
    removed = planned - set(allowed)
    blocked = [
        (path, "an active workflow the framework never shipped, so it is the product's own; "
               "keep it with --preserve-existing PATH, or confirm removal with --allow-remove PATH")
        for path in sorted(removed)
        if path.startswith(".github/workflows/") and path.endswith((".yml", ".yaml"))
        and Path(path).name not in _framework_workflow_names()
    ]
    # A blocked workflow stays, so the scripts it runs still count as used.
    removed -= {path for path, _ in blocked}
    guarded = sorted(
        path for path in removed
        if path.startswith("scripts/") and path.endswith((".py", ".sh")) and Path(path).name != "__init__.py"
    )
    if not guarded:
        return blocked
    # Every planned removal that is not blocked will be gone, including allowed ones.
    gone = planned - {path for path, _ in blocked}
    uses = [(where, text) for where, text in _uses(target) if where not in gone]
    for path in guarded:
        by_path = re.compile(rf"(?<![\w./-]){re.escape(path)}(?![\w.])")
        # A trusted-base checkout runs it as e.g. trusted-policy/scripts/x.py, so allow a leading folder.
        by_file = re.compile(rf"(?<![\w.-]){re.escape(Path(path).name)}(?![\w.])")
        by_import = _import_pattern(path)
        users = [
            where for where, text in uses
            # In Python only an import or `-m` is a use; a path inside a string (a risk list) is not.
            if by_import.search(text) or (not where.endswith(".py") and (by_path.search(text) or by_file.search(text)))
        ]
        if not users:
            continue
        module = MODULE_OF.get(path)
        if module:
            fix = f"set modules.{module} to true"
        elif "/tests/" in path:
            fix = ("a retired framework test that depends on files this upgrade removes; "
                   "delete the step that runs it rather than keeping the file")
        else:
            fix = "this framework does not ship it; remove the reference, or keep it as your own with --preserve-existing"
        blocked.append((path, f"used by {', '.join(sorted(users)[:3])}; {fix}"))
    return blocked


def apply_changes(
    target: Path,
    changes: list[PlannedChange],
    hashes: dict[str, str],
    source_info: dict[str, str | None] | None = None,
    allowed: frozenset[str] | set[str] = frozenset(),
) -> None:
    blocked = blocked_removals(target, changes, allowed)
    if blocked:
        raise FrameworkConfigError(
            "refusing to remove file(s) still in use: " + "; ".join(f"{path} ({reason})" for path, reason in blocked)
        )
    conflicts = [change.path for change in changes if change.action == "conflict"]
    if conflicts:
        raise FrameworkConfigError(
            "refusing to overwrite or remove locally edited file(s): " + ", ".join(conflicts)
            + "; keep your edits elsewhere, or pass --preserve-existing PATH to keep a file as yours"
        )
    for change in changes:
        path = target / change.path
        if change.action in {"create", "update"}:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(change.content or b"")
            if change.path.startswith(".githooks/"):
                path.chmod(0o755)
        elif change.action == "remove":
            path.unlink()
            # Drop folders the removal emptied, such as the old .agentic-org-scaffold bundle.
            parent = path.parent
            while parent != target and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
    preserved = sorted(change.path for change in changes if change.action == "preserve")
    manifest = {
        "schema_version": 1,
        "files": dict(sorted(hashes.items())),
        "preserved": preserved,
        "seed_once": sorted(SEED_ONCE),
        "source": source_info or {"specification": SPECIFICATION_URL + "FRAMEWORK.md"},
    }
    (target / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path.cwd())
    parser.add_argument("--config", type=Path)
    parser.add_argument("--apply", action="store_true", help="Write the displayed changes")
    parser.add_argument(
        "--preserve-existing",
        action="append",
        default=[],
        metavar="PATH",
        help="Keep an existing required file human-owned; repeat for multiple paths",
    )
    parser.add_argument(
        "--allow-remove",
        action="append",
        default=[],
        metavar="PATH",
        help="Confirm removing a file the guard reports as BLOCKED; repeat for multiple paths",
    )
    args = parser.parse_args()
    target = args.target.expanduser().resolve()
    source = Path(__file__).resolve().parent.parent
    if not (source / "FRAMEWORK.md").is_file() or not (source / "templates").is_dir():
        print(
            "FAIL: run this scaffold from a clone of the framework or the installed plugin's folder; "
            "adopter repositories no longer carry a copy of the framework",
            file=sys.stderr,
        )
        raise SystemExit(1)
    try:
        config = load_framework_config(repo=target, path=args.config, required=True)
        desired = desired_files(source, config)
        changes, hashes = plan_changes(
            target,
            desired,
            bootstrap_hashes=canonical_bootstrap_hashes(source, config),
            preserve_existing=set(args.preserve_existing),
        )
        allowed = set(args.allow_remove)
        blocked = dict(blocked_removals(target, changes, allowed))
        for change in changes:
            action = "BLOCKED" if change.path in blocked else change.action.upper()
            print(f"{action:9} {change.path}" + (f"  ({blocked[change.path]})" if change.path in blocked else ""))
        if args.apply:
            apply_changes(target, changes, hashes, specification_source(source, target), allowed)
            print(f"APPLIED: {sum(c.action in {'create', 'update', 'remove'} for c in changes)} change(s)")
            install_hooks(target)
        else:
            print("DRY RUN: rerun with --apply to write these changes")
    except (FrameworkConfigError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
