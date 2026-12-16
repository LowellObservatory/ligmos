"""Unit tests for ligmos.utils.serialComm.encoder (pure function)."""
from ligmos.utils import serialComm


def test_encoder_str_to_bytes():
    assert serialComm.encoder("hello") == b"hello"


def test_encoder_bytes_passthrough():
    assert serialComm.encoder(b"\x01\x02") == b"\x01\x02"


def test_encoder_utf8():
    assert serialComm.encoder("héllo") == "héllo".encode("utf-8")
