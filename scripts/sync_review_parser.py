"""Refresh the embedded legacy parsers in a trusted framework source checkout.

Uses only the standard library. The isolated preflight and publisher must
remain executable without importing code from the candidate checkout.
"""
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BEGIN = b"# BEGIN shared PR section parser\n"
END = b"# END shared PR section parser\n"


def extract(data):
    if data.count(BEGIN) != 1 or data.count(END) != 1 or data.index(BEGIN) >= data.index(END):
        raise ValueError("expected one ordered pair of shared PR section parser markers")
    return data[data.index(BEGIN):data.index(END) + len(END)]


def parser_copies():
    canonical = extract((SCRIPTS / "check_git_governance.py").read_bytes())
    for path in (SCRIPTS / "governance_preflight.py", SCRIPTS / "refresh_pr_review.py"):
        data = path.read_bytes()
        yield path, data, data.replace(extract(data), canonical)


if __name__ == "__main__":
    # Check both destinations before writing either file.
    for path, actual, expected in list(parser_copies()):
        if actual != expected:
            path.write_bytes(expected)
