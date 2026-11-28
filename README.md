# network-automation-toolkit

[![CI](https://github.com/Ritik050105/network-automation-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Ritik050105/network-automation-toolkit/actions/workflows/ci.yml)

Three small, tested Python tools for everyday network engineering tasks. Each one is a plain
command line tool and an importable function.

| Tool | What it does | Built on |
| --- | --- | --- |
| `netkit.subnet` | **VLSM planner.** Carves a parent network into the smallest subnet that fits each requirement, largest first, aligned on subnet boundaries. | `ipaddress` (standard library) |
| `netkit.audit` | **Config auditor.** Checks Cisco IOS style configurations against a baseline (Telnet on VTY, default SNMP community, plain-text enable password, HTTP server, missing NTP / syslog / password encryption). Exits 1 on high severity findings, so it fits a CI job. | `re` (standard library) |
| `netkit.parse` | **Show-output parser.** Turns raw `show` command output into structured data, and finds interfaces that are not up. | [ntc-templates](https://github.com/networktocode/ntc-templates) (TextFSM) |

## Install

```bash
git clone https://github.com/Ritik050105/network-automation-toolkit.git
cd network-automation-toolkit
pip install -e ".[dev]"
```

## Usage

### Plan subnets

```console
$ python -m netkit.subnet 192.168.10.0/24 Sales=50 Engineering=25 Mgmt=10 Uplink=2
Name            Need  Network           Mask             Usable range
Sales             50  192.168.10.0/26   255.255.255.192  192.168.10.1 - 192.168.10.62
Engineering       25  192.168.10.64/27  255.255.255.224  192.168.10.65 - 192.168.10.94
Mgmt              10  192.168.10.96/28  255.255.255.240  192.168.10.97 - 192.168.10.110
Uplink             2  192.168.10.112/30 255.255.255.252  192.168.10.113 - 192.168.10.114
```

If the requirements do not fit, the tool says which one failed and exits with status 1.

### Audit configurations

```console
$ python -m netkit.audit samples/edge-sw1.cfg samples/core-rtr1.cfg
samples/edge-sw1.cfg: 7 finding(s)
  [MEDIUM] AUD101 (missing) Passwords are not encrypted ('service password-encryption' missing)
  [MEDIUM] AUD102 (missing) No NTP server configured
  [LOW   ] AUD103 (missing) No remote syslog host configured
  [HIGH  ] AUD003 (line 4) Enable password is stored in plain text (use 'enable secret')
  [MEDIUM] AUD004 (line 14) Unencrypted HTTP management server is enabled
  [HIGH  ] AUD002 (line 15) Default SNMP community string in use
  [HIGH  ] AUD001 (line 19) Telnet is allowed on the VTY lines
samples/core-rtr1.cfg: 0 finding(s)
```

The sample configurations are fictional. The rules are a small baseline for learning and for
catching obvious mistakes, not a replacement for a vendor hardening guide.

### Parse `show` output

```console
$ python -m netkit.parse cisco_ios "show ip interface brief" samples/show_ip_int_brief.txt
[
  {
    "interface": "GigabitEthernet0/0",
    "ip_address": "10.0.0.1",
    "status": "up",
    "proto": "up"
  },
  ...
]
```

```python
from netkit.parse import parse_show, interfaces_not_up

rows = parse_show("cisco_ios", "show ip interface brief", raw_output)
for row in interfaces_not_up(rows):
    print(row["interface"], row["status"], row["proto"])
```

## Tests

```bash
pytest
ruff check .
```

28 tests cover the prefix maths (including boundaries and alignment), overflow and invalid
input, every audit rule (including a rule that must not trigger on similar-looking lines), and
the parser. The same checks run in GitHub Actions on Python 3.10 and 3.12.

## Layout

```
netkit/      subnet.py  audit.py  parse.py
samples/     fictional configs and show output used by the examples and tests
tests/       pytest suite
```

## License

MIT
