"""Unit tests for ligmos.utils.rsyncer."""
import contextlib
import io

from ligmos.utils import rsyncer

RSYNC_STATS = (
    "Number of files: 2 (reg: 1, dir: 1)\n"
    "Number of created files: 1\n"
    "Number of deleted files: 0\n"
    "Number of regular files transferred: 1\n"
    "Total file size: 5 bytes\n"
    "Total transferred file size: 5 bytes\n"
    "Literal data: 5 bytes\n"
    "Matched data: 0 bytes\n"
    "File list size: 42\n"
    "File list generation time: 0.001 seconds\n"
    "File list transfer time: 0.000 seconds\n"
    "Total bytes sent: 137\n"
    "Total bytes received: 61\n"
    "\n"
    "sent 137 bytes  received 61 bytes  158.67 bytes/sec\n"
    "total size is 5  speedup is 0.03\n"
)


def _quiet(func, *args, **kwargs):
    """Run a rsyncer function without its debug prints polluting output."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return func(*args, **kwargs)


def test_parse_rsync_stats_full_output():
    stats = _quiet(rsyncer.parseRsyncStats, RSYNC_STATS)
    assert stats["nfiles"] == {"nreg": 1, "ndir": 1}
    assert stats["ncreated"] == 1
    assert stats["ndeleted"] == 0
    assert stats["nregxfered"] == 1
    assert stats["totsize"] == 5.0
    assert stats["literaldata"] == 5.0
    assert stats["matchdata"] == 0.0
    assert stats["flisttime"] == 0.001
    assert stats["totsent"] == 137.0
    assert stats["totrecv"] == 61.0


def test_parse_rsync_stats_counts_are_ints():
    # Regression: the count fields used to come back as strings
    # ('1', '0', ...) while the byte fields were floats.
    stats = _quiet(rsyncer.parseRsyncStats, RSYNC_STATS)
    for key in ("ncreated", "ndeleted", "nregxfered"):
        assert isinstance(stats[key], int)
    assert isinstance(stats["nfiles"]["nreg"], int)
    assert isinstance(stats["nfiles"]["ndir"], int)


def test_parse_rsync_stats_final_line_not_truncated():
    # Regression: when a key was on the final line of the output
    # (no trailing newline), strEnd came back as -1 and the slice to
    # -1 dropped the last character of the value ('61' -> '6').
    stats = _quiet(
        rsyncer.parseRsyncStats,
        "Total bytes sent: 137\nTotal bytes received: 61")
    assert stats["totsent"] == 137.0
    assert stats["totrecv"] == 61.0


def test_parse_rsync_stats_bare_file_count():
    # Regression: "Number of files: 0" (without the
    # (reg: N, dir: N) breakdown) used to crash with IndexError.
    stats = _quiet(
        rsyncer.parseRsyncStats,
        "Number of files: 3\nNumber of created files: 1\n")
    assert stats["nfiles"] == {"nreg": 3, "ndir": 0}
    assert stats["ncreated"] == 1


def test_parse_rsync_stats_bytes_input():
    # The subprocess feeds bytestrings, not str
    stats = _quiet(rsyncer.parseRsyncStats, RSYNC_STATS.encode("utf-8"))
    assert stats["nfiles"] == {"nreg": 1, "ndir": 1}
    assert stats["totsent"] == 137.0


def test_subp_rsync_command_not_found():
    # Regression: with debug=False, errstr was only assigned inside
    # the debug branch, so the return raised UnboundLocalError.
    rc, errstr = rsyncer.subpRsync(
        "a", "b", cmd="definitely-not-a-cmd-xyz", debug=False)
    assert rc == -9999
    assert isinstance(errstr, str)
    assert errstr


def test_parse_rsync_err_none_returns_none(capsys):
    # Regression: non-bytes/str input (e.g. err.stderr is None on a
    # timeout) raised AttributeError instead of returning None as
    # the docstring promises.
    assert rsyncer.parseRsyncErr(None) is None


def test_subp_rsync_timeout_returns_timeout_status():
    # Regression: the timeout handler crashed when err.stderr was
    # None, and it unconditionally overwrote the parsed rsync error
    # with a generic message.
    rc, errstr = rsyncer.subpRsync(src="x", dest="y", cmd="sh",
                                   args=["-c", "sleep 5"], timeout=1,
                                   debug=False)
    assert rc == -99
    assert "timed out" in errstr
