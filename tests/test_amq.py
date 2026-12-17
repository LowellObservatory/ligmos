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
