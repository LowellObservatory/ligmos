"""Unit tests for ligmos.utils.dateutils (pure functions)."""
import datetime as dt

import pytest

from ligmos.utils import dateutils


@pytest.mark.parametrize("st,expected", [
    ("20180415", dt.datetime(2018, 4, 15)),
    ("20180415a", dt.datetime(2018, 4, 15)),     # suffix tolerated
    ("20180415_junk", dt.datetime(2018, 4, 15)),  # suffix tolerated
    ("2018-04-15", dt.datetime(2018, 4, 15)),     # dashed form
    ("not-a-date", None),
    ("2018-13-99", None),  # invalid month/day -> None
])
def test_str_to_date(st, expected):
    assert dateutils.strToDate(st) == expected


def test_date_diff_returns_seconds_float():
    now = dt.datetime.now(dt.timezone.utc)
    d = dateutils.dateDiff("/some/path/" + now.strftime("%Y%m%d"))
    assert d is not None
    # Same calendar day: the diff is at most ~1 day and >= 0
    assert 0 <= d <= 86400 + 5  # +5s slack for test run time


def test_date_diff_unparseable_returns_none():
    assert dateutils.dateDiff("/some/path/not-a-date") is None
