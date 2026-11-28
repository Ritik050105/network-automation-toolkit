"""Turn raw 'show' command output into structured data using the ntc-templates TextFSM library.

Usage: python -m netkit.parse cisco_ios "show ip interface brief" samples/show_ip_int_brief.txt
"""

import json
import sys
from pathlib import Path

from ntc_templates.parse import parse_output


def parse_show(platform: str, command: str, text: str) -> list[dict[str, str]]:
    """Parse `text` (the output of `command` on `platform`) into a list of row dictionaries."""
    return parse_output(platform=platform, command=command, data=text)


def interfaces_not_up(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Rows of 'show ip interface brief' whose status or line protocol is not 'up'."""
    return [r for r in rows if r["status"].lower() != "up" or r["proto"].lower() != "up"]


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    platform, command, path = argv
    print(
        json.dumps(parse_show(platform, command, Path(path).read_text(encoding="utf-8")), indent=2)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
