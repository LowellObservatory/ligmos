"""Tests for ligmos.workers.workerSetup argument plumbing."""
from ligmos.utils import logs
from ligmos.workers import workerSetup


def test_to_serve_man_nlogs_flag_stays_an_int(monkeypatch, capsys):
    # Regression: --nlogs is declared with nargs=1, so a value given
    # on the command line arrives as a single-element list. That list
    # was passed straight through as setup_logging's backupCount, and
    # the first midnight rollover would have raised a TypeError
    # (list vs int comparison).
    monkeypatch.setattr("sys.argv", ["prog", "-n", "7"])
    captured = {}

    def fake_setup_logging(logName, nLogs):
        captured["nLogs"] = nLogs

    monkeypatch.setattr(logs, "setup_logging", fake_setup_logging)
    workerSetup.toServeMan(conffile="x.conf", passfile="p.conf",
                           log="/tmp/t.log")
    assert captured["nLogs"] == 7
