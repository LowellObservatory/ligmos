"""Unit tests for ligmos.utils.pids.check_if_running."""
import os
import subprocess
import sys

from ligmos.utils import pids


def _write_pidfile(pname, pid):
    """Write a pidfile where check_if_running looks (/tmp)."""
    pidfile = "/tmp/%s.pid" % (pname.lower())
    with open(pidfile, "w", encoding="utf-8") as f:
        f.write(str(pid))
    return pidfile


def test_check_if_running_finds_live_process():
    # A pidfile pointing at a live process whose cmdline contains the
    # process name should return that process's real PID.
    marker = "ligmospids%d" % (os.getpid())
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)", marker])
    try:
        pidfile = _write_pidfile(marker, proc.pid)
        try:
            assert pids.check_if_running(marker) == proc.pid
        finally:
            # Don't leave the pidfile behind for the next test run
            if os.path.exists(pidfile):
                os.remove(pidfile)
    finally:
        proc.terminate()
        proc.wait()


def test_check_if_running_stale_pidfile_removed():
    # Regression: os.remove() was called on the integer PID, not the
    # pidfile path, so stale pidfiles were never actually removed.
    marker = "ligmospids%d" % (os.getpid() + 1)
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    pidfile = _write_pidfile(marker, proc.pid)
    try:
        assert pids.check_if_running(marker) == -1
        assert not os.path.exists(pidfile)
    finally:
        if os.path.exists(pidfile):
            os.remove(pidfile)


def test_check_if_running_no_pidfile_returns_minus_one():
    # No pidfile for this name anywhere in the search locations
    assert pids.check_if_running("no-such-proc-%d" % os.getpid()) == -1


def test_check_if_running_home_dir_pidfile(tmp_path, monkeypatch):
    # Regression: '~' was searched literally (never expanded), so a
    # pidfile in the home directory was never found.
    monkeypatch.setattr(pids.os.path, "expanduser",
                        lambda p: str(tmp_path))
    marker = "ligmoshome%d" % os.getpid()
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)", marker])
    pidfile = tmp_path / (marker.lower() + ".pid")
    pidfile.write_text(str(proc.pid), encoding="utf-8")
    try:
        assert pids.check_if_running(marker) == proc.pid
    finally:
        proc.terminate()
        proc.wait()
        pidfile.unlink(missing_ok=True)
