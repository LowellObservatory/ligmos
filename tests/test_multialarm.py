"""Behavioral tests for ligmos.utils.multialarm (queued SIGALRM)."""
import signal
import time

import pytest

from ligmos.utils import multialarm


@pytest.fixture(autouse=True)
def _restore_sigalrm():
    old = signal.getsignal(signal.SIGALRM)
    # Drop any leftover queued alarms between tests
    multialarm.alarmlist.clear()
    yield
    multialarm.alarmlist.clear()
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(0)


def test_alarm_fires_function_with_args():
    state = {"got": None}

    def target(x, y=0):
        state["got"] = (x, y)

    entry = multialarm.alarm(1, target, "hello", y=7)
    # alarm() returns the heap entry (a 4-tuple) on master
    assert isinstance(entry, tuple) and len(entry) == 4
    time.sleep(1.8)
    assert state["got"] == ("hello", 7)


def test_cancel_prevents_firing():
    state = {"fired": False}

    def target():
        state["fired"] = True

    entry = multialarm.alarm(5, target)
    multialarm.cancel(entry)
    time.sleep(1.2)
    assert state["fired"] is False


def test_cancelling_already_fired_alarm_raises_valueerror():
    def target():
        pass

    entry = multialarm.alarm(1, target)
    time.sleep(1.5)  # let it fire and leave the heap
    with pytest.raises(ValueError):
        multialarm.cancel(entry)


def test_timeout_context_manager_raises():
    with pytest.raises(multialarm.TimeoutError) as excinfo:
        with multialarm.Timeout(id_="outer", seconds=1,
                                error_message="outer timed out"):
            time.sleep(3)
    err = excinfo.value
    assert err.message == "outer timed out"
    assert err.id_ == "outer"


def test_nested_timeouts_inner_fires_first():
    order = []

    def inner_timeout(self):
        order.append("inner")
        raise multialarm.TimeoutError("inner boom", "inner-id")

    # Bind a custom handler on the inner timeout
    inner = multialarm.Timeout(id_="inner-id", seconds=1)
    inner.handle_timeout = inner_timeout.__get__(inner)

    with pytest.raises(multialarm.TimeoutError) as excinfo:
        with multialarm.Timeout(id_="outer-id", seconds=5):
            with inner:
                time.sleep(7)
    assert order == ["inner"]
    assert excinfo.value.id_ == "inner-id"
