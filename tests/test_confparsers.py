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


def test_raw_parser_missing_file_returns_none(tmp_path):
    # Regression: the ConfigParser used to be constructed before the
    # open(), so a missing file returned an *empty* parser instead of
    # None and the `if config is None` handling in parseConfig was
    # dead code.
    assert confparsers.rawParser(str(tmp_path / "nope.conf")) is None


def test_parse_config_missing_file_returns_none_pair(tmp_path):
    finconfig, comcfg = confparsers.parseConfig(
        str(tmp_path / "nope.conf"), classes.dataTarget, debug=False)
    assert finconfig is None
    assert comcfg is None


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


class _Section:
    """Minimal section object: regroupConfig only getattr()s on it."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


def test_regroup_config_ekeys_none_uses_groupkey():
    # Regression: with ekeys=None and sections that have the groupKey
    # attribute, keytags was referenced before assignment
    # (UnboundLocalError).
    config = {"a": _Section(instrument="inst1"),
              "b": _Section(instrument="inst2")}
    out = confparsers.regroupConfig(config)
    assert out == {"inst1": {"inst1": config["a"]},
                   "inst2": {"inst2": config["b"]}}


def test_regroup_config_ekeys_list_builds_inner_key():
    config = {"a": _Section(instrument="inst1", device="d1", port="p1"),
              "b": _Section(instrument="inst1", device="d2")}
    out = confparsers.regroupConfig(config, ekeys=["device", "port"])
    assert set(out.keys()) == {"inst1"}
    # d2 has no port attribute, so only its device tag is used
    assert set(out["inst1"].keys()) == {"d1_p1", "d2"}
    assert out["inst1"]["d1_p1"] is config["a"]
    assert out["inst1"]["d2"] is config["b"]


def test_regroup_config_no_ekey_match_falls_back_to_groupkey():
    # Regression: a list ekeys with no matching attribute left
    # keytags as None, producing a None inner dict key.
    config = {"a": _Section(instrument="inst1")}
    out = confparsers.regroupConfig(config, ekeys=["device"])
    assert out == {"inst1": {"inst1": config["a"]}}


def test_regroup_config_skips_sections_without_groupkey():
    config = {"a": _Section(instrument="inst1"),
              "b": _Section(name="no instrument here")}
    out = confparsers.regroupConfig(config)
    assert set(out.keys()) == {"inst1"}
