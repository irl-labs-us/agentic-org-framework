#!/usr/bin/env python3
"""Install the framework's skills into any agent's skills folder.

The skills follow the shared SKILL.md format (a folder per skill with `name`
and `description` frontmatter), so the same files work for Codex and other
agents that read a skills folder:

    python3 scripts/install_skills.py                        # ~/.agents/skills (Codex and others)
    python3 scripts/install_skills.py --dest .agents/skills  # one repository only

Use one route per agent: Claude Code users who install the `agentic-org`
plugin should not also copy the skills into ~/.claude/skills, or every skill
appears twice.

Only folders named agentic-org-* are written. Every target is checked before
anything is copied: a folder is replaced only when it was installed from here,
and a symlinked target is refused. Folders installed from here whose skill no
longer exists are removed.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"
MARKER = "by scripts/build_plugin_skills.py"
PATTERN = "agentic-org-*"


def _ours(folder: Path) -> bool:
    skill = folder / "SKILL.md"
    return not folder.is_symlink() and not skill.is_symlink() and skill.is_file() and MARKER in skill.read_text(encoding="utf-8")


def install(dest: Path) -> list[str]:
    sources = sorted(path.parent for path in SOURCE.glob(f"{PATTERN}/SKILL.md"))
    names = [source.name for source in sources]
    problems = []
    for name in names:
        target = dest / name
        if target.is_symlink():
            problems.append(f"{target} is a symlink; remove it to install a copy")
        elif target.exists() and not _ours(target):
            problems.append(f"{target} was not installed from this framework")
    if problems:
        raise SystemExit("refusing to install; nothing was changed:\n  " + "\n  ".join(problems))
    dest.mkdir(parents=True, exist_ok=True)
    for stale in sorted(dest.glob(PATTERN)):
        if stale.name not in names and _ours(stale):
            shutil.rmtree(stale)
    for source in sources:
        target = dest / source.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
    return names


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
