"""Round-trip tests for ligmos.utils.confparsers using a temp conf file."""
import textwrap

from ligmos.utils import classes, confparsers

CONF = textwrap.dedent("""\
    [broker-testbroker]
    enabled = True
    name = testbroker
    host = localhost
    port = 61613

    [database-testdb]
    enabled = False
    name = testdb

    [myinstrument]
    enabled = True
    name = MyInstrument
""")


def _write_conf(tmp_path, body=CONF):
    p = tmp_path / "test.conf"
    p.write_text(body)
    return str(p)


def test_parse_config_returns_enabled_noncommon_section(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        _write_conf(tmp_path), classes.dataTarget, debug=False)

    assert "myinstrument" in finconfig
    obj = finconfig["myinstrument"]
    assert isinstance(obj, classes.dataTarget)
    assert obj.name == "MyInstrument"
    # Keys absent from the section are set to None by assignConf
    assert obj.srcdir is None


def test_parse_config_extracts_common_broker(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        _write_conf(tmp_path), classes.dataTarget, searchCommon=True,
        debug=False)

    assert "broker-testbroker" in comcfg
    broker = comcfg["broker-testbroker"]
    assert isinstance(broker, classes.baseTarget)
    assert broker.name == "testbroker"
    assert broker.host == "localhost"
    # valChecks leaves unconvertible values as strings
    assert broker.port == "61613"
    assert broker.enabled is True


def test_parse_config_disabled_sections_excluded(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        _write_conf(tmp_path), classes.dataTarget, debug=False)

    # disabled database section goes neither to finconfig nor comcfg
    assert "database-testdb" not in finconfig
    assert "database-testdb" not in comcfg
    # common section is popped out of finconfig
    assert "broker-testbroker" not in finconfig


def test_parse_config_missing_file_returns_empty_config(tmp_path):
    # KNOWN MASTER BUG (documented, not fixed here): rawParser assigns
    # ``config = conf.ConfigParser()`` *before* read_file raises, so a
    # missing file returns an (empty) ConfigParser instead of the None
    # the docstrings promise.  parseConfig therefore returns ({}, {}),
    # not (None, None).  This test pins the *actual* behavior; a fix
    # belongs in a separate behavior-change PR.
    finconfig, comcfg = confparsers.parseConfig(
        str(tmp_path / "does_not_exist.conf"), classes.dataTarget,
        debug=False)
    assert finconfig == {}
    assert comcfg == {}


def test_parse_config_no_enable_check_returns_all_sections(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        _write_conf(tmp_path), classes.dataTarget, searchCommon=False,
        enableCheck=False, debug=False)
    # Without enable checking, the non-common sections are all present
    assert "myinstrument" in finconfig
    assert "database-testdb" in finconfig


def test_getter_mc_getterface(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        _write_conf(tmp_path), classes.dataTarget, debug=False)
    broker = comcfg["broker-testbroker"]
    assert confparsers.getterMcGetterface(broker, "host") == "localhost"
    assert confparsers.getterMcGetterface(broker, "nope") is None


def test_check_enabled_filters(tmp_path):
    config = confparsers.rawParser(_write_conf(tmp_path))
    enabled = confparsers.checkEnabled(config, enableKey="enabled")
    assert set(enabled.keys()) == {"broker-testbroker", "myinstrument"}
