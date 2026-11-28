from pathlib import Path

from netkit.audit import audit_config, main

SAMPLES = Path(__file__).parent.parent / "samples"


def rules(text):
    return {f.rule for f in audit_config(text)}


def test_insecure_sample_reports_every_baseline_problem():
    text = (SAMPLES / "edge-sw1.cfg").read_text()
    assert rules(text) == {"AUD001", "AUD002", "AUD003", "AUD004", "AUD101", "AUD102", "AUD103"}


def test_hardened_sample_has_no_findings():
    assert audit_config((SAMPLES / "core-rtr1.cfg").read_text()) == []


def test_findings_point_at_the_offending_line():
    findings = audit_config("hostname r1\nsnmp-server community public RO\n")
    snmp = next(f for f in findings if f.rule == "AUD002")
    assert snmp.line_no == 2


def test_missing_settings_have_no_line_number():
    ntp = next(f for f in audit_config("hostname r1\n") if f.rule == "AUD102")
    assert ntp.line_no is None


def test_telnet_only_vty_is_flagged_but_ssh_is_not():
    assert "AUD001" in rules("line vty 0 4\n transport input telnet ssh\n")
    assert "AUD001" not in rules("line vty 0 4\n transport input ssh\n")


def test_logging_buffer_settings_are_not_mistaken_for_a_syslog_host():
    assert "AUD103" in rules("logging buffered 16384\nlogging console\n")
    assert "AUD103" not in rules("logging host 10.1.1.5\n")
    assert "AUD103" not in rules("logging 10.1.1.5\n")


def test_main_exits_nonzero_only_when_a_high_finding_exists(capsys):
    assert main([str(SAMPLES / "edge-sw1.cfg")]) == 1
    assert main([str(SAMPLES / "core-rtr1.cfg")]) == 0
    assert "AUD001" in capsys.readouterr().out
