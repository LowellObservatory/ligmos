"""Unit tests for ligmos.utils.packetizer.makeInfluxPacket."""
import datetime as dt

import pytest

from ligmos.utils import packetizer


def test_basic_packet():
    pkt = packetizer.makeInfluxPacket(
        meas=["mytopic"], ts=None,
        tags={"site": "dct"}, fields={"value": 1.0})
    assert pkt == [{"measurement": "mytopic",
                    "tags": {"site": "dct"},
                    "fields": {"value": 1.0}}]


def test_none_tags_and_fields_default_to_empty_dicts():
    pkt = packetizer.makeInfluxPacket(meas=["m"], ts=None)
    assert pkt[0]["tags"] == {}
    assert pkt[0]["fields"] == {}


def test_default_timestamp_omitted_from_packet():
    # Regression: the old default was dt.datetime.utcnow() -- a single
    # datetime frozen at import time that the function then silently
    # dropped anyway (the datetime branch is a no-op). The default is
    # now None, which explicitly omits the timestamp.
    pkt = packetizer.makeInfluxPacket(meas=["m"], fields={"v": 1})
    assert "time" not in pkt[0]


def test_int_timestamp_is_stored():
    pkt = packetizer.makeInfluxPacket(
        meas=["m"], ts=1234, tags=None, fields={"v": 1})
    assert pkt[0]["time"] == 1234


def test_multiple_measurements():
    pkt = packetizer.makeInfluxPacket(
        meas=["a", "b"], ts=None, tags={"t": 1}, fields={"v": 2})
    # The loop overwrites the same keys for each measurement, so the
    # last measurement wins (documenting current behavior).
    assert len(pkt) == 1
    assert pkt[0]["measurement"] == "b"


def test_float_timestamp_rejected():
    with pytest.raises(SystemExit):
        packetizer.makeInfluxPacket(meas=["m"], ts=1.5,
                                    tags=None, fields={"v": 1})


def test_non_dict_fields_rejected():
    with pytest.raises(SystemExit):
        packetizer.makeInfluxPacket(meas=["m"], ts=None,
                                    tags=None, fields=["nope"])


def test_validation_runs_even_with_empty_meas():
    # Regression: the tags/fields/ts validation lived inside the
    # per-measurement loop, so with an empty meas list it was
    # silently skipped and bad input slipped through.
    with pytest.raises(SystemExit):
        packetizer.makeInfluxPacket(meas=[], tags="bogus")
