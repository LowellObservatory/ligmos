"""Unit tests for ligmos.utils.messageParsers (pure paths only)."""
import pytest

from ligmos.utils import messageParsers


class FakeDB:
    """Stand-in for a database client; records singleCommit calls."""

    def __init__(self, tablename="testdb"):
        self.tablename = tablename
        self.commits = []

    def singleCommit(self, packet, table, close=False):
        self.commits.append({"packet": packet, "table": table,
                             "close": close})


def test_flatten_nested():
    data = {"a": {"b": {"c": 1}}, "d": 2}
    assert messageParsers.flatten(data) == {"a_b_c": 1, "d": 2}


def test_flatten_custom_sep():
    data = {"a": {"b": 1}}
    assert messageParsers.flatten(data, sep=".") == {"a.b": 1}


def test_flatten_flat_input():
    data = {"x": 1, "y": 2}
    assert messageParsers.flatten(data) == data


@pytest.mark.parametrize("msg,expected", [
    ("42.5", 42.5),
    ("-3", -3.0),
    ("junk", -9999.0),  # unparseable floats get the sentinel value
])
def test_parser_simple_float(msg, expected, capsys):
    db = FakeDB()
    hed = {"destination": "/topic/lig.test.float"}
    messageParsers.parserSimple(hed, msg, db=db, datatype="float")
    assert len(db.commits) == 1
    commit = db.commits[0]
    assert commit["table"] == "testdb"
    assert commit["close"] is True
    (packet,) = commit["packet"]
    assert packet["measurement"] == "lig.test.float"
    assert packet["fields"] == {"value": expected}
    assert packet["tags"] == {}
    assert "time" not in packet  # ts=None omits the timestamp


def test_parser_simple_string():
    db = FakeDB()
    hed = {"destination": "/topic/lig.test.string"}
    messageParsers.parserSimple(hed, "hello world", db=db,
                                datatype="string")
    (packet,) = db.commits[0]["packet"]
    assert packet["fields"] == {"value": "hello world"}


def test_parser_simple_bool():
    db = FakeDB()
    hed = {"destination": "/topic/lig.test.bool"}
    messageParsers.parserSimple(hed, "true", db=db, datatype="bool")
    (packet,) = db.commits[0]["packet"]
    assert packet["fields"] == {"value": True}


def test_parser_simple_no_db_does_not_raise(capsys):
    hed = {"destination": "/topic/lig.test.float"}
    # db=None must be a valid no-op path
    messageParsers.parserSimple(hed, "1.0", db=None, datatype="float")


def test_parse_json_null_and_array_values_do_not_crash():
    # Regression: float(None) raises TypeError, which the old
    # `except ValueError` didn't catch, so a JSON null value (and a
    # list/object with makeFlat=False) crashed message handling.
    db = FakeDB()
    hed = {"destination": "/topic/lig.test.json"}
    messageParsers.parseJSON(hed, '{"a": 1.5, "b": null, "c": [1, 2]}',
                             db=db)
    (packet,) = db.commits[0]["packet"]
    assert packet["fields"]["a"] == 1.5
    assert packet["fields"]["b"] == "None"
    assert packet["fields"]["c"] == "[1, 2]"


def test_parser_flat_packet_versioned_schema_measurement_naming():
    # Regression: the reserved 'latest' key (schemaDicter's storage
    # for the plain schema of a mixed plain+versioned topic) was used
    # verbatim as the measurement suffix, creating 'topic_latest'
    # measurements; and a real version that wins must keep its full
    # tag (an old [1:] strip truncated the first tag value).
    import xmlschema
    xsd = (
        '<?xml version="1.0"?>\n'
        '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">\n'
        '  <xs:element name="root">\n'
        '    <xs:complexType>\n'
        '      <xs:sequence>\n'
        '        <xs:element name="value" type="xs:string"/>\n'
        '      </xs:sequence>\n'
        '    </xs:complexType>\n'
        '  </xs:element>\n'
        '</xs:schema>\n'
    )
    schema = xmlschema.XMLSchema(xsd)
    hed = {"destination": "/topic/lig.test.topic"}
    msg = "<root><value>hi</value></root>"

    # 'latest' wins (first in dict order): no version suffix at all
    meas, _, _, _ = messageParsers.parserFlatPacket(
        hed, msg, schema={"latest": schema, "v1.0.0": schema},
        db=None, returnParsed=True)
    assert meas == ["lig.test.topic"]

    # A real version wins: the full tag is postfixed
    meas, _, _, _ = messageParsers.parserFlatPacket(
        hed, msg, schema={"v1.0.0": schema, "latest": schema},
        db=None, returnParsed=True)
    assert meas == ["lig.test.topic_v1.0.0"]
