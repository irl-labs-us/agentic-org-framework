"""Compare native evidence with an independent inventory. No release or trust output."""
import argparse
import json
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from framework_config import is_high_risk, MANDATORY_HIGH_RISK_PATHS, parse_framework_config, policy_revision

BINDING = ("repository", "pr", "base", "head", "base_ref", "head_ref", "scope_sha256")
TIERS = ("routine", "product", "high", "controls")
# A provider change requires a separately reviewed adapter and policy revision.
PROVIDER = "coderabbit"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def positive_id(value):
    return type(value) is int and value > 0


def compare(config, inventory, observation):
    """Evaluate one fresh pair. Inputs are observations, never credentials."""
    if (inventory["schema"] != "review-inventory/v1"
            or observation["schema"] != "review-evidence/v1"
            or observation["provider"] != PROVIDER
            or observation["evidence_verified"] is not False
            or inventory["tier"] not in TIERS):
        raise ValueError("unsupported inventory, adapter or tier")
    now = time.time()
    if (type(observation["observed_at"]) is not int
            or not 0 <= now - observation["observed_at"] < 300
            or type(inventory["expires_at"]) is not int
            or now >= inventory["expires_at"]):
        raise ValueError("stale or expired evidence")
    if inventory["policy"] != policy_revision(config):
        raise ValueError("policy mismatch")
    repo = config.repository
    # GitHub owner/repository names are case-insensitive. Refs and digests are exact.
    slugs = (inventory["repository"], observation["repository"], repo.slug)
    if (not all(isinstance(slug, str) and slug.isascii() and slug.lower() == repo.slug.lower()
                for slug in slugs)
            or any(inventory[key] != observation[key] for key in BINDING if key != "repository")
            or not all(positive_id(item["pr"]) for item in (inventory, observation))
            or inventory["base_ref"] not in (repo.integration_branch, repo.release_branch)
            or not isinstance(inventory["head_ref"], str) or not inventory["head_ref"].strip()
            or inventory["head_ref"] == inventory["base_ref"]
            or not all(re.fullmatch("[0-9a-f]{40}", inventory[key]) for key in ("base", "head"))
            or not re.fullmatch("[0-9a-f]{64}", inventory["scope_sha256"])):
        raise ValueError("scope or revision mismatch")
    paths = observation["changed_paths"]
    lines = observation["changed_lines"]
    if (not isinstance(paths, list) or not paths
            or not all(isinstance(path, str) and path for path in paths)
            or len(set(paths)) != len(paths) or type(lines) is not int or lines < 0
            or type(inventory["changed_lines"]) is not int or inventory["changed_lines"] != lines
            or inventory["changed_paths"] != paths):
        raise ValueError("incomplete or inconsistent change inventory")

    # The independent reviewer can raise the tier for semantic risk. Paths and
    # size only raise this floor. Cosmetic code defaults to product if uncertain.
    release = inventory["base_ref"] == repo.release_branch
    tier = TIERS.index(inventory["tier"])
    if not all(p.endswith((".md", ".txt")) for p in paths):
        tier = max(tier, 1)
    if (release or len(paths) > 20 or lines > 1000
            or any(is_high_risk(p, config.git_governance.high_risk_paths) for p in paths)):
        tier = max(tier, 2)
    if (observation["protected_changes"] != []
            or any("security" in p.casefold() or p.startswith((".coderabbit/", ".coderabbit."))
                   or any(p == rule or (rule.endswith("/") and p.startswith(rule))
                          for rule in MANDATORY_HIGH_RISK_PATHS) for p in paths)):
        tier = 3

    required = {"clean_start", "checks", "holds_reconciled", "scope_reviewed"}
    if config.git_governance.operator_mode != "single-human":
        required.add("covenant")
    absent = (observation["native_state"] == "absent" and observation["native_code_approved"] is False
              and "review_id" not in observation and "check_id" not in observation)
    needs_review = tier >= 1 or inventory["risk"] is not None or not absent
    if needs_review:
        required.update(("product_tests", "independent_ai_review", "provider_policy", "full_coverage"))
    if tier >= 2:
        required.update(("independent_design", "independent_testing"))
    if tier >= 3:
        required.add("owner_controls")
    if release:
        required.update(("staging_verified", "owner_release"))
    facts = inventory["observed"]
    if not isinstance(facts, dict):
        raise ValueError("invalid owner observations")
    missing = {key for key in required if facts.get(key) is not True}
    if config.governed_mode:
        missing.add("governed_mode")
    if release and inventory["head_ref"] != repo.integration_branch:
        missing.add("release_source")
    if observation["independent_holds"] != []:
        missing.add("live_hold")
    if observation["protected_changes"] != []:
        missing.add("protected_change")
    if inventory["legacy"] != "clear":
        missing.add("prior_decision")
    risk = inventory["risk"]
    if needs_review and risk not in ("Low", "Minimal"):
        missing.add("risk")
    if needs_review and (
            not positive_id(observation.get("review_id"))
            or not positive_id(observation.get("check_id"))
            or observation["native_code_approved"] is not True or observation["native_state"] != "approved"
            or any(type(inventory.get(k)) is not int or inventory[k] != observation[k]
                   for k in ("review_id", "check_id"))):
        missing.add("native_approval")
    if type(inventory["collector_exit"]) is not int or inventory["collector_exit"] != (0 if needs_review else 78):
        missing.add("collector")
    return {"schema": "review-comparison/v1",
            "expires_at": min(inventory["expires_at"], observation["observed_at"] + 300), "tier": TIERS[tier], "release": release,
            "required": sorted(required), "unmet": sorted(missing),
            "comparison": "hold" if missing else "consistent", "authorization": False,
            **{key: inventory[key] for key in BINDING}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("config", "inventory", "observation"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    try:
        report = compare(parse_framework_config(read_json(args.config), source_path=args.config),
                         read_json(args.inventory), read_json(args.observation))
    except (KeyError, AttributeError, TypeError, ValueError, OSError, RecursionError):
        print(json.dumps({"comparison": "hold", "authorization": False, "error": "invalid inputs"}))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 78 if report["unmet"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
