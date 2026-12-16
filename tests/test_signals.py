"""Behavioral tests for common signal handling (HowtoStopNicely)."""
import os
import signal

import pytest

from ligmos.utils import common


@pytest.fixture
def save_handlers():
    saved = {}
    for signame in ("SIGHUP", "SIGINT", "SIGTERM"):
        sig = getattr(signal, signame, None)
        if sig is not None:
            saved[sig] = signal.getsignal(sig)
    yield
    for sig, handler in saved.items():
        signal.signal(sig, handler)


def test_sigterm_sets_halt(save_handlers):
    stop = common.HowtoStopNicely()
    assert stop.halt is False
    os.kill(os.getpid(), signal.SIGTERM)
    assert stop.halt is True


def test_sigint_sets_halt(save_handlers):
    stop = common.HowtoStopNicely()
    os.kill(os.getpid(), signal.SIGINT)
    assert stop.halt is True


def test_pidfile_attribute_defaults_none(save_handlers):
    stop = common.HowtoStopNicely()
    assert stop.pidfile is None
