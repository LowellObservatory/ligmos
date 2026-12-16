"""Behavioral tests for ligmos.utils.alarms (SIGALRM based).

Signal tests must run in the main thread; pytest satisfies that.  The
SIGALRM handler is restored to SIG_DFL at the end so later tests are
not surprised.
"""
import signal
import time

import pytest

from ligmos.utils import alarms


@pytest.fixture(autouse=True)
def _restore_sigalrm():
    old = signal.getsignal(signal.SIGALRM)
    yield
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(0)


def test_default_handler_raises_timeout_exception():
    alarms.setAlarm(timeout=1)
    with pytest.raises(alarms.TimeoutException):
        time.sleep(2)
    alarms.clearAlarm()


def test_custom_handler_called():
    state = {"fired": False}

    def myhandler(signum, frame):
        state["fired"] = True

    alarms.setAlarm(handler=myhandler, timeout=1)
    time.sleep(1.5)
    alarms.clearAlarm()
    assert state["fired"] is True


def test_clear_alarm_prevents_firing():
    state = {"fired": False}

    def myhandler(signum, frame):
        state["fired"] = True

    alarms.setAlarm(handler=myhandler, timeout=30)
    alarms.clearAlarm()
    time.sleep(1.2)
    assert state["fired"] is False


def test_float_timeout_coerced_to_int():
    # A float timeout must not raise TypeError from signal.alarm
    alarms.setAlarm(timeout=1.4)
    with pytest.raises(alarms.TimeoutException):
        time.sleep(2)
    alarms.clearAlarm()


def test_sub_second_timeout_clamped_to_one():
    start = time.monotonic()
    alarms.setAlarm(timeout=0)
    try:
        time.sleep(2)
        raise AssertionError("alarm did not fire")
    except alarms.TimeoutException:
        pass
    finally:
        alarms.clearAlarm()
    elapsed = time.monotonic() - start
    assert elapsed >= 0.9  # clamped to 1s, not 0


def test_alarming_class_default_handler():
    a = alarms.alarming()
    a.setAlarm(timeout=1)
    with pytest.raises(alarms.TimeoutException):
        time.sleep(2)
    a.clearAlarm()


def test_alarming_class_custom_handler():
    a = alarms.alarming()
    state = {"fired": False}

    def myhandler(signum, frame):
        state["fired"] = True

    a.setAlarm(handler=myhandler, timeout=1)
    time.sleep(1.5)
    a.clearAlarm()
    assert state["fired"] is True
