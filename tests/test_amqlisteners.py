"""Regression tests for LIGBaseConsumer topic routing edge cases."""
from ligmos.utils import amqListeners


class _Frame:
    def __init__(self, destination, body):
        self.headers = {"destination": destination}
        self.body = body


def test_no_xml_topics_skips_schema_loading():
    # Before the fix the skip condition checked
    # `self.specialXMLTopics is None`, which is never True (it is
    # always a list), so the schema directory was loaded for every
    # consumer regardless of whether XML topics were configured.
    listener = amqListeners.LIGBaseConsumer()
    assert listener.schemaDict is None
    assert listener.schemaList is None


def test_orphan_message_with_none_txml_is_orphan_not_wtf(capsys):
    # Before the fix, `tname in self.tXML` with tXML=None raised a
    # TypeError that the catch-all printed as "WTF!!!"; the topic
    # should simply be reported as orphaned.
    listener = amqListeners.LIGBaseConsumer()
    listener.on_message(_Frame("ligmos.orphan.topic", b"hello"))
    out = capsys.readouterr().out
    assert "WTF" not in out
    assert "Orphan topic" in out


def test_bool_only_listener_routes_message(monkeypatch, capsys):
    # Regression: the single-type branch did `tname in self.tFloat`
    # even when tFloat was None, raising a TypeError that the
    # catch-all swallowed, so a consumer configured with only tBool
    # dropped every message.
    from ligmos.utils import messageParsers as mp
    calls = []
    monkeypatch.setattr(
        mp, "parserSimple",
        lambda hed, msg, db, datatype: calls.append(datatype))
    listener = amqListeners.LIGBaseConsumer(tBool=["t.b"])
    listener.on_message(_Frame("/topic/t.b", b"true"))
    assert calls == ["bool"]
    assert "WTF" not in capsys.readouterr().out
