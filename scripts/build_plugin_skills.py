#!/usr/bin/env python3
"""Generate the plugin's skills from FRAMEWORK.md, or check they are current.

FRAMEWORK.md stays the single source. Each skill under `skills/` carries the
sections an agent needs for one kind of task, so Claude Code loads that part on
demand instead of the whole specification.

    python3 scripts/build_plugin_skills.py           # write skills/
    python3 scripts/build_plugin_skills.py --check   # fail if skills/ is stale
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "FRAMEWORK.md"
SKILLS_DIR = ROOT / "skills"
HEADING = re.compile(r"^(#{2,3}) (.+?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    sections: tuple[str, ...]  # heading prefixes, e.g. "### III.8" or "## Part V"


SKILLS = (
    Skill("engineering-design", "Design a material change, trace ownership and dependencies, or challenge a high-risk design before implementation.", ('### V.7 ',)),
    Skill("testing", "Select acceptance, regression, concurrency, recovery and upgrade tests based on failure modes.", ('### V.7 ', '### V.8 ')),
    Skill("code-review", "Independently review implementation evidence, diagnose recurring findings and capture prevention lessons.", ('### V.7 ', '### V.8 ', '### V.9 ')),
    Skill(
        "strategy",
        "Agentic Organization Framework, Part I: writing, testing or revising a product's Strategy Constitution. Use when drafting or changing docs/strategy/STRATEGY.md or deciding whether work fits the strategy.",
        ("## Part I ",),
    ),
    Skill(
        "budget",
        "Agentic Organization Framework, Part II: funding, scoping and stopping work. Use when starting or sizing a mission, at a 50/75/90% budget checkpoint, after a second failed attempt, choosing priorities, setting or moving an evidence gate, or running the weekly portfolio review.",
        ("## Part II ", "## Appendix A "),
    ),
    Skill(
        "organization",
        "Agentic Organization Framework, Part III roles and missions: leadership, build lanes, mission overlays, communication, decision rights, product lifecycle, first interface for a new app, and scoped context. Use when assigning a mission, writing a mission packet, handing off, or designing a new app's first interface.",
        (
            "### III.1 ", "### III.2 ", "### III.3 ", "### III.4 ", "### III.5 ",
            "### III.6 ", "### III.7 ", "### III.12 ", "### III.14 ",
            "## Appendix D ", "## Appendix E ",
        ),
    ),
    Skill(
        "git",
        "Agentic Organization Framework §III.8: Git and integration discipline by operator mode. Use when branching, committing, opening or updating a pull request, resolving overlap between agent sessions, or merging.",
        ("### III.8 ",),
    ),
    Skill(
        "customer-feedback",
        "Agentic Organization Framework §III.9: customer feedback and happy-path discipline. Use when recording customer evidence, maintaining happy paths, or running the weekly feedback review.",
        ("### III.9 ",),
    ),
    Skill(
        "ai-output",
        "Agentic Organization Framework §III.10: AI-generated output discipline. Use when a mission produces user-facing creative or generated output.",
        ("### III.10 ",),
    ),
    Skill(
        "governance",
        "Agentic Organization Framework §III.11 and §III.13: agent governance and runtime harness requirements. Use before production use of an agent, for a high-risk change, a policy exception, or when the governance summary does not settle a question.",
        ("### III.11 ", "### III.13 "),
    ),
    Skill(
        "evaluation",
        "Agentic Organization Framework, Part IV: evaluating agent work. Use when reviewing or scoring an agent's work, or judging whether added complexity is justified.",
        ("## Part IV ",),
    ),
    Skill(
        "debugging",
        "Agentic Organization Framework, Part V: debugging and escalation. Use when blocked, triaging an incident, after a second failed attempt on the same blocker, or writing an escalation packet or debug case.",
        ("## Part V ", "## Appendix B ", "## Appendix C "),
    ),
    Skill(
        "guardrails",
        "Agentic Organization Framework, Part VI: postmortem-derived guardrails. Use before proposing or funding foundational, platform or cost-saving work.",
        ("## Part VI ",),
    ),
    Skill(
        "adopt",
        "Agentic Organization Framework, Part VII: adopting or upgrading the framework in a repository. Use when setting up the framework, choosing a profile or operator mode, or running the scaffold and doctor.",
        ("## Part VII ", "## Operational entry points"),
    ),
)


def _sections(text: str) -> list[tuple[int, str, list[str]]]:
    """Split into (level, heading, lines), ignoring headings inside code fences."""

    result: list[tuple[int, str, list[str]]] = []
    in_fence = False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
        match = None if in_fence else HEADING.match(line)
        if match:
            result.append((len(match.group(1)), line, [line]))
        elif result:
            result[-1][2].append(line)
    return result


def extract(text: str, prefix: str) -> str:
    sections = _sections(text)
    for index, (level, heading, lines) in enumerate(sections):
        if heading.startswith(prefix) or heading == prefix.rstrip():
            body = list(lines)
            for next_level, _, next_lines in sections[index + 1 :]:
                if next_level <= level:
                    break
                body.extend(next_lines)
            return "\n".join(body).strip("\n").removesuffix("---").rstrip()
    raise SystemExit(f"FRAMEWORK.md has no heading starting with {prefix!r}")


LINK = re.compile(r"\]\((?!https?://|mailto:|#|/)([^)\s]+)\)")
REPOSITORY = "https://github.com/irl-labs-us/agentic-org-framework/blob/main/"
# Skills are installed into shared folders (~/.agents/skills, Codex, Claude Code),
# so every name carries the framework prefix to avoid colliding with other skills.
PREFIX = "agentic-org-"


def _relink(text: str) -> str:
    """Make repository-relative links absolute, so a skill copied anywhere still resolves."""

    return LINK.sub(lambda match: f"]({REPOSITORY}{match.group(1)})", text)


def render(skill: Skill, text: str) -> str:
    digest = hashlib.sha256(text.encode()).hexdigest()[:12]
    parts = _relink("\n\n".join(extract(text, prefix) for prefix in skill.sections))
    return (
        f"---\nname: {PREFIX}{skill.name}\ndescription: {json.dumps(skill.description, ensure_ascii=False)}\n---\n\n"
        f"<!-- Generated from FRAMEWORK.md ({digest}) by scripts/build_plugin_skills.py. Do not edit. -->\n\n"
        f"{parts}\n"
    )


def desired() -> dict[Path, str]:
    text = SPEC.read_text(encoding="utf-8")
    return {SKILLS_DIR / f"{PREFIX}{skill.name}" / "SKILL.md": render(skill, text) for skill in SKILLS}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    files = desired()
    expected = {path.relative_to(ROOT) for path in files}
    present = {path.relative_to(ROOT) for path in SKILLS_DIR.glob("*/SKILL.md")} if SKILLS_DIR.exists() else set()
    if args.check:
        stale = sorted(
            str(path.relative_to(ROOT))
            for path, content in files.items()
            if not path.is_file() or path.read_text(encoding="utf-8") != content
        )
        extra = sorted(str(path) for path in present - expected)
        if stale or extra:
            print("FAIL: plugin skills are out of date; run python3 scripts/build_plugin_skills.py")
            for path in stale + extra:
                print(f"  {path}")
            return 1
        print(f"PASS: {len(files)} plugin skills match FRAMEWORK.md")
        return 0
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    for path in present - expected:
        (ROOT / path).unlink()
    print(f"wrote {len(files)} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
