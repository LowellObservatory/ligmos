"""Regression tests for common.instLooper edge cases."""
from types import SimpleNamespace

from ligmos.utils import common


def test_instLooper_empty_idict_returns_empty_list():
    # Before the fix, allanswers was only defined inside the loop, so
    # an empty idict crashed with NameError on `return allanswers`.
    runner = SimpleNamespace(halt=False)
    args = SimpleNamespace(debug=False)
    assert common.instLooper({}, runner, args, [], lambda *a: [], None) == []
