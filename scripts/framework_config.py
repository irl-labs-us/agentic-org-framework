"""Shared, strictly validated configuration for Agentic Organization Framework tools."""

from __future__ import annotations

import json
import hashlib
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

CONFIG_FILENAME = ".agentic-org.json"
CONFIG_SCHEMA_VERSION = 1
PROFILES = {"lightweight", "solo", "multi"}
OPERATOR_MODES = {"single-human", "small-team", "multi-human"}
AGENT_SESSIONS = {"one", "parallel"}
DEFAULT_LEDGER_URL = "https://github.com/<org>/<repo>/issues/<lease-ledger-issue-number>"
# Generic defaults only. Project-specific shared code, schemas, migrations and
# persistence belong in the adopter's git_governance.high_risk_paths.
DEFAULT_HIGH_RISK_PATHS = (
    ".github/",
    "AGENTS.md",
    "docs/coordination/ACTIVE_TEAM.md",
    "docs/coordination/AGENT_EVALUATION_COVENANT.md",
    "docs/coordination/AGENT_OPERATING_CHARTER.md",
    "docs/coordination/CORE_ORG.md",
    "docs/coordination/DEBUG_PROTOCOL.md",
    "docs/coordination/GIT_OPERATIONS_COVENANT.md",
    "docs/coordination/GIT_WORK_REGISTRY.md",
)
MANDATORY_HIGH_RISK_PATHS = (
    ".agentic-org.json", "FRAMEWORK.md", "AGENTS.md", "CLAUDE.md",
    "scripts/framework_config.py", "scripts/check_git_governance.py",
    "scripts/check_pr_readiness.py", "scripts/create_feature_worktree.py",
    "scripts/create_release_pr.py", "scripts/sync_pr_manifest.py",
    "scripts/framework_doctor.py", "scripts/scaffold_framework.py",
    "scripts/governance_preflight.py", "scripts/refresh_pr_review.py",
    "scripts/verify_review_attestation.py", "scripts/revalidate_covenant.py",
    "scripts/preview_coderabbit.py", "scripts/review_policy.py", "scripts/sync_review_parser.py", "templates/coderabbit/",
    "scripts/operating_records.py", "scripts/operating_review.py",
    "scripts/eval_reminders.py", "scripts/run_evaluations.py", "scripts/check_evidence_gate.py", "docs/governance/", "docs/strategy/",
    "docs/operations/", "docs/coordination/GIT_OPERATIONS_COVENANT.md",
    "docs/coordination/GIT_WORK_REGISTRY.md", ".github/",
)

DEFAULT_FORBIDDEN_PATHS = (".env", ".idea/", "node_modules/")


def _configured_path_match(path: str, rule: str, *, directory_anywhere: bool) -> bool:
    if rule.endswith("/"):
        directory = rule.rstrip("/")
        if directory_anywhere:
            return directory in path.split("/")[:-1]
        return path.startswith(rule)
    if directory_anywhere:
        return path.split("/")[-1] == rule
    return path == rule


def is_high_risk(
    path: str,
    configured_paths: tuple[str, ...] = DEFAULT_HIGH_RISK_PATHS,
) -> bool:
    lowered = path.casefold()
    return (
        any(
            _configured_path_match(path, rule, directory_anywhere=False)
            for rule in (*MANDATORY_HIGH_RISK_PATHS, *configured_paths)
        )
        or any(token in lowered for token in ("auth", "security", "billing", "delete"))
    )


class FrameworkConfigError(ValueError):
    """Configuration is absent, malformed, or internally inconsistent."""


@dataclass(frozen=True)
class RepositoryConfig:
    slug: str
    remote: str
    integration_branch: str
    release_branch: str


@dataclass(frozen=True)
class LeadershipConfig:
    principal: str
    strategy_lead: str
    assurance_owner: str


@dataclass(frozen=True)
class GitGovernanceConfig:
    operator_mode: str
    agent_sessions: str
    ledger_url: str | None
    operators: tuple[str, ...]
    operators_approver: str | None
    high_risk_paths: tuple[str, ...]
    forbidden_paths: tuple[str, ...]
    covenant_workflow: bool = False


@dataclass(frozen=True)
class ModulesConfig:
    customer_feedback: bool
    ai_output_discipline: bool
    manifest_sync: bool
    agent_governance: bool
    evidence_gate: bool = True
    operating_records: bool = False
    conformance: bool = False


@dataclass(frozen=True)
class FrameworkConfig:
    schema_version: int
    profile: str
    product_name: str
    repository: RepositoryConfig
    leadership: LeadershipConfig
    git_governance: GitGovernanceConfig
    modules: ModulesConfig
    source_path: Path | None = None

    @property
    def solo_mode(self) -> bool:
        return self.git_governance.operator_mode == "single-human"

    @property
    def small_team_mode(self) -> bool:
        return self.git_governance.operator_mode == "small-team"

    @property
    def multi_human_mode(self) -> bool:
        return self.git_governance.operator_mode == "multi-human"

    @property
    def governed_mode(self) -> bool:
        """The trusted-base CI covenant applies: more than one human may merge, or a single human opted in."""
        return self.git_governance.operator_mode in {"small-team", "multi-human"} or (
            self.solo_mode and self.git_governance.covenant_workflow
        )

    @property
    def lease_required(self) -> bool:
        return self.multi_human_mode

    @property
    def parallel_sessions(self) -> bool:
        return self.git_governance.agent_sessions == "parallel"

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result.pop("source_path", None)
        # Record covenant_workflow only when it differs from the mode's default, so adopters
        # who never set it keep their policy revision.
        governance = result["git_governance"]
        if governance["covenant_workflow"] == (governance["operator_mode"] != "single-human"):
            governance.pop("covenant_workflow")
        return result


def default_config() -> FrameworkConfig:
    """Return transition defaults matching the original template constants."""

    return FrameworkConfig(
        schema_version=CONFIG_SCHEMA_VERSION,
        profile="multi",
        product_name="{Your Product}",
        repository=RepositoryConfig(
            slug="<org>/<repo>",
            remote="origin",
            integration_branch="staging",
            release_branch="main",
        ),
        leadership=LeadershipConfig(
            principal="{CEO}",
            strategy_lead="{Strategy & Portfolio Lead}",
            assurance_owner="{Assurance Owner}",
        ),
        git_governance=GitGovernanceConfig(
            operator_mode="multi-human",
            agent_sessions="parallel",
            ledger_url=DEFAULT_LEDGER_URL,
            operators=(),
            operators_approver=None,
            high_risk_paths=DEFAULT_HIGH_RISK_PATHS,
            forbidden_paths=DEFAULT_FORBIDDEN_PATHS,
            covenant_workflow=True,
        ),
        modules=ModulesConfig(
            customer_feedback=False,
            ai_output_discipline=False,
            manifest_sync=False,
            agent_governance=True,
            evidence_gate=True,
        ),
    )


def _object(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise FrameworkConfigError(f"{field} must be an object")
    return value


def _keys(value: Mapping[str, Any], allowed: set[str], field: str) -> None:
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise FrameworkConfigError(f"{field} contains unknown field(s): {', '.join(unknown)}")


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FrameworkConfigError(f"{field} must be a non-empty string")
    return value.strip()


def _boolean(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise FrameworkConfigError(f"{field} must be true or false")
    return value


def resolve_operator_mode(operator_value: Any, profile: str | None) -> str:
    """Share the profile default with tools reading just the review configuration."""
    if operator_value is None:
        profile = _string(profile, "profile")
        if profile not in PROFILES:
            raise FrameworkConfigError("Unknown framework profile")
    operator_mode = (
        _string(operator_value, "git_governance.operator_mode")
        if operator_value is not None
        else ("multi-human" if profile == "multi" else "single-human")
    )
    if operator_mode not in OPERATOR_MODES:
        raise FrameworkConfigError(
            "git_governance.operator_mode must be one of: "
            + ", ".join(sorted(OPERATOR_MODES))
        )
    return operator_mode


def _branch(value: Any, field: str) -> str:
    branch = _string(value, field)
    if (
        branch.startswith(("-", "/"))
        or branch.endswith(("/", ".", ".lock"))
        or ".." in branch
        or "@{" in branch
        or re.search(r"[\s~^:?*\\\[]", branch)
    ):
        raise FrameworkConfigError(f"{field} is not a valid branch name")
    return branch


def _names(value: Any, field: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise FrameworkConfigError(f"{field} must be an array of names")
    result = tuple(_string(item, f"{field}[{index}]") for index, item in enumerate(value))
    if len({name.casefold() for name in result}) != len(result):
        raise FrameworkConfigError(f"{field} must not contain duplicates")
    return result


def _paths(value: Any, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise FrameworkConfigError(f"{field} must be a non-empty array of relative paths")
    result: list[str] = []
    for index, item in enumerate(value):
        path = _string(item, f"{field}[{index}]")
        if path.startswith("/") or ".." in Path(path).parts or "`" in path or "\n" in path:
            raise FrameworkConfigError(f"{field}[{index}] must be a safe relative path")
        result.append(path)
    if len(set(result)) != len(result):
        raise FrameworkConfigError(f"{field} must not contain duplicates")
    return tuple(result)


def parse_framework_config(raw: Any, *, source_path: Path | None = None) -> FrameworkConfig:
    root = _object(raw, "config")
    _keys(
        root,
        {"schema_version", "profile", "product_name", "repository", "leadership", "git_governance", "modules"},
        "config",
    )
    if root.get("schema_version") != CONFIG_SCHEMA_VERSION:
        raise FrameworkConfigError("schema_version must be integer 1")
    profile = _string(root.get("profile"), "profile")
    if profile not in PROFILES:
        raise FrameworkConfigError(f"profile must be one of: {', '.join(sorted(PROFILES))}")
    product_name = _string(root.get("product_name"), "product_name")

    repository_raw = _object(root.get("repository"), "repository")
    _keys(repository_raw, {"slug", "remote", "integration_branch", "release_branch"}, "repository")
    slug = _string(repository_raw.get("slug"), "repository.slug")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", slug):
        raise FrameworkConfigError("repository.slug must be owner/repository")
    remote = _string(repository_raw.get("remote"), "repository.remote")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", remote):
        raise FrameworkConfigError("repository.remote contains unsupported characters")
    integration_branch = _branch(
        repository_raw.get("integration_branch"), "repository.integration_branch"
    )
    release_branch = _branch(repository_raw.get("release_branch"), "repository.release_branch")
    if integration_branch == release_branch:
        raise FrameworkConfigError("integration and release branches must differ")

    leadership_raw = _object(root.get("leadership"), "leadership")
    _keys(leadership_raw, {"principal", "strategy_lead", "assurance_owner"}, "leadership")
    principal = _string(leadership_raw.get("principal"), "leadership.principal")
    strategy_value = leadership_raw.get("strategy_lead")
    assurance_value = leadership_raw.get("assurance_owner")
    if profile == "lightweight":
        strategy_value = strategy_value or principal
        assurance_value = assurance_value or "Independent Reviewer"
    leadership = LeadershipConfig(
        principal=principal,
        strategy_lead=_string(strategy_value, "leadership.strategy_lead"),
        assurance_owner=_string(
            assurance_value, "leadership.assurance_owner"
        ),
    )

    governance_raw = _object(root.get("git_governance"), "git_governance")
    _keys(
        governance_raw,
        {
            "operator_mode",
            "agent_sessions",
            "ledger_url",
            "operators",
            "operators_approver",
            "high_risk_paths",
            "forbidden_paths",
            "covenant_workflow",
        },
        "git_governance",
    )
    operator_mode = resolve_operator_mode(governance_raw.get("operator_mode"), profile)
    ledger_value = governance_raw.get("ledger_url")
    ledger_url = None if ledger_value is None else _string(ledger_value, "git_governance.ledger_url")
    if operator_mode == "multi-human":
        if ledger_url is None or not re.fullmatch(
            r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+",
            ledger_url,
        ):
            raise FrameworkConfigError(
                "multi-human operator mode requires git_governance.ledger_url to be a numeric GitHub issue URL"
            )
    elif ledger_url is not None:
        raise FrameworkConfigError(
            f"{operator_mode} operator mode must set git_governance.ledger_url to null"
        )
    sessions_value = governance_raw.get("agent_sessions", "parallel")
    agent_sessions = _string(sessions_value, "git_governance.agent_sessions")
    if agent_sessions not in AGENT_SESSIONS:
        raise FrameworkConfigError(
            "git_governance.agent_sessions must be one of: "
            + ", ".join(sorted(AGENT_SESSIONS))
        )
    operators: tuple[str, ...] = ()
    operators_approver: str | None = None
    if operator_mode == "small-team":
        operators = _names(governance_raw.get("operators"), "git_governance.operators")
        if len(operators) < 2:
            raise FrameworkConfigError(
                "small-team operator mode requires git_governance.operators to name two or more people"
            )
        operators_approver = _string(
            governance_raw.get("operators_approver"), "git_governance.operators_approver"
        )
    elif "operators" in governance_raw or "operators_approver" in governance_raw:
        raise FrameworkConfigError(
            "git_governance.operators and operators_approver apply only to small-team operator mode"
        )
    governance = GitGovernanceConfig(
        operator_mode=operator_mode,
        agent_sessions=agent_sessions,
        ledger_url=ledger_url,
        operators=operators,
        operators_approver=operators_approver,
        high_risk_paths=_paths(
            governance_raw.get("high_risk_paths", list(DEFAULT_HIGH_RISK_PATHS))
            if profile == "lightweight"
            else governance_raw.get("high_risk_paths"),
            "git_governance.high_risk_paths",
        ),
        forbidden_paths=_paths(
            governance_raw.get("forbidden_paths", list(DEFAULT_FORBIDDEN_PATHS))
            if profile == "lightweight"
            else governance_raw.get("forbidden_paths"),
            "git_governance.forbidden_paths",
        ),
        covenant_workflow=_covenant_workflow(governance_raw, operator_mode),
    )

    modules_raw = _object(root.get("modules"), "modules")
    _keys(
        modules_raw,
        {"customer_feedback", "ai_output_discipline", "manifest_sync", "agent_governance", "evidence_gate",
         "operating_records", "conformance"},
        "modules",
    )
    modules = ModulesConfig(
        customer_feedback=_boolean(
            modules_raw.get("customer_feedback", False) if profile == "lightweight" else modules_raw.get("customer_feedback"),
            "modules.customer_feedback",
        ),
        ai_output_discipline=_boolean(
            modules_raw.get("ai_output_discipline", False) if profile == "lightweight" else modules_raw.get("ai_output_discipline"),
            "modules.ai_output_discipline",
        ),
        manifest_sync=_boolean(
            modules_raw.get("manifest_sync", False) if profile == "lightweight" else modules_raw.get("manifest_sync"),
            "modules.manifest_sync",
        ),
        agent_governance=_boolean(
            modules_raw.get("agent_governance", True) if profile == "lightweight" else modules_raw.get("agent_governance"),
            "modules.agent_governance",
        ),
        evidence_gate=_boolean(
            modules_raw.get("evidence_gate", True),
            "modules.evidence_gate",
        ),
        operating_records=_boolean(modules_raw.get("operating_records", False), "modules.operating_records"),
        conformance=_boolean(modules_raw.get("conformance", False), "modules.conformance"),
    )
    if not modules.agent_governance:
        raise FrameworkConfigError("modules.agent_governance must remain true")
    if operator_mode == "single-human" and modules.manifest_sync:
        raise FrameworkConfigError(
            "single-human operator mode must set modules.manifest_sync to false"
        )

    return FrameworkConfig(
        schema_version=CONFIG_SCHEMA_VERSION,
        profile=profile,
        product_name=product_name,
        repository=RepositoryConfig(
            slug=slug,
            remote=remote,
            integration_branch=integration_branch,
            release_branch=release_branch,
        ),
        leadership=leadership,
        git_governance=governance,
        modules=modules,
        source_path=source_path,
    )


def resolve_config_path(
    *, repo: str | Path = ".", explicit: str | Path | None = None
) -> Path | None:
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    candidate = Path(repo).expanduser().resolve() / CONFIG_FILENAME
    return candidate if candidate.is_file() else None


def load_framework_config(
    *,
    repo: str | Path = ".",
    path: str | Path | None = None,
    required: bool = False,
) -> FrameworkConfig:
    config_path = resolve_config_path(repo=repo, explicit=path)
    if config_path is None:
        if required:
            raise FrameworkConfigError(
                f"missing {CONFIG_FILENAME}; copy .agentic-org.example.json and configure it"
            )
        return default_config()
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise FrameworkConfigError(f"cannot read config: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise FrameworkConfigError(
            f"config is not valid JSON at line {exc.lineno}, column {exc.colno}"
        ) from exc
    return parse_framework_config(raw, source_path=config_path)


def _covenant_workflow(governance_raw: dict, operator_mode: str) -> bool:
    """Single-human repositories may opt in to the trusted-base covenant; governed modes always run it."""

    value = governance_raw.get("covenant_workflow")
    if value is None:
        return operator_mode != "single-human"
    enabled = _boolean(value, "git_governance.covenant_workflow")
    if operator_mode != "single-human" and not enabled:
        raise FrameworkConfigError(
            f"git_governance.covenant_workflow cannot be false in {operator_mode} operator mode; "
            "the covenant is required whenever more than one human may merge"
        )
    return enabled


def policy_revision(config: FrameworkConfig) -> str:
    """Bind review records to policy content, independently of schema version."""
    if config.source_path is None:
        return f"agentic-org-config/v{config.schema_version}"
    payload = json.dumps(config.to_dict(), sort_keys=True, separators=(",", ":"))
    return "agentic-org-policy/sha256:" + hashlib.sha256(payload.encode()).hexdigest()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Print the configured policy revision for review records")
    parser.add_argument("--repo", default=".")
    args = parser.parse_args()
    print(policy_revision(load_framework_config(repo=args.repo, required=True)))
