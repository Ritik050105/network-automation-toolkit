from pathlib import Path

from netkit.parse import interfaces_not_up, main, parse_show

SAMPLE = (Path(__file__).parent.parent / "samples" / "show_ip_int_brief.txt").read_text()


def test_parse_show_returns_one_row_per_interface():
    rows = parse_show("cisco_ios", "show ip interface brief", SAMPLE)
    assert [r["interface"] for r in rows] == [
        "GigabitEthernet0/0",
        "GigabitEthernet0/1",
        "GigabitEthernet0/2",
        "Loopback0",
    ]
    assert rows[0]["ip_address"] == "10.0.0.1"


def test_interfaces_not_up_finds_admin_down_and_line_protocol_down():
    rows = parse_show("cisco_ios", "show ip interface brief", SAMPLE)
    assert [r["interface"] for r in interfaces_not_up(rows)] == [
        "GigabitEthernet0/1",
        "GigabitEthernet0/2",
    ]


def test_main_prints_json(capsys):
    path = str(Path(__file__).parent.parent / "samples" / "show_ip_int_brief.txt")
    assert main(["cisco_ios", "show ip interface brief", path]) == 0
    assert '"interface": "Loopback0"' in capsys.readouterr().out
