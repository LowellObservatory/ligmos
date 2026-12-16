"""Collect the public API surface of ligmos for snapshot comparison.

The snapshot records, for every module, every public top-level function
and class (plus the public methods of each class) with their parameter
names, kinds and defaults.  Changes to any of those are public-API
changes; additions of new public names are non-breaking and are reported
but do not fail the comparison.
"""
import datetime as dt
import importlib
import inspect
import pkgutil


def _norm_default(value):
    """Normalize a default value into a stable, version-independent string.

    ``dt.datetime.utcnow()``-style defaults are re-evaluated on every
    import, so their value can never be part of a stable snapshot; the
    type is recorded instead.
    """
    if value is inspect.Parameter.empty:
        return None
    if isinstance(value, dt.datetime):
        return "datetime.datetime"
    return repr(value)


def _param_info(sig):
    params = {}
    for name, p in sig.parameters.items():
        params[name] = {
            "kind": p.kind.name,
            "default": _norm_default(p.default),
        }
    return params


def _func_entry(obj):
    return {"kind": "function", "params": _param_info(inspect.signature(obj))}


def _class_entry(cls):
    methods = {}
    for name, meth in vars(cls).items():
        if name.startswith("_") and name != "__init__":
            continue
        if not callable(meth):
            continue
        try:
            sig = inspect.signature(meth)
        except (TypeError, ValueError):
            continue
        methods[name] = {"params": _param_info(sig)}
    return {"kind": "class", "methods": methods}


def _module_entries(mod):
    entries = {}
    for name, obj in vars(mod).items():
        if name.startswith("_"):
            continue
        try:
            if inspect.isclass(obj):
                # Only record classes *defined* in this module so each
                # class is snapshotted exactly once, at its home.
                if obj.__module__ != mod.__name__:
                    continue
                entries[name] = _class_entry(obj)
            elif inspect.isfunction(obj):
                # Only record functions *defined* in this module, for
                # the same reason, plus one more: re-exported stdlib or
                # third-party functions (e.g. ``from shutil import
                # rmtree``) carry interpreter- or dependency-version-
                # dependent signatures that are not package code and
                # would break the snapshot across Python versions.
                if obj.__module__ != mod.__name__:
                    continue
                entries[name] = _func_entry(obj)
        except Exception:
            continue
    return entries


def collect_api(package_name="ligmos"):
    """Return the public API surface of *package_name* as a dict.

    Shape: {module_name: {public_name: entry}} where entry is
    {"kind": "function", "params": {...}} or
    {"kind": "class", "methods": {name: {"params": {...}}}}.
    """
    pkg = importlib.import_module(package_name)
    surface = {pkg.__name__: _module_entries(pkg)}
    for modinfo in pkgutil.walk_packages(pkg.__path__,
                                         prefix=pkg.__name__ + "."):
        if modinfo.name.endswith(".__init__"):
            continue
        try:
            mod = importlib.import_module(modinfo.name)
        except Exception:
            # Import failures are covered by test_imports; the API
            # surface of a module that cannot be imported is unrecorded.
            continue
        surface[modinfo.name] = _module_entries(mod)
    return surface


def api_diff(old, new):
    """Compare two API surfaces; return a list of human-readable problems.

    Entries that were REMOVED, had a KIND change, or had a SIGNATURE
    change are breaking.  Newly ADDED names are appended with an
    'ADDED' marker (non-breaking, informational).
    """
    problems = []
    for mod in sorted(set(old) | set(new)):
        omod, nmod = old.get(mod, {}), new.get(mod, {})
        for name in sorted(set(omod) | set(nmod)):
            where = "%s.%s" % (mod, name)
            if name not in omod:
                problems.append("ADDED %s" % where)
                continue
            if name not in nmod:
                problems.append("REMOVED %s" % where)
                continue
            oentry, nentry = omod[name], nmod[name]
            if oentry["kind"] != nentry["kind"]:
                problems.append("KIND-CHANGE %s (%s -> %s)"
                                % (where, oentry["kind"], nentry["kind"]))
                continue
            if oentry["kind"] == "function":
                if oentry["params"] != nentry["params"]:
                    problems.append(
                        "SIGNATURE-CHANGE %s (%s -> %s)"
                        % (where, oentry["params"], nentry["params"]))
            else:
                om, nm = oentry["methods"], nentry["methods"]
                for meth in sorted(set(om) | set(nm)):
                    mwhere = "%s.%s" % (where, meth)
                    if meth not in om:
                        problems.append("ADDED %s" % mwhere)
                    elif meth not in nm:
                        problems.append("REMOVED %s" % mwhere)
                    elif om[meth]["params"] != nm[meth]["params"]:
                        problems.append(
                            "SIGNATURE-CHANGE %s (%s -> %s)"
                            % (mwhere, om[meth]["params"],
                               nm[meth]["params"]))
    return problems


BREAKING_PREFIXES = ("REMOVED", "KIND-CHANGE", "SIGNATURE-CHANGE")


def breaking(problems):
    return [p for p in problems if p.startswith(BREAKING_PREFIXES)]
