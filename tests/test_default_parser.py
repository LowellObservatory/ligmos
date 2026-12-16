"""Tests for ligmos.workers.defaultParser.parseArguments."""
from ligmos.workers import defaultParser


def test_defaults():
    parser = defaultParser.parseArguments()
    args = parser.parse_args([])
    assert args.config == "./config/programname.conf"
    assert args.passes == "./config/passwords.conf"
    assert args.log == "/tmp/programname.log"
    # argparse applies the default verbatim; only *parsed* values are
    # wrapped in a list by nargs=1.
    assert args.nlogs == 30
    assert args.debug is False


def test_explicit_values():
    parser = defaultParser.parseArguments()
    args = parser.parse_args(["-c", "/x/y.conf", "-p", "/p/q.conf",
                              "-l", "/tmp/l.log", "-n", "5", "--debug"])
    assert args.config == "/x/y.conf"
    assert args.passes == "/p/q.conf"
    assert args.log == "/tmp/l.log"
    assert args.nlogs == [5]
    assert args.debug is True


def test_custom_defaults_forwarded():
    parser = defaultParser.parseArguments(conf="/custom/c.conf",
                                          descr="my description")
    args = parser.parse_args([])
    assert args.config == "/custom/c.conf"
    assert parser.description == "my description"
