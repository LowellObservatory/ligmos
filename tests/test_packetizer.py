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
