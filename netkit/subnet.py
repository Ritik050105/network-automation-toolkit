"""VLSM planner: carve a parent network into the smallest subnets that fit each requirement.

Usage: python -m netkit.subnet 192.168.10.0/24 Sales=50 Engineering=25 Mgmt=10 Uplink=2
"""

import ipaddress
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Allocation:
    name: str
    hosts_needed: int
    network: ipaddress.IPv4Network

    @property
    def usable_hosts(self) -> int:
        return self.network.num_addresses - 2


def prefix_for_hosts(hosts: int) -> int:
    """Smallest prefix length whose subnet holds `hosts` usable addresses (network and
    broadcast excluded). A /30 is the smallest subnet handed out."""
    if hosts < 1:
        raise ValueError(f"host count must be at least 1, got {hosts}")
    return 32 - (hosts + 1).bit_length()


def vlsm_plan(parent: str, needs: dict[str, int]) -> list[Allocation]:
    """Allocate one subnet per requirement, largest first, each aligned on its own size.

    Raises ValueError if the parent is not IPv4 or the requirements do not fit in it.
    """
    network = ipaddress.ip_network(parent, strict=True)
    if network.version != 4:
        raise ValueError("only IPv4 parent networks are supported")

    start = int(network.network_address)
    end = start + network.num_addresses
    cursor = start
    plan = []
    for name, hosts in sorted(needs.items(), key=lambda item: (-item[1], item[0])):
        prefix = prefix_for_hosts(hosts)
        size = 2 ** (32 - prefix)
        cursor = -(-cursor // size) * size  # round up to the subnet boundary
        if cursor + size > end:
            raise ValueError(f"{name} ({hosts} hosts, /{prefix}) does not fit in {network}")
        subnet = ipaddress.IPv4Network((cursor, prefix))
        plan.append(Allocation(name, hosts, subnet))
        cursor += size
    return plan


def format_plan(plan: list[Allocation]) -> str:
    rows = [f"{'Name':<14}{'Need':>6}  {'Network':<18}{'Mask':<17}{'Usable range'}"]
    for a in plan:
        first, last = a.network[1], a.network[-2]
        rows.append(
            f"{a.name:<14}{a.hosts_needed:>6}  {a.network!s:<18}"
            f"{a.network.netmask!s:<17}{first} - {last}"
        )
    return "\n".join(rows)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or any("=" not in arg for arg in argv[1:]):
        print(__doc__)
        return 2
    try:
        needs = {k: int(v) for k, v in (arg.split("=", 1) for arg in argv[1:])}
        print(format_plan(vlsm_plan(argv[0], needs)))
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
