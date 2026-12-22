"""Inspect a local product handoff snapshot without contacting a service."""
import argparse
import json
from pathlib import Path
import re


def unique_fields(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError("duplicate JSON field")
        record[key] = value
    return record


def require_text(record, field, pattern=None):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing or empty {field}")
    if pattern and not re.fullmatch(pattern, value):
        raise ValueError(f"invalid {field}")
    return value


def validate(record):
    """Return counts of observations. A complete record can include failures."""
    if not isinstance(record, dict):
        raise ValueError("expected a handoff object")
    if record.keys() - {"source", "pull_request", "head", "owner", "outcome", "criteria", "brief", "prototype"}:
        raise ValueError("unexpected handoff field")
    require_text(record, "source", r"linear:[A-Z][A-Z0-9]*-[1-9][0-9]*|mission:[A-Za-z0-9][A-Za-z0-9._-]*")
    require_text(record, "pull_request", r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+#[1-9][0-9]*")
    head = require_text(record, "head", r"[0-9a-f]{40}")
    for field in ("owner", "outcome"):
        require_text(record, field)
    for field in ("brief", "prototype"):
        if field in record:
            require_text(record, field)
    rows = record.get("criteria")
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected at least one acceptance criterion")
    seen = set()
    counts = {"pass": 0, "fail": 0, "unknown": 0}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid criterion")
        if row.keys() - {"id", "expected", "evidence", "revision", "result"}:
            raise ValueError("unexpected criterion field")
        key = require_text(row, "id", r"AC-[1-9][0-9]*")
        if key in seen:
            raise ValueError("duplicate criterion")
        seen.add(key)
        require_text(row, "expected")
        require_text(row, "evidence")
        if row.get("revision") != head:
            raise ValueError("evidence does not match the PR revision")
        result = require_text(row, "result", r"pass|fail|unknown")
        counts[result] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
        counts = validate(data)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps({"observations": counts, "authorization": False}))


if __name__ == "__main__":
    main()
