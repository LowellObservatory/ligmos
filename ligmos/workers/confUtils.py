# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 7 Jun 2019
#
#  @author: rhamilton

"""Configuration utility functions.

This module provides utility functions for configuration parsing
and assignment.

Functions:
    assignComm: Assign communication configuration
    assignPasses: Assign passwords to configuration
    assignConf: Assign configuration to class
    valChecks: Validate configuration values
"""



def assignComm(conf, comm, commkey='connection'):
    """Point each conf section's commkey attribute at its comm object.

    Args:
        conf: Dict of objects of some ligmos.utils.classes class
        comm: Dict of baseTarget objects mapping each commkey value
            to the connection object
        commkey: Name of the attribute on each conf object that holds
            the comm section to look up. Defaults to 'connection'

    Returns:
        The given conf dict (modified in place). A section whose
        commkey value is missing from comm is set to None (printed);
        a section missing the commkey attribute entirely raises
        AttributeError.
    """
    for sec in conf.keys():
        # Look for the specified key that tells us which comm section to
        #   stuff into it for later use
        try:
            # Get the *value* of that attribute
            ck = getattr(conf[sec], commkey)

            # Does comm contain ck?  Let's check!
            #   Remember - comm is a dict so we can't use getattr
            cobj = comm[ck]
        except KeyError as err:
            print(str(err))
            ck = None
            cobj = None

        # Actually set the commkey to the thing we found in comm
        setattr(conf[sec], commkey, cobj)

    return conf


def assignPasses(conf, passes, debug=True):
    """Assign passwords from passes into the matching conf sections.

    Probably very, very, very insecure.

    Checks to see if there is a 'user' property in the given config,
    and then tries to get a 'password' property from the same section
    in the given passes. Every conf section ends up with a
    'password' entry: the matched one, or the string 'None' when the
    password is missing from passes.

    Args:
        conf: ConfigParser instance (modified in place)
        passes: ConfigParser instance holding the passwords
        debug: Print when a section has no password. Defaults to True

    Returns:
        The given conf (modified in place)
    """
    # Get the big list 'o sections that we will check
    csects = conf.sections()

    for each in csects:
        con = conf[each]
        # See if we can find username for this instrument
        try:
            iuser = con['user']
            # Quick and dirty typecheck
            if iuser.lower() == 'none':
                iuser = None
        except KeyError:
            iuser = None

        try:
            passw = passes[each]['password']
        except KeyError:
            if debug is True:
                print("Username %s in section %s has no password!" %
                      (iuser, each))
            # This must be a string! Otherwise it'll throw a TypeError
            #   at you when you actually try to assign it to the section
            passw = 'None'

        # Actually update the configuration section with this password
        conf[each]['password'] = passw

    return conf


def assignConf(conf, obj, backfill=False, debug=False):
    """Instantiate obj and fill it from a parsed configuration section.

    Given an arbitrary class reference and a parsed configuration
    section (conf), assign keys from the latter into parameters in the
    former.

    Assumes that ALL keys in the class are present in the configuration;
    if they aren't, then they're set to ``None`` and caught/announced in
    the ``KeyError`` exception below.

    If 'backfill' is False, parameters that are in the *configuration
    file* but not in the given class are *ignored* completely.  If
    True, they're added to the given class with a warning.

    Args:
        conf: A single configparser section (dict-like) of key/value
            strings
        obj: Class reference to instantiate (not an instance)
        backfill: Add configuration keys that the class lacks.
            Defaults to False
        debug: Print the missing expected keys. Defaults to False

    Returns:
        The new instance of obj with the configuration values assigned
        (missing keys set to None).
    """
    # Make an instance of our given object/class
    classy = obj()

    # Get the list of parameters in the instance (classy) given class (obj)
    oparams = list(classy.__dict__.keys())

    # Now do the same for the configuration object (conf)
    cparams = list(conf.keys())

    # Check to see if there are any that are in the class but not in the conf
    #   If there are, keydiffs will != [] and they'll be shoved into the class
    #   with a warning if backfill is True, otherwise they're ignored entirely
    keydiffs = list(set(cparams) - set(oparams))

    for key in classy.__dict__:
        try:
            # Remember: key is from the input class here
            kval = conf[key]

            # Check to see if it's a comma-separated-list, and other parsing
            #   stuff happens to check for none/true/false
            nkval = valChecks(kval)

            # Actually set the parameter (key) in the class (classy)
            #   to the value that we found/cleaned up (nkval)
            setattr(classy, key, nkval)
        except KeyError:
            if debug is True:
                print("Section %s: Missing expected configuration key %s" %\
                      (classy.name, key))

            # Just set it to None and move on with our lives
            setattr(classy, key, None)

    if backfill is True:
        # If there are any, that is
        if keydiffs:
            for orphan in keydiffs:
                orphVal = valChecks(conf[orphan])
                print("Setting orphan object key %s to %s" % (orphan, orphVal))
                setattr(classy, orphan, orphVal)

    return classy


def valChecks(kval):
    """Convert a config string (possibly comma-separated) to Python types.

    Each comma-separated element is trimmed, and 'none', 'false', and
    'true' (case-insensitive) become None, False, and True;
    everything else is kept as the string. A single element is
    returned unwrapped; multiple elements are returned as a list.

    Args:
        kval: Configuration value string (always a string by the time
            it reaches this function)

    Returns:
        The single converted value, or a list of them.
    """
    # It'll always be a string by this point, so it should always
    #   have a .split() method.  If not, someone else has mucked about
    #   with the configuration object before it got here.
    kval = kval.strip().split(",")

    # Trim off leading/trailing whitespace for each. Also make sure
    #    that it's a list, no matter what, so we can itterate over it.
    kval = [kv.strip() for kv in kval]

    # kval is now definitely a list
    allval = []
    for val in kval:
        # Some icky type checks
        if val.lower() == "none":
            nkval = None
        elif val.lower() == 'false':
            nkval = False
        elif val.lower() == 'true':
            nkval = True
        else:
            nkval = val
        # Put it into a list in case there's more than one
        allval.append(nkval)

    # If there's just one thing that we found, return it alone. Otherwise
    #   return the full list of stuff
    if len(allval) == 1:
        nkval = allval[0]
    else:
        nkval = allval

    return nkval
