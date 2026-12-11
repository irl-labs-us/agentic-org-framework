#!/usr/bin/env python3
"""Check that a pull request serves the current evidence gate or carries an override.

The current gate is the single `Current gate: <id>` line in `docs/operations/NOW.md`,
read from the pull request's trusted base. The pull-request body declares the gate it
serves, or an override approved by the configured principal, in its
`## Evidence gate` section:

    ## Evidence gate

    - Serves gate: G1
    - Override reason:
    - Override approved by:
    - Override date:

Standard library only, so the workflow can run it from a bare checkout.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SECTION = "evidence gate"
GATE_LINE = re.compile(r"^Current gate:[ \t]*(?P<gate>.*?)[ \t]*$", re.MULTILINE)
GATE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
UNSET = {"", "unset", "none", "tbd", "n/a"}
FIELD = re.compile(r"^[-*][ \t]+(?P<name>[^:]+):[ \t]*(?P<value>.*)$")
DECORATION = " \t`*"
FENCE = re.compile(r"^ {0,3}(?P<fence>`{3,}|~{3,})")
BLOCK_COMMENT = re.compile(r"^ {0,3}<!--")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
FIELDS = ("serves gate", "override reason", "override approved by", "override date")


class GateError(Exception):
    """The pull request cannot be checked or does not satisfy the gate."""


@dataclass(frozen=True)
class GateResult:
    gate: str
    override: bool
    message: str


def current_gate(now_text: str) -> str:
    matches = GATE_LINE.findall(now_text)
    if len(matches) != 1:
        raise GateError(
            "NOW.md must contain exactly one 'Current gate: <id>' line; "
            f"found {len(matches)}"
        )
    gate = matches[0].strip()
    if gate.casefold() in UNSET:
        raise GateError(
            "NOW.md names no current gate. The owner sets 'Current gate: <id>' "
            "before work is merged, or approves an override in the pull request."
        )
    if not GATE_ID.match(gate):
        raise GateError(f"current gate {gate!r} must be a short id such as G1")
    return gate


def _meaningful(value: str) -> str:
    value = value.strip(DECORATION)
    if len(value) > 2 and value.startswith("_") and value.endswith("_"):
        value = value[1:-1].strip()
    if value.casefold() in UNSET or set(value) <= {"_"} or (value.startswith("<") and value.endswith(">")):
        return ""
    return value


def _hides_text(text: str) -> bool:
    """True when an unclosed comment starts an HTML block that GitHub hides.

    Only a line beginning with `<!--` (up to three spaces of indent) outside a
    fenced code block starts such a block; an inline `<!--` renders as text.
    """

    fence = None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence is None:
            if match:
                fence = match.group("fence")
            elif BLOCK_COMMENT.match(line):
                return True
        elif match and match.group("fence")[0] == fence[0] and len(match.group("fence")) >= len(fence):
            fence = None
    return False


def section_fields(body: str) -> dict[str, str]:
    text = COMMENT.sub("", body.replace("\r\n", "\n").replace("\r", "\n"))
    if _hides_text(text):
        raise GateError(
            "pull-request body has an unclosed '<!--' comment, which hides the text "
            "after it from reviewers; close or remove it"
        )
    lines = text.split("\n")
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.strip().casefold() == f"## {SECTION}"
        ),
        None,
    )
    if start is None:
        raise GateError("pull-request body is missing '## Evidence gate'")
    fields: dict[str, str] = {}
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        match = FIELD.match(line.strip())
        if not match:
            continue
        name = match.group("name").strip(DECORATION).casefold()
        if name not in FIELDS:
            continue
        if name in fields:
            raise GateError(f"'## Evidence gate' repeats '{match.group('name').strip()}'")
        fields[name] = _meaningful(match.group("value"))
    return fields


def _override(fields: dict[str, str], principal: str | None) -> str | None:
    reason = fields.get("override reason", "")
    approver = fields.get("override approved by", "")
    date = fields.get("override date", "")
    if not (reason or approver or date):
        return None
    missing = [
        label
        for label, value in (
            ("Override reason", reason),
            ("Override approved by", approver),
            ("Override date", date),
        )
        if not value
    ]
    if missing:
        raise GateError("an override needs every field; missing: " + ", ".join(missing))
    try:
        dt.date.fromisoformat(date)
    except ValueError as exc:
        raise GateError(f"Override date {date!r} must be YYYY-MM-DD") from exc
    if principal and approver.casefold() != principal.casefold():
        raise GateError(
            f"Override approved by {approver!r} does not match the principal "
            f"{principal!r} in .agentic-org.json"
        )
    return f"override approved by {approver} on {date}: {reason}"


def check(now_text: str, body: str, principal: str | None = None) -> GateResult:
    fields = section_fields(body)
    override = _override(fields, principal)
    try:
        gate = current_gate(now_text)
    except GateError:
        if override:
            return GateResult("unset", True, f"no current gate; {override}")
        raise
    served = fields.get("serves gate", "")
    if served and served.casefold() == gate.casefold():
        return GateResult(gate, False, f"serves current gate {gate}")
    if override:
        return GateResult(gate, True, f"current gate {gate}; {override}")
    if served:
        raise GateError(
            f"this work serves {served!r} but the current gate is {gate!r}. "
            "Ask the principal for an override, or change the work."
        )
    raise GateError(
        f"'## Evidence gate' names no gate. Write '- Serves gate: {gate}' "
        "if this work serves it, or record an override approved by the principal."
    )


def _principal(config_path: Path | None) -> str | None:
    if config_path is None or not config_path.is_file():
        return None
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        principal = raw["leadership"]["principal"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise GateError(f"cannot read leadership.principal from {config_path}") from exc
    if not isinstance(principal, str) or not principal.strip():
        raise GateError(f"leadership.principal in {config_path} is empty")
    return principal.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--now", type=Path, default=Path("docs/operations/NOW.md"))
    parser.add_argument("--body-file", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path(".agentic-org.json"))
    args = parser.parse_args(argv)
    try:
        principal = _principal(args.config)
        if not args.now.is_file():
            raise GateError(f"{args.now} is missing; install it with the framework scaffold")
        result = check(
            args.now.read_text(encoding="utf-8"),
            args.body_file.read_text(encoding="utf-8"),
            principal,
        )
    except (GateError, OSError) as exc:
        print(f"FAIL: {exc}")
        return 1
    label = "PASS (override)" if result.override else "PASS"
    print(f"{label}: {result.message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
