#!/usr/bin/env python3
"""Diagnose a configured Agentic Organization Framework installation."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from framework_config import FrameworkConfig, FrameworkConfigError, load_framework_config
from scaffold_framework import SEED_ONCE

PLACEHOLDERS = re.compile(
    r"\{Your Product\}|\{CEO\}|\{Strategy & Portfolio Lead\}|\{Assurance Owner\}|"
    r"\{Operators\}|\{Operators Approver\}|\{Merge Authority\}|"
    r"<org>/<repo>|<lease-ledger-issue-number>|__[A-Z_]+__"
)


def _note_framework_version(root: Path, notes: list[str]) -> None:
    """Say when this repository was generated from a different framework version."""

    framework = Path(__file__).resolve().parents[1] / ".claude-plugin/plugin.json"
    generated = root / ".agentic-org.generated.json"
    if not framework.is_file() or not generated.is_file():
        return
    try:
        current = json.loads(framework.read_text(encoding="utf-8")).get("version")
        source = json.loads(generated.read_text(encoding="utf-8")).get("source") or {}
    except (json.JSONDecodeError, AttributeError):
        return
    spec = framework.parents[1] / "FRAMEWORK.md"
    current_hash = hashlib.sha256(spec.read_bytes()).hexdigest() if spec.is_file() else None
    recorded = source.get("version")
    if recorded != current or (source.get("sha256") and source.get("sha256") != current_hash):
        notes.append(
            f"[differs] generated from framework {recorded or 'an unrecorded version'} "
            f"(specification {str(source.get('sha256') or 'unrecorded')[:12]}); this doctor is {current} "
            f"({str(current_hash)[:12]}). Rerun the scaffold from the intended framework; checks use this framework's rules."
        )


def _diagnose_disabled_modules(root: Path, config: FrameworkConfig, errors: list[str], notes: list[str]) -> None:
    """Report what an upgrade from this framework would refuse to remove because something still uses it."""

    from scaffold_framework import blocked_removals, desired_files, plan_changes

    source = Path(__file__).resolve().parents[1]
    try:
        changes, _ = plan_changes(root, desired_files(source, config))
    except (OSError, ValueError) as exc:
        notes.append(f"[unchecked] could not plan an upgrade to check for scripts still in use: {exc}")
        return
    for path, reason in blocked_removals(root, changes):
        errors.append(f"upgrade would remove {path}, which is still in use: {reason}")


def expected_paths(config: FrameworkConfig) -> set[str]:
    paths = {
        ".agentic-org.json",
        "docs/strategy/STRATEGY.md",
        "docs/operations/CURRENT_CONTEXT.md",
        "AGENTS.md",
        ".github/pull_request_template.md",
        "docs/CONTROL_MATRIX.md",
        "docs/coordination/AGENT_STARTUP.md",
        "docs/governance/AGENT_GOVERNANCE.md",
        "docs/governance/AGENT_GOVERNANCE_SUMMARY.md",
        "docs/operations/DECISIONS.md",
        "docs/operations/EVIDENCE_LEDGER.md",
        "scripts/framework_config.py",
        "scripts/check_pr_readiness.py",
        ".github/workflows/product-checks.yml",
    }
    if config.modules.operating_records:
        paths.update({"scripts/operating_records.py", "scripts/operating_review.py", "scripts/run_evaluations.py",
                      "docs/operations/records.json", "docs/operations/review-config.json"})
    if config.modules.conformance:
        paths.update({"scripts/conformance/protocol.py", "scripts/conformance/reference_adapter.py"})
    if config.profile == "lightweight":
        paths.add("docs/coordination/LIGHTWEIGHT_MISSION_TEMPLATE.md")
    else:
        paths.update(
            {
                "docs/coordination/MISSION_PACKET_TEMPLATE.md",
                "docs/coordination/SHAREABLE_AGENT_ORG_AND_COMMUNICATION_BUS.md",
            }
        )
    if config.multi_human_mode:
        paths.add("docs/coordination/GIT_WORK_REGISTRY.md")
    if config.governed_mode:
        paths.update(
            {
                ".github/workflows/git-governance.yml",
                "docs/coordination/GIT_OPERATIONS_COVENANT.md",
                "scripts/check_git_governance.py",
                "scripts/create_feature_worktree.py",
                "scripts/create_release_pr.py",
            }
        )
    if config.modules.manifest_sync:
        paths.update(
            {
                ".github/workflows/release-pr-sync.yml",
                ".github/workflows/feature-pr-manifest-sync.yml",
                "scripts/sync_pr_manifest.py",
            }
        )
    if config.modules.customer_feedback:
        paths.update(
            {
                "docs/customer-feedback/FEEDBACK_HARNESS.md",
                "docs/customer-feedback/BUILD_AGENT_INSTRUCTIONS.md",
                "docs/customer-feedback/HAPPY_PATHS.md",
                "scripts/customer_feedback_harness.py",
                "scripts/build_weekly_feedback_review.py",
            }
        )
    if config.modules.ai_output_discipline:
        paths.add("docs/design/AI_OUTPUT_DISCIPLINE.md")
    if config.modules.evidence_gate:
        paths.update(
            {
                "docs/operations/NOW.md",
                "scripts/check_evidence_gate.py",
                ".github/workflows/evidence-gate.yml",
            }
        )
    return paths


BUDGET_KEYS = ("Allocation", "Spent to date")
DOLLARS = re.compile(r"^\$?[ \t]*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(\.[0-9]{1,2})?[ \t]*(?:USD)?[ \t]*(?:\(.*\))?$")
UNSET_VALUES = {"not yet set", "not yet entered", ""}
CHECKPOINTS = (
    (100, "the phase has stopped; only explicit reauthorization resumes it"),
    (90, "stop substantive work; only a pre-authorized verification step may continue"),
    (75, "freeze scope and choose complete, narrow, disable or hand off"),
    (50, "report progress, evidence, remaining uncertainty and a forecast"),
)


def _section(text: str, heading: str) -> str | None:
    match = re.search(rf"^## {re.escape(heading)}[ \t]*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else None


def _diagnose_budget(now_text: str, notes: list[str]) -> None:
    """Report, never enforce, the checkpoint that entered dollar spend has reached (II.1, II.2)."""

    block = _section(now_text, "Budget")
    if block is None:
        notes.append(
            "[unconfigured] budget: add the ## Budget block from templates/NOW_TEMPLATE.md to "
            "docs/operations/NOW.md (MIGRATIONS); no mission starts without a dollar allocation"
        )
        return
    raw: dict[str, list[str]] = {key: [] for key in BUDGET_KEYS}
    for line in block.splitlines():
        for key in BUDGET_KEYS:
            if line.startswith(f"- {key}:"):
                raw[key].append(line.split(":", 1)[1].strip())
    values: dict[str, int | None] = {}  # whole cents, so checkpoints compare exactly
    for key, found in raw.items():
        if len(found) > 1:
            notes.append(f"[unconfigured] budget: {key} appears {len(found)} times in the ## Budget block; keep one")
            return
        value = found[0] if found else ""
        if value.lower() in UNSET_VALUES:
            values[key] = None
            continue
        match = DOLLARS.match(value)
        if not match:
            notes.append(f"[unconfigured] budget: could not read {key} {value!r} as US dollars, such as $1,200.50")
            return
        cents = (match.group(2) or ".00")[1:].ljust(2, "0")
        values[key] = int(match.group(1).replace(",", "")) * 100 + int(cents)
    allocation, spent = values.get("Allocation"), values.get("Spent to date")
    if not allocation:
        notes.append("[unconfigured] budget: set a dollar allocation above zero in docs/operations/NOW.md; no mission starts without one")
        return
    if spent is None:
        notes.append(f"[checked] budget: ${allocation / 100:,.2f} allocated; no spend entered yet")
        return
    action = next((text for limit, text in CHECKPOINTS if spent * 100 >= limit * allocation), None)
    status = "[stop]" if spent * 100 >= 90 * allocation else "[checked]"
    shown = spent * 100 // allocation  # floor, so the shown share agrees with the checkpoint
    notes.append(
        f"{status} budget: ${spent / 100:,.2f} of ${allocation / 100:,.2f} entered ({shown}%)" + (f": {action}" if action else "")
        + " (reported from NOW.md; the doctor does not enforce budgets)"
    )


# Format checks are errors. Source labels are only an obvious-label screen: a person
# decides whether a source is a real customer, so a label match is a note to review.
NOT_A_CUSTOMER = re.compile(
    r"build[ -]?chat|\bthe principal\b|product owner|\b(?:ai|coding|build) agents?\b|\bclaude\b|\bcodex\b|"
    r"chatgpt|ai-generated|\bgpt\b|gemini|\bllm\b|synthetic|simulat|persona|role-?play|rehears|desk test|dogfood|"
    r"\binternal\b|team member|\bfounder\b|\btest user\b|\bqa\b|\(me\)|^me$",
    re.I,
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CELL_SPLIT = re.compile(r"(?<!\\)\|")


def _cells(line: str) -> list[str]:
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [cell.strip().replace("\\|", "|") for cell in CELL_SPLIT.split(inner)]


def _diagnose_ledger(text: str, notes: list[str], errors: list[str]) -> None:
    """Check the evidence ledger table: six fields, a real date, no email, no obvious non-customer label (III.9)."""

    from datetime import date

    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.lstrip().startswith("|") and _cells(line)[:2] == ["Date", "Source (anonymized)"]),
        None,
    )
    if start is None:
        errors.append("evidence ledger: no table with the header | Date | Source (anonymized) | …")
        return
    valid = 0
    for number, line in enumerate(_table_rows(lines, start + 1), 1):
        cells = _cells(line)
        where = f"evidence ledger row {number}"
        problems = []
        if len(cells) != 6 or not all(cells):
            errors.append(f"{where}: needs all six fields (date, source, what they did or said, journey, decision, next step)")
            continue
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[0]):
                raise ValueError(cells[0])
            date.fromisoformat(cells[0])
        except ValueError:
            problems.append("date must be a real YYYY-MM-DD date")
        if any(EMAIL.search(cell) for cell in cells):
            problems.append("contains an email address; anonymize it")
        for problem in problems:
            errors.append(f"{where}: {problem}")
        flagged = (
            f"source {cells[1]!r}" if NOT_A_CUSTOMER.search(cells[1])
            else f"what they did or said {cells[2]!r}" if re.search(r"rehears|simulat|synthetic|persona", cells[2], re.I)
            else None
        )
        if flagged:
            notes.append(
                f"[review] {where}: {flagged} suggests a non-customer; if no real customer produced it, "
                "move it to docs/operations/DECISIONS.md"
            )
        elif not problems:
            valid += 1
    end = start + 1 + sum(1 for _ in _raw_table(lines, start + 1))
    if any(line.lstrip().startswith("|") for line in lines[end:]):
        notes.append(
            "[review] evidence ledger: table rows after the ledger table are not checked; "
            "if they are customer observations, move them into the one ledger table"
        )
    notes.append(f"[checked] evidence ledger: {valid} customer observation(s) passed the format and label checks")


def _raw_table(lines: list[str], index: int):
    for line in lines[index:]:
        if not line.lstrip().startswith("|"):
            return
        yield line


def _table_rows(lines: list[str], index: int):
    for line in _raw_table(lines, index):
        if set(line.replace("|", "").strip()) <= {"-", " ", ":"}:
            continue
        yield line


def _diagnose_gate(now_path: Path, notes: list[str], errors: list[str], gate_checker) -> None:
    now_text = now_path.read_text(encoding="utf-8")
    gates = gate_checker.GATE_LINE.findall(now_text)
    if len(gates) == 1 and gates[0].strip().casefold() in gate_checker.UNSET:
        notes.append(
            "[unconfigured] evidence gate: docs/operations/NOW.md names no current gate; "
            "every pull request needs a principal-approved override until the owner sets one"
        )
        return
    try:
        notes.append(f"[checked] evidence gate: current gate {gate_checker.current_gate(now_text)}")
    except gate_checker.GateError as exc:
        errors.append(f"docs/operations/NOW.md: {exc}")


def diagnose(root: Path, config: FrameworkConfig) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes = [
        f"[checked] configuration: schema {config.schema_version}, agent profile {config.profile}, operator mode {config.git_governance.operator_mode}, agent sessions {config.git_governance.agent_sessions}",
        f"[checked] branches: {config.repository.integration_branch} -> {config.repository.release_branch}",
    ]
    expected = expected_paths(config)
    for relative in sorted(expected):
        path = root / relative
        if not path.is_file():
            errors.append(f"missing required file: {relative}")
            continue
        if path.suffix in {".md", ".yml", ".yaml"}:
            match = PLACEHOLDERS.search(path.read_text(encoding="utf-8"))
            if match:
                errors.append(f"unresolved placeholder {match.group(0)!r} in {relative}")

    now_path = root / "docs/operations/NOW.md"
    if config.modules.evidence_gate and now_path.is_file():
        try:
            import check_evidence_gate as gate_checker
        except ImportError:
            gate_checker = None  # the framework running this doctor lacks the checker
        if gate_checker is not None:
            _diagnose_gate(now_path, notes, errors, gate_checker)
    if now_path.is_file():
        _diagnose_budget(now_path.read_text(encoding="utf-8"), notes)
    ledger = root / "docs/operations/EVIDENCE_LEDGER.md"
    if ledger.is_file():
        _diagnose_ledger(ledger.read_text(encoding="utf-8"), notes, errors)
    _note_framework_version(root, notes)
    _diagnose_disabled_modules(root, config, errors, notes)
    summary = root / "docs/governance/AGENT_GOVERNANCE_SUMMARY.md"
    if summary.is_file() and "Charter version summarized: [version]" in summary.read_text(encoding="utf-8"):
        notes.append(
            "[unconfigured] governance summary: set its charter version and copy product-specific "
            "prohibitions from docs/governance/AGENT_GOVERNANCE.md"
        )
    product_checks = root / ".github/workflows/product-checks.yml"
    if product_checks.is_file():
        product_text = product_checks.read_text(encoding="utf-8")
        if "# product-checks: not configured" in product_text:
            notes.append(
                "[unconfigured] product checks: replace the configuration step in "
                ".github/workflows/product-checks.yml with the product's test and lint commands"
            )
        elif not re.search(r"^ {4,}name:\s*[\"']?Product checks[\"']?\s*$", product_text, re.MULTILINE):
            notes.append(
                "[warning] product checks: no job in .github/workflows/product-checks.yml is named "
                "'Product checks', so a required status check of that name never reports"
            )

    git_root = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if git_root.returncode == 0:
        remote = config.repository.remote
        remote_url = subprocess.run(
            ["git", "-C", str(root), "remote", "get-url", remote],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if remote_url.returncode:
            errors.append(f"configured Git remote does not exist: {remote}")
        else:
            for branch in (
                config.repository.integration_branch,
                config.repository.release_branch,
            ):
                remote_ref = f"refs/remotes/{remote}/{branch}"
                known_ref = subprocess.run(
                    ["git", "-C", str(root), "show-ref", "--verify", "--quiet", remote_ref],
                    check=False,
                )
                if known_ref.returncode:
                    errors.append(
                        f"configured remote branch is not present in local refs: {remote}/{branch}; "
                        "fetch it or create the branch before activation"
                    )
            if not any("configured remote branch" in error for error in errors):
                notes.append("[checked] configured remote branches exist in local refs")
    else:
        notes.append("[unconfigured] Git remote branches: target is not a Git repository")

    if git_root.returncode == 0 and (root / ".githooks/pre-push").is_file():
        hooks_path = subprocess.run(
            ["git", "-C", str(root), "config", "--get", "core.hooksPath"],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ).stdout.strip()
        if hooks_path == ".githooks":
            notes.append("[checked] local governance preflight hook is active (core.hooksPath)")
        elif hooks_path:
            notes.append(
                f"[manual] core.hooksPath is {hooks_path!r}: call "
                "`python3 scripts/governance_preflight.py pre-push \"$@\"` from that pre-push hook"
            )
        else:
            notes.append(
                "[unconfigured] local governance preflight hook: run "
                "python3 scripts/governance_preflight.py install"
            )
        settings = root / ".claude/settings.json"
        if not settings.is_file() or "governance_preflight.py" not in settings.read_text(
            encoding="utf-8", errors="replace"
        ):
            notes.append(
                "[unconfigured] Claude Code governance hooks: merge the SessionStart and PreToolUse "
                "entries from the framework's .claude/settings.json (see MIGRATIONS.md)"
            )

    optional_workflows = {
        ".github/workflows/git-governance.yml",
        ".github/workflows/release-pr-sync.yml",
        ".github/workflows/feature-pr-manifest-sync.yml",
    }
    if not config.governed_mode:
        for relative in sorted(optional_workflows):
            if (root / relative).exists():
                errors.append(
                    f"single-human operator mode must not install coordination workflow: {relative}"
                )
    elif not config.modules.manifest_sync:
        for relative in sorted(optional_workflows):
            if relative.endswith("git-governance.yml"):
                continue
            if (root / relative).exists():
                errors.append(f"manifest_sync is disabled but active workflow exists: {relative}")

    required_controls = {
        "config-validation",
        "agent-governance",
        "runtime-boundaries",
        "runtime-continuity",
    }
    if config.modules.conformance:
        required_controls.add("runtime-conformance")
    if config.governed_mode:
        required_controls.update({"git-governance", "authorized-scope", "candidate-bound-review"})
    if config.multi_human_mode:
        required_controls.add("lease-ledger")
    else:
        required_controls.add("repository-readiness")
    if config.small_team_mode:
        required_controls.update({"operator-roster", "claim-and-draft", "self-merge-review"})
    if config.parallel_sessions:
        required_controls.add("parallel-sessions")
    for module in ("manifest_sync", "customer_feedback", "ai_output_discipline", "evidence_gate"):
        if getattr(config.modules, module):
            required_controls.add(module.replace("_", "-"))
    matrix_path = root / "docs/CONTROL_MATRIX.md"
    if matrix_path.is_file():
        matrix = matrix_path.read_text(encoding="utf-8")
        missing_controls = sorted(
            control for control in required_controls if f"| {control} |" not in matrix
        )
        if missing_controls:
            errors.append("control matrix missing applicable control(s): " + ", ".join(missing_controls))

    manifest_path = root / ".agentic-org.generated.json"
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for relative, expected_hash in manifest["files"].items():
                if relative in SEED_ONCE:
                    continue  # Safe v1 migration: completed owner records are not generated drift.
                path = root / relative
                actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
                if actual != expected_hash:
                    errors.append(f"generated file drift: {relative}")
            preserved = manifest.get("preserved", [])
            if not isinstance(preserved, list) or not all(
                isinstance(relative, str) for relative in preserved
            ):
                errors.append("invalid preserved file list in .agentic-org.generated.json")
            elif preserved:
                notes.append(
                    "[manual] preserved human-owned framework files: "
                    + ", ".join(sorted(preserved))
                )
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            errors.append("invalid .agentic-org.generated.json")
    else:
        notes.append("[unconfigured] generated ownership manifest: run scaffold_framework.py --apply")
    guide = "docs/coordination/ENGINEERING.md"
    startup = root / "docs/coordination/AGENT_STARTUP.md"
    if startup.is_file() and guide in startup.read_text(encoding="utf-8"):
        if not (root / guide).is_file():
            errors.append(f"startup references missing engineering guide: {guide}")
        else:
            notes.append("[checked] engineering guide is linked and present")
    else:
        notes.append(f"[manual] review adoption of {guide} in project startup guidance")
    convention_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "AGENTS.md", root / "CLAUDE.md")
        if path.is_file()
    )
    if "docs/coordination/AGENT_STARTUP.md" in convention_text:
        notes.append("[checked] agent convention links the generated startup instructions")
    else:
        notes.append("[unconfigured] link docs/coordination/AGENT_STARTUP.md from AGENTS.md or CLAUDE.md")
    if any(
        "SOLO_MODE =" in (root / relative).read_text(encoding="utf-8")
        for relative in ("scripts/check_git_governance.py", "scripts/check_pr_readiness.py")
        if (root / relative).is_file()
    ):
        notes.append("[manual] legacy SOLO_MODE constants remain compatibility fallbacks; config is authoritative")
    notes.append("[checked] local controls: configuration and installed artifacts")
    notes.append("[manual] policy approval and evidence quality remain human decisions")
    notes.append("[unconfigured] remote controls: use --github after repository setup")
    return errors, notes


def _require_checks(
    config: FrameworkConfig, branch: str, required: list[str], errors: list[str], notes: list[str]
) -> None:
    result = subprocess.run(
        ["gh", "api", f"repos/{config.repository.slug}/branches/{branch}/protection"],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode:
        errors.append(
            f"{branch} has no readable branch protection ({result.stderr.strip()}); "
            f"require status check(s): {', '.join(required)}"
        )
        return
    try:
        checks = json.loads(result.stdout).get("required_status_checks") or {}
    except json.JSONDecodeError:
        errors.append(f"GitHub returned invalid branch protection data for {branch}")
        return
    contexts = set(checks.get("contexts") or [])
    contexts.update(item.get("context") for item in checks.get("checks") or [] if item.get("context"))
    missing = [name for name in required if name not in contexts]
    if missing:
        errors.append(f"{branch} does not require status check(s): {', '.join(missing)}")
    else:
        notes.append(f"[enforced] GitHub protection: {branch} requires {', '.join(required)}")


def diagnose_github(config: FrameworkConfig) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    if not config.governed_mode:
        notes.append(
            "[manual] single-human operator mode: no Git governance status check or lease ledger required"
        )
        required = ["Product checks"] + (["Evidence gate"] if config.modules.evidence_gate else [])
        _require_checks(config, config.repository.integration_branch, required, errors, notes)
        return errors, notes
    if config.small_team_mode:
        notes.append(
            "[manual] small-team operator mode: no lease ledger; the claim is the assigned ticket plus a draft PR"
        )
    for branch in (config.repository.integration_branch, config.repository.release_branch):
        result = subprocess.run(
            ["gh", "api", f"repos/{config.repository.slug}/branches/{branch}/protection"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if result.returncode:
            errors.append(f"cannot inspect GitHub protection for {branch}: {result.stderr.strip()}")
            continue
        try:
            protection = json.loads(result.stdout)
        except json.JSONDecodeError:
            errors.append(f"GitHub returned invalid branch protection data for {branch}")
            continue
        checks = protection.get("required_status_checks") or {}
        contexts = set(checks.get("contexts") or [])
        contexts.update(item.get("context") for item in checks.get("checks") or [] if item.get("context"))
        # The covenant check passes while review is pending; the separate
        # "Independent review" status carries the current-head approval.
        missing = [name for name in ("Git operations covenant", "Independent review") if name not in contexts]
        if missing:
            errors.append(f"{branch} does not require status check(s): {', '.join(missing)}")
        elif not checks.get("strict"):
            errors.append(f"{branch} does not require branches to be up to date before merge")
        else:
            notes.append(
                f"[enforced] GitHub protection: {branch} requires current Git operations covenant "
                "and Independent review"
            )
    if config.multi_human_mode and config.git_governance.ledger_url:
        match = re.fullmatch(
            r"https://github\.com/([^/]+/[^/]+)/issues/(\d+)",
            config.git_governance.ledger_url,
        )
        if match:
            result = subprocess.run(
                ["gh", "api", f"repos/{match.group(1)}/issues/{match.group(2)}"],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            if result.returncode:
                errors.append(f"cannot reach configured lease ledger: {result.stderr.strip()}")
            else:
                issue = json.loads(result.stdout)
                if issue.get("state") != "open":
                    errors.append("configured lease ledger issue is not open")
                else:
                    notes.append("[enforced] configured lease ledger is reachable and open")
    return errors, notes


def diagnose_readiness(root: Path, level: str, *, now: str | None = None) -> tuple[list[str], list[str]]:
    """Readiness is separate from installation and never authenticates declarations."""
    errors: list[str] = []
    notes = [f"[checked] requested readiness: {level}"]
    strategy = root / "docs/strategy/STRATEGY.md"
    if not strategy.is_file():
        errors.append("mission readiness requires docs/strategy/STRATEGY.md")
    records = root / "docs/operations/records.json"
    if not records.is_file():
        errors.append("readiness requires configured docs/operations/records.json with strategy, mission, owners, decisions, and evidence")
        return errors, notes
    try:
        from operating_records import load, clock, readiness
        result = readiness(load(records), clock(now))
        errors.extend(str(error) for error in result.get("errors", []))
        errors.extend(str(issue) for issue in result.get("issues", []))
        if not result.get("complete") and not errors:
            errors.append("operational records are incomplete")
        if level == "production" and not result.get("authenticated", False):
            errors.append("production readiness requires authenticated external approval and deployment-boundary evidence; recorded declarations alone do not establish approval")
        notes.append("[manual] readiness checks record completeness; policy acceptance remains a human decision")
    except (ImportError, OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"cannot evaluate operating readiness: {exc}")
    return errors, notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--config", type=Path)
    parser.add_argument("--github", action="store_true", help="Also inspect GitHub branch protection")
    parser.add_argument("--readiness", choices=("installation", "mission", "production"), default="installation")
    parser.add_argument("--now", help="ISO timestamp for reproducible readiness checks")
    args = parser.parse_args()
    root = args.repo.expanduser().resolve()
    try:
        config = load_framework_config(repo=root, path=args.config, required=True)
        errors, notes = diagnose(root, config)
        if args.readiness != "installation":
            readiness_errors, readiness_notes = diagnose_readiness(root, args.readiness, now=args.now)
            errors.extend(readiness_errors)
            notes.extend(readiness_notes)
        if args.github:
            github_errors, github_notes = diagnose_github(config)
            errors.extend(github_errors)
            notes = [note for note in notes if "remote controls:" not in note]
            notes.extend(github_notes or ["[checked] remote controls: no passing controls found"])
    except FrameworkConfigError as exc:
        errors, notes = [str(exc)], []
    for note in notes:
        print(f"OK: {note}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if errors:
        raise SystemExit(1)
    print("PASS: framework installation is consistent" if args.readiness == "installation" else f"PASS: {args.readiness} readiness checks passed")


if __name__ == "__main__":
    main()
