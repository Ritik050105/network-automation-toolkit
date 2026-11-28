import ipaddress

import pytest

from netkit.subnet import main, prefix_for_hosts, vlsm_plan


@pytest.mark.parametrize(
    "hosts, prefix",
    [(1, 30), (2, 30), (3, 29), (6, 29), (7, 28), (50, 26), (62, 26), (63, 25), (254, 24)],
)
def test_prefix_for_hosts_gives_the_smallest_subnet_that_fits(hosts, prefix):
    assert prefix_for_hosts(hosts) == prefix


@pytest.mark.parametrize("hosts", [0, -5])
def test_prefix_for_hosts_rejects_non_positive_counts(hosts):
    with pytest.raises(ValueError):
        prefix_for_hosts(hosts)


def test_vlsm_plan_allocates_largest_first_without_overlap():
    plan = vlsm_plan("192.168.10.0/24", {"Mgmt": 10, "Sales": 50, "Uplink": 2, "Eng": 25})
    assert [(a.name, str(a.network)) for a in plan] == [
        ("Sales", "192.168.10.0/26"),
        ("Eng", "192.168.10.64/27"),
        ("Mgmt", "192.168.10.96/28"),
        ("Uplink", "192.168.10.112/30"),
    ]
    networks = [a.network for a in plan]
    assert not any(a.overlaps(b) for i, a in enumerate(networks) for b in networks[i + 1 :])


def test_vlsm_plan_aligns_each_subnet_on_its_own_boundary():
    plan = vlsm_plan("10.0.0.0/24", {"A": 2, "B": 100})
    assert str(plan[0].network) == "10.0.0.0/25"  # B is placed first
    assert str(plan[1].network) == "10.0.0.128/30"


def test_vlsm_plan_stays_inside_the_parent_network():
    parent = ipaddress.ip_network("172.16.0.0/22")
    plan = vlsm_plan(str(parent), {"A": 500, "B": 250, "C": 120})
    assert all(a.network.subnet_of(parent) for a in plan)


def test_vlsm_plan_reports_which_requirement_does_not_fit():
    with pytest.raises(ValueError, match="Big"):
        vlsm_plan("192.168.0.0/26", {"Big": 100})


def test_vlsm_plan_rejects_ipv6_and_host_bits():
    with pytest.raises(ValueError):
        vlsm_plan("2001:db8::/32", {"A": 5})
    with pytest.raises(ValueError):
        vlsm_plan("192.168.0.5/24", {"A": 5})


def test_main_prints_a_table_and_returns_zero(capsys):
    assert main(["192.168.10.0/24", "Sales=50", "Uplink=2"]) == 0
    out = capsys.readouterr().out
    assert "192.168.10.0/26" in out and "192.168.10.1 - 192.168.10.62" in out


def test_main_returns_nonzero_when_requirements_do_not_fit(capsys):
    assert main(["192.168.0.0/30", "A=50"]) == 1
    assert "does not fit" in capsys.readouterr().err
