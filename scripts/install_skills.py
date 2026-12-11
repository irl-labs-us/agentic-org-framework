#!/usr/bin/env python3
"""Install the framework's skills into any agent's skills folder.

The skills follow the shared SKILL.md format (a folder per skill with `name`
and `description` frontmatter), so the same files work for Codex, Claude Code
and other agents that read skills folders:

    python3 scripts/install_skills.py                      # ~/.agents/skills (Codex and others)
    python3 scripts/install_skills.py --dest .agents/skills  # one repository only
    python3 scripts/install_skills.py --dest ~/.claude/skills

Only folders named agentic-org-* are written, and a folder of that name is
replaced only when it was installed from here.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
MARKER = "by scripts/build_plugin_skills.py"


def install(dest: Path) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    for skill in sorted(SOURCE.glob("agentic-org-*/SKILL.md")):
        target = dest / skill.parent.name
        existing = target / "SKILL.md"
        if target.exists() and not (existing.is_file() and MARKER in existing.read_text(encoding="utf-8")):
            raise SystemExit(f"refusing to replace {target}: it was not installed from this framework")
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(skill.parent, target)
        installed.append(skill.parent.name)
    return installed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dest", default="~/.agents/skills", help="skills folder (default: ~/.agents/skills)")
    args = parser.parse_args(argv)
    dest = Path(args.dest).expanduser()
    names = install(dest)
    print(f"installed {len(names)} skills into {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
