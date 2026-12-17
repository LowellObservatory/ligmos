"""Unit tests for ligmos.utils.amq (pure functions only)."""
from ligmos.utils import amq


def test_check_topic_bare_name_gets_topic_prefix():
    assert amq.checkTopic('mytopic') == '/topic/mytopic'


def test_check_topic_already_prefixed_unchanged():
    # Regression: the old condition (not A or not B) was always True,
    # so these got double-prefixed ('/topic//topic/mytopic') and
    # queue names were mangled into topic names.
    assert amq.checkTopic('/topic/mytopic') == '/topic/mytopic'
    assert amq.checkTopic('/queue/myqueue') == '/queue/myqueue'


def test_check_topic_prefix_match_is_case_insensitive():
    # The check lowercases the input, so uppercase prefixes pass
    # through untouched (documenting current behavior).
    assert amq.checkTopic('/TOPIC/mytopic') == '/TOPIC/mytopic'
    assert amq.checkTopic('/QUEUE/myqueue') == '/QUEUE/myqueue'


class _FakeConn:
    def __init__(self):
        self.subs = []

    def subscribe(self, value, id=None):
        self.subs.append(value)


def test_subscribe_keeps_prefixed_destination(capsys):
    # Regression: subscribe blindly prepended '/topic/', so an
    # already-prefixed topic became '/topic//topic/mytopic'.
    helper = amq.amqHelper("localhost", topics=["/topic/pre"],
                           connect=False)
    fake = _FakeConn()
    helper.conn = fake
    helper.subscribe()
    assert fake.subs == ["/topic/pre"]


def test_subscribe_bare_topic_gets_prefixed(capsys):
    helper = amq.amqHelper("localhost", topics=["bare"], connect=False)
    fake = _FakeConn()
    helper.conn = fake
    helper.subscribe()
    assert fake.subs == ["/topic/bare"]


def test_get_all_topics_no_cross_broker_leak(capsys):
    # Regression: the queue-section loop appended to the alltopics
    # list left over from the config loop, so topics from one broker
    # leaked into another broker's list.
    from ligmos.utils import classes
    broker1 = classes.baseTarget()
    broker1.type = "activemq"
    broker2 = classes.baseTarget()
    broker2.type = "activemq"
    queue1 = classes.brokerCommandingTarget()
    queue1.broker = "broker1"
    queue1.type = "queue"
    queue1.cmdtopic = "cmdA"
    comm = {"broker1": broker1, "broker2": broker2, "queue1": queue1}
    dev1 = classes.sneakyTarget()
    dev1.broker = "broker1"
    dev1.pubtopic = "pubA"
    dev2 = classes.sneakyTarget()
    dev2.broker = "broker2"
    dev2.pubtopic = "pubB"
    config = {"dev1": dev1, "dev2": dev2}
    topics = amq.getAllTopics(config, comm, queuerole="server")
    assert set(topics["broker1"]) == {"pubA", "cmdA"}
    assert set(topics["broker2"]) == {"pubB"}
