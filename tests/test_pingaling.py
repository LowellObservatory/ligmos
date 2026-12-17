"""Regression tests for pingaling.ping failure handling."""
import pytest

from ligmos.utils import pingaling


def _always_fail(host, port=22, timeout=1):
    raise pingaling.serviceping.network.ScanFailed("simulated total failure")


@pytest.fixture
def all_dropped(monkeypatch):
    monkeypatch.setattr(pingaling.serviceping, "scan", _always_fail)
    monkeypatch.setattr(pingaling.time, "sleep", lambda *a, **k: None)


def test_ping_all_dropped_default_repeats(all_dropped):
    ping, dropped, dns = pingaling.ping("nope.invalid")
    assert dropped == 7
    assert ping == -9999.
    assert dns == -9999.


def test_ping_all_dropped_custom_repeats_median_off(all_dropped):
    # Before the fix, the "all dropped" check was hardcoded to
    # dropped == 7, so a non-default repeats with median=False
    # returned NaN lists instead of the -9999 sentinel.
    ping, dropped, dns = pingaling.ping("nope.invalid", repeats=3,
                                        median=False)
    assert dropped == 3
    assert ping == -9999.
    assert dns == -9999.
