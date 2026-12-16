"""Tests for ligmos.utils.classes data-container behavior."""
from ligmos.utils import classes


def test_webcam_defaults():
    w = classes.Webcam()
    assert w.name is None
    assert w.thumbsize == (400, 200)
    assert w.archive is True
    assert w.archiveDays == 7
    assert w.sunvalid == -20.0
    assert w.enabled is False
    # The (intentionally confusing) duplicate site/sitename pair
    # must both exist.
    assert w.site is None
    assert w.sitename is None


def test_host_target_drops_type_attribute():
    h = classes.hostTarget()
    assert not hasattr(h, "type")  # delattr'd in __init__
    assert h.name is None
    assert h.procmon is None


def test_data_target_defaults():
    d = classes.dataTarget()
    assert d.timeout == 60
    assert d.running is False
    assert d.engEnabled is False


def test_base_target_defaults():
    b = classes.baseTarget()
    assert b.port == 22
    assert b.enabled is False


def test_snoop_target_inherits_base():
    s = classes.snoopTarget()
    assert s.name is None
    assert s.broker is None
    assert s.listenertype is None
