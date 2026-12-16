"""Every module in the package must import cleanly.

This is the smoke test that would have caught the ``pkg_resources``
import failure on modern setuptools.
"""
import importlib
import pkgutil

import ligmos


def test_all_modules_import():
    failures = []
    for modinfo in pkgutil.walk_packages(ligmos.__path__,
                                         prefix="ligmos."):
        if modinfo.name.endswith(".__init__"):
            continue
        try:
            importlib.import_module(modinfo.name)
        except Exception as err:  # noqa: BLE001 - report, don't die
            failures.append("%s: %r" % (modinfo.name, err))
    assert failures == [], "Modules failed to import:\n" + "\n".join(
        failures)


def test_package_version_attribute():
    assert hasattr(ligmos, "__version__")
    assert isinstance(ligmos.__version__, str)
    assert len(ligmos.__version__) > 0
