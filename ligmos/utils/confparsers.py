# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Tue Feb 27 12:46:30 2018
#
#  @author: rhamilton

"""Module for configuration and password file parsing.

Meta-functions that use the outputs of these can be found in confutils.
"""


import configparser as conf

from . import classes
from ..workers import confUtils as confutils


def rawParser(confname):
    """A simple minded parsing of the given confname file.

    Returns a configparser object, or None if the file is missing
    (or unreadable).

    Args:
        confname: Path to the configuration file to parse
    """
    config = None
    try:
        with open(confname, 'r', encoding='utf-8') as f:
            config = conf.ConfigParser()
            config.read_file(f)
    except IOError as err:
        print("ERROR: Configuration file %s not found!" % (confname))
        print(str(err))

    return config


def parseConfig(conffile, confclass, passfile=None, debug=True,
                searchCommon=True, enableCheck=True):
    """Parse the given .conf file.

    confclass is *required*: it should be a class reference (and *NOT*
    an instance), and every non-common section is instantiated into
    it. Passing None raises a TypeError from assignConf.

    If searchCommon is true, it looks for 'database-', 'broker-',
    'queue-', or 'online-' tagged sections, assigns each to an
    instance of the appropriate class (see checkCommon), and removes
    them from the main config. If false, 'comcfg' is set to None.

    If enableCheck is true, each remaining section is kept only when
    its 'enabled' parameter is True; sections without it are assumed
    to be DISABLED and not returned. If enableCheck is False, all
    sections are returned except the configparser 'default' section,
    which is always skipped.

    Args:
        conffile: Path to the configuration file to parse
        confclass: Class to instantiate each section into (a class
            reference, not an instance)
        passfile: Optional password file; matching sections get their
            passwords assigned. Defaults to None
        debug: Print the found/enabled/common sections. Defaults to True
        searchCommon: Look for and pop the common tagged sections.
            Defaults to True
        enableCheck: Only return enabled sections. Defaults to True

    Returns:
        tuple: (finconfig, comcfg) where finconfig maps section titles
        to confclass instances and comcfg maps common section titles
        to their target instances (or None when searchCommon is
        False); (None, None) when the config or pass file is missing
        or unreadable.
    """
    config = rawParser(conffile)

    if config is None:
        # This now becomes the caller's problem to catch!
        return None, None

    if passfile is not None:
        passwords = rawParser(passfile)
        if passwords is None:
            # Again, make it the caller's problem to watch/fix.
            return None, None
        # Search for commonality between the password and config
        #   sections, and add passwords where they match
        config = confutils.assignPasses(config, passwords)

    # Order of operations is important!
    #   By checking the enabled status here, we can check to see if the
    #   common database- or broker- sections are enabled/disabled too.
    if enableCheck is True:
        enconfig = checkEnabled(config, enableKey='enabled')
    else:
        enconfig = dict(config)

    comcfg = None
    if searchCommon is True:
        # We pop the common config section if it's found, so need to remember
        #   to get the config back as a return value
        ncconfig, comcfg = checkCommon(enconfig)
    else:
        ncconfig = dict(enconfig)

    # We do the debug output here because it's easier to just work on
    #   all the given dicts rather than dance around the objects
    if debug is True:
        # Just for nice output lines
        sections = config.sections()
        tsections = ' '.join(sections)

        print("Found the following sections in the configuration file:")
        print("%s\n" % tsections)

        if enableCheck is True:
            print("Enabled:")
            esections = ' '.join(enconfig.keys())
            print("%s\n" % esections)

        if searchCommon is True:
            print("Common:")
            bsections = ' '.join(comcfg.keys())
            print("%s\n" % bsections)

    # Now make the config into a proper class of type confclass
    finconfig = {}
    for each in ncconfig:
        # If enableCheck was false, there's a DEFAULT section still lingering
        #   about and I hate it.  Check for that and skip it explicitly.
        if each.lower() != 'default':
            classed = confutils.assignConf(ncconfig[each], confclass,
                                           debug=debug)
            finconfig.update({each: classed})

    return finconfig, comcfg


def checkCommon(cfg):
    """Pop the common tagged sections out of cfg and assign them.

    Expects that cfg is a dict of configparser sections, which are then
    assigned to an instance of an appropriate type for that section.

    Sections are matched by prefix tag:
    - 'database-' and 'broker-' -> classes.baseTarget
    - 'queue-' -> classes.brokerCommandingTarget
    - 'online-' -> classes.onlineTarget

    Args:
        cfg: Dict mapping section title to its configparser section;
            the common sections are popped out of it as they're found

    Returns:
        tuple: (remaining cfg, comms), where comms maps each common
        section title to its assigned instance.
    """
    comms = {}

    # Things that will trigger us
    #   We keep the delimiter separate from the tags because it's easier
    #   to assemble the returned dictionary that way!
    commonTags = ['database-', 'broker-', 'queue-', 'online-']

    # First get the list of all sections
    sects = cfg.keys()

    for tag in commonTags:
        # All tags in commonTags are covered by the if/elif chain below;
        #   this just keeps pylint honest about the definition
        objtype = None
        if tag in ['database-', 'broker-']:
            objtype = classes.baseTarget
        elif tag in ['queue-']:
            objtype = classes.brokerCommandingTarget
        elif tag in ['online-']:
            objtype = classes.onlineTarget

        # See if any start with our current tag, and if so, grab their names
        csecs = [s for s in sects if s.lower().startswith(tag)]

        for each in csecs:
            # Use it to fill the common/core data structure. Since it's a
            #   class method it'll just fill up the class appropriately.
            targObj = confutils.assignConf(cfg[each], objtype)

            # Now purge the common section out so it doesn't get confused
            cfg.pop(each)

            # Now add it to our returned dictionary
            comms.update({each: targObj})

    return cfg, comms


def checkEnabled(conf, enableKey='enabled'):
    """Filter configuration sections by enabled status.

    Expects that conf is still a configparser instance.

    Check the conf for sections with a parameter matching the 'enableKey'
    parameter and return that section IFF (if and only if) it is True.

    If the 'enableKey' is not found, it's assumed to be a disabled section
    and it is NOT returned.

    Args:
        conf: ConfigParser instance
        enableKey: Key to check for enabled status. Defaults to 'enabled'

    Returns:
        Dictionary of enabled sections
    """
    enset = {}
    for sect in conf.sections():
        en = False
        try:
            en = conf[sect].getboolean(enableKey)
            if en is True:
                enset.update({sect: conf[sect]})
        except KeyError:
            pass

    return enset


def getterMcGetterface(obj, key, lower=True):
    """Get attribute value from object.

    Args:
        obj: Object to get attribute from
        key: Attribute name
        lower: Convert to lowercase. Defaults to True

    Returns:
        The attribute value, lowercased when lower is True and the
        value is a string; None if the attribute does not exist or if
        lower is True and the value has no .lower() method (e.g. it
        is not a string).
    """
    try:
        kval = getattr(obj, key)
        if lower is True:
            kval = kval.lower()
    except AttributeError:
        kval = None

    return kval


def regroupConfig(config, groupKey='instrument', ekeys=None, delim="_"):
    """Reorganize the given (parsed) configuration by group.

    Reorganize the given (parsed) configuration to be a dict organized by
    the given groupKey.

    The top-level key of the returned dict is the groupKey attribute
    value of each section. If ekeys is a list, each section's ekey
    attribute values (in order, delimited by '_') form the *inner*
    dict key under that group; if ekeys is None or anything else that
    is not a list, the groupKey value is reused as the inner key, and
    the same fallback applies when a list is given but no ekey
    matches.

    Args:
        config: Dict mapping section title to a configuration object
        groupKey: Attribute holding each section's group. Defaults to
            'instrument'
        ekeys: Optional list of attributes (in order) used to build
            the inner dict key. Defaults to None
        delim: Separator between ekey values in the inner key.
            Defaults to "_"

    Returns:
        dict: groupKey value -> {inner key: section object}; sections
        without a groupKey attribute are skipped.
    """
    # Reorganize the configuration to be per-instrument
    perInst = {}
    for csect in config:
        inst = getterMcGetterface(config[csect], groupKey)
        if inst is not None:
            if isinstance(ekeys, list):
                keytags = None
                for key in ekeys:
                    exval = getterMcGetterface(config[csect], key)
                    if exval is not None:
                        if keytags is None:
                            keytags = exval
                        else:
                            keytags = "%s%s%s" % (keytags, delim, exval)
                if keytags is None:
                    # No extra tags matched for this section, so fall
                    #   back to the groupKey value itself
                    keytags = inst
            else:
                # Default/fallback in case we didn't have any extra tags
                keytags = inst

            # Does this instrument already exist in our final dict?
            #   If so, grab all of the defined devices so far
            iDevices = perInst.get(inst, {})

            iDevices.update({keytags: config[csect]})
            perInst.update({inst: iDevices})

    return perInst
