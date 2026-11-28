"""Audit Cisco IOS style device configurations against a small set of baseline rules.

Usage: python -m netkit.audit samples/edge-sw1.cfg [more.cfg ...]
Exit status is 1 if any high severity finding is reported.
"""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

HIGH, MEDIUM, LOW = "high", "medium", "low"


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str
    line_no: int | None = None  # None for a setting that is missing altogether


# (rule id, severity, message, pattern that must NOT appear)
FORBIDDEN = [
    (
        "AUD001",
        HIGH,
        "Telnet is allowed on the VTY lines",
        r"^\s*transport input .*\b(telnet|all)\b",
    ),
    (
        "AUD002",
        HIGH,
        "Default SNMP community string in use",
        r"^snmp-server community (public|private)\b",
    ),
    (
        "AUD003",
        HIGH,
        "Enable password is stored in plain text (use 'enable secret')",
        r"^enable password\b",
    ),
    ("AUD004", MEDIUM, "Unencrypted HTTP management server is enabled", r"^ip http server\b"),
]

# (rule id, severity, message, pattern that must appear)
REQUIRED = [
    (
        "AUD101",
        MEDIUM,
        "Passwords are not encrypted ('service password-encryption' missing)",
        r"^service password-encryption\b",
    ),
    ("AUD102", MEDIUM, "No NTP server configured", r"^ntp server\b"),
    (
        "AUD103",
        LOW,
        "No remote syslog host configured",
        r"^logging (host\s+)?\S*\d\S*\s*$|^logging host \S+",
    ),
]


def audit_config(text: str) -> list[Finding]:
    """Return the findings for one configuration, ordered by line number."""
    lines = text.splitlines()
    findings = []
    for rule, severity, message, pattern in FORBIDDEN:
        regex = re.compile(pattern)
        findings += [
            Finding(rule, severity, message, number)
            for number, line in enumerate(lines, start=1)
            if regex.search(line)
        ]
    for rule, severity, message, pattern in REQUIRED:
        regex = re.compile(pattern)
        if not any(regex.search(line) for line in lines):
            findings.append(Finding(rule, severity, message))
    return sorted(findings, key=lambda f: (f.line_no or 0, f.rule))


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    worst = 0
    for name in argv:
        findings = audit_config(Path(name).read_text(encoding="utf-8"))
        print(f"{name}: {len(findings)} finding(s)")
        for f in findings:
            where = f"line {f.line_no}" if f.line_no else "missing"
            print(f"  [{f.severity.upper():<6}] {f.rule} ({where}) {f.message}")
        if any(f.severity == HIGH for f in findings):
            worst = 1
    return worst


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
