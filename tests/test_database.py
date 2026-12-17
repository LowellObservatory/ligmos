"""Unit tests for ligmos.utils.database.getResultsDataFrame."""
import pandas as pd

from ligmos.utils import database


class _Cfg:
    """Minimal stand-in for a databaseConfig object."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


class _Query:
    """Minimal stand-in for a classes.databaseQuery object."""

    def __init__(self, fieldlabels, tagnames=None, tagvals=None):
        self.database = _Cfg(type="influxdb", host="localhost",
                             port=8086, user="u", password="***")
        self.tablename = "testdb"
        self.metricname = "PingResults"
        self.fields = ["ping"]
        self.fieldlabels = fieldlabels
        self.tagnames = tagnames
        self.tagvals = tagvals
        self.rangehours = "24"


def _fake_client(result):
    """Build a stand-in DataFrameClient class that returns *result*."""

    class _FakeDataFrameClient:
        def __init__(self, *args, **kwargs):
            pass

        def query(self, querystr):
            return result

    return _FakeDataFrameClient


def test_get_results_dataframe_group_by_returns_dict(monkeypatch):
    # Regression: GROUP BY results come back as a dict of DataFrames,
    # but the column-completeness check did .columns on the dict and
    # raised AttributeError before the dict was ever returned.
    df_a = pd.DataFrame({"ping": [1.0, 2.0]})
    df_b = pd.DataFrame({"ping": [3.0]})
    # GROUP BY results come back keyed as
    # (measurement, tuple(sorted(tags.items())))
    result = {("PingResults", (("site", "dct"),)): df_a,
              ("PingResults", (("site", "ldt"),)): df_b}
    monkeypatch.setattr(database, "DataFrameClient",
                        _fake_client(result))

    out = database.getResultsDataFrame(
        _Query(fieldlabels=["ping", "extra"], tagnames="site",
               tagvals=["dct", "ldt"]), debug=False)

    assert isinstance(out, dict)
    assert set(out.keys()) == {"dct", "ldt"}
    # Every frame is a DataFrame with the expected columns present
    for tag in ("dct", "ldt"):
        assert isinstance(out[tag], pd.DataFrame)
        assert "ping" in out[tag].columns
        # Missing columns are filled in (with None -> NaN)
        assert "extra" in out[tag].columns
        assert out[tag]["extra"].isna().all()


def test_get_results_dataframe_flat_returns_dataframe(monkeypatch):
    df = pd.DataFrame({"ping": [1.0]})
    result = {"PingResults": df}
    monkeypatch.setattr(database, "DataFrameClient",
                        _fake_client(result))

    out = database.getResultsDataFrame(_Query(fieldlabels=["ping"]),
                                       debug=False)

    assert isinstance(out, pd.DataFrame)
    assert list(out.columns) == ["ping"]


def test_get_results_dataframe_empty_returns_dummy(monkeypatch):
    monkeypatch.setattr(database, "DataFrameClient", _fake_client({}))

    out = database.getResultsDataFrame(
        _Query(fieldlabels=["ping", "extra"]), debug=False)

    assert isinstance(out, pd.DataFrame)
    assert set(out.columns) == {"ping", "extra"}
