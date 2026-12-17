"""Regression tests for the connSetup connection helpers."""
from types import SimpleNamespace

from ligmos.workers import connSetup


def test_connIDB_simple_non_influxdb_returns_none():
    # Before the fix, a non-influxdb target crashed with NameError on
    # `return idb` because idb was only bound inside the if branch.
    cobj = SimpleNamespace(type="otherdb", host="h", port=8086,
                           user="u", password="***")
    assert connSetup.connIDB_simple(cobj) is None
