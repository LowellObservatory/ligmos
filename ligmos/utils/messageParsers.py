# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 28 Jun 2019
#
#  @author: rhamilton

"""Message parsing utilities for various data formats.

This module provides functions for parsing and flattening messages
in different formats (XML, JSON, plain text) for database storage
and further processing.

Functions:
    flatten: Flatten nested dictionary structure
    parserFlatPacket: Parse and flatten XML packet
    parserSimple: Simple parser for basic messages
    parseJSON: Parse JSON message and optionally flatten
"""


import os
import json
import collections.abc

import xmlschema as xmls

from . import packetizer


# distutils was removed from the standard library in Python 3.12, and it
# must not be imported unconditionally (it only exists on older interpreters
# or via the setuptools shim, which is not guaranteed in a fresh venv).
# This is a verbatim port of distutils.util.strtobool so that behavior is
# identical on every supported Python version.
_TRUE_VALUES = {'y', 'yes', 't', 'true', 'on', '1'}
_FALSE_VALUES = {'n', 'no', 'f', 'false', 'off', '0'}


def _strtobool(val):
    """Convert a string representation of truth to True (1) or False (0).

    True values are 'y', 'yes', 't', 'true', 'on', and '1'; false values
    are 'n', 'no', 'f', 'false', 'off', and '0' (case-insensitive).
    Raises ValueError if *val* is not a valid truth string.
    """
    val = val.lower()
    if val in _TRUE_VALUES:
        return 1
    if val in _FALSE_VALUES:
        return 0
    raise ValueError("invalid truth value %r" % (val,))


def flatten(d, parent_key='', sep='_'):
    """Flatten nested dictionary structure.

    Recursively flattens a nested dictionary by joining keys with separator.

    Args:
        d: Dictionary to flatten
        parent_key: Parent key prefix. Defaults to ''
        sep: Key separator. Defaults to '_'

    Returns:
        Dict: Flattened dictionary with joined keys

    Example:
        >>> flatten({'a': {'b': 1}})
        {'a_b': 1}
    """
    items = []
    for k, v in d.items():
        new_key = parent_key + sep + k if parent_key else k
        if isinstance(v, collections.abc.MutableMapping):
            items.extend(flatten(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def parserFlatPacket(hed, msg, schema=None, db=None, debug=False,
                     timestampKey='influx_ts', returnParsed=False):
    """Parse a schema-validated XML packet into a flat InfluxDB packet.

    Validates msg against the schema (trying each version in order
    when a dict of schemas is given), converts the result to a flat
    field dict (nested dicts are flattened), extracts the timestamp
    field (timestampKey with _s/_ms/_ns precision), and either
    returns the parsed pieces or builds and commits an InfluxDB
    packet. The measurement name is the topic basename, with the
    schema version appended when a versioned dict was used.

    Args:
        hed: AMQ message headers (the 'destination' key is the topic)
        msg: XML message body
        schema: An xmlschema XMLSchema, or a dict of
            {version: XMLSchema} to try in order. Defaults to None
        db: A database object with singleCommit(); None to skip the
            write. Defaults to None
        debug: Print debug information. Defaults to False
        timestampKey: Base name of the timestamp field in the packet
            (looked up as timestampKey_s/_ms/_ns). Defaults to
            'influx_ts'
        returnParsed: Return the parsed (meas, ts, timeprec, fields)
            tuple instead of building/committing a packet.
            Defaults to False

    Returns:
        tuple or None: (meas, ts, timeprec, fields) when
        returnParsed is True; None otherwise (the packet is committed
        to db instead when db is given).
    """
    # Default timestamp; the schema pass below may override it
    ts = None
    # This is really the topic name, so we'll make that the measurement name
    #   for the sake of clarity. It NEEDS to be a list until I fix packetizer!
    meas = [os.path.basename(hed['destination'])]

    # Bail if there's a schema not found; needs expansion here
    if schema is None:
        print("FATAL ERROR: No schema found for topic %s!" % (meas[0]))
        return None

    # In this house, we only store valid packets!
    if isinstance(schema, dict):
        # For now, just be super lazy and try all the versions defined
        #   and see which one sticks. Warning: it might be none of them!
        best = None
        for verKey in schema:
            testSchema = schema[verKey]
            #print("Testing schema:")
            #print(testSchema.url)
            good = testSchema.is_valid(msg)
            if good is True:
                # Override the schema variable with the one that worked
                best = verKey
                #print("Found working schema version: %s" % (verKey))
                break
        if best is not None:
            schema = schema[best]
        else:
            print("Failed to find a working schema :(")
            good = False
            schema = None
    else:
        # print("Schema was not a dict, so no other versions to check.")
        # print(type(schema))
        #
        # We still need this because the version is now used as an extra
        #   database metric postfix if it is there
        best = None
        good = schema.is_valid(msg)

    if best == "latest":
        # The reserved key schemaDicter() uses for the plain,
        #   unversioned schema of a mixed plain+versioned topic;
        #   there's no version to postfix onto the measurement name
        best = None

    # A DIRTY DIRTY HACK
    if schema is not None:
        try:
            xmlp = schema.to_dict(msg, decimal_type=float, validation='lax')
            # print(xmlp)
            good = True
        except xmls.XMLSchemaValidationError:
            good = False

    if good is True:
        try:
            # print("Trying to_dict")
            xmlp = schema.to_dict(msg, decimal_type=float, validation='lax')
            # I HATE THIS
            if isinstance(xmlp, tuple):
                xmlp = xmlp[0]

            # Back to normal.
            keys = xmlp.keys()

            fields = {}
            # Store each key:value pairing
            # print("Storing keys")
            # print(keys)
            for each in keys:
                val = xmlp[each]

                # TESTING
                if isinstance(val, dict):
                    flatVals = flatten(val, parent_key=each)
                    fields.update(flatVals)
                else:
                    fields.update({each: val})

            if fields is not None:
                if timestampKey is not None:
                    print("Specified timestamp key: %s" % (timestampKey))
                    # Find a key that starts with the given timestampKey.  In
                    #   pretty much all the cases I control, this will be
                    #   influx_ts_s or influx_ts_ms
                    # It's assumed that it's already in the right format,
                    #   e.g. INTEGER quantity from the epoch; if it's wrong,
                    #   you'll get influxdb errors in the log and nothing will
                    #   actually be posted!
                    fieldKeys = fields.keys()
                    validTS = True
                    if "%s_s" % (timestampKey) in fieldKeys:
                        timeprec = "s"
                    elif "%s_ms" % (timestampKey) in fieldKeys:
                        timeprec = "ms"
                    elif "%s_ns" % (timestampKey) in fieldKeys:
                        timeprec = "ns"
                    else:
                        # If we end up in here, we didn't find a valid choice
                        #   so set it to None and set defaults
                        validTS = False
                        timeprec = 's'
                        ts = None

                    # There was no good way to set ts above without copying
                    #   and pasting a bunch (at least that I could suss out)
                    #   so check if our flag
                    if validTS is True:
                        try:
                            validTSKey = "%s_%s" % (timestampKey, timeprec)
                            print("Timestamp key: %s" % (validTSKey))
                            ts = fields.pop(validTSKey)
                        except KeyError:
                            print("Timestamp key %s not found, using None"
                                  % (timestampKey))
                            ts = None
                            timeprec = 's'
                else:
                    # Need this for older codes that don't specify this
                    ts = None
                    timeprec = 's'

                # Note: passing ts=None lets python Influx do the timestamp
                # print("Making packet")
                if best is not None:
                    # This means we had a version of the packet and not
                    #   just the base topic name, so add the version in
                    #   as a postfix for the measurement name.
                    #
                    # For the LDT, this could be a TCS or
                    #   other LabVIEW thing's release version.  For the
                    #   Mesa, this could be a subtype of info stuffed into
                    #   a single topic like *.loisTelemetry
                    #
                    # Keep the full version tag (including the
                    #   fudged-in "v"; an earlier [1:] strip truncated
                    #   the tag value, see
                    #   https://github.com/LowellObservatory/ligmos/issues/21)
                    #
                    # Remember; meas is a list and must remain a list!
                    meas = "%s_%s" % (meas[0], best)
                    meas = [meas]

                # Allow a quick exit here after parsing and sorting in case
                #   we need to further organize the results in another function
                #   before sending it off to the database.  In most cases this
                #   will be False, but it's handy sometimes (like PurpleAir).
                if returnParsed is True:
                    return meas, ts, timeprec, fields
                #print("Just before makeInfluxPacket")
                print(ts, timeprec)
                packet = packetizer.makeInfluxPacket(meas=meas,
                                                     ts=ts,
                                                     tags=None,
                                                     fields=fields)

                # print("Packet done")
                print(packet)

                # Actually commit the packet. singleCommit opens it,
                #   writes the packet, and then optionally closes it.
                if db is not None:
                    print("Sending packet")
                    db.singleCommit(packet, table=db.tablename,
                                    close=True, timeprec=timeprec)
                    # print("Sent!")
        except xmls.XMLSchemaDecodeError as err:
            print(err.message.strip())
            print(err.reason.strip())

        # Added for iteratively testing parsed packets outside of the
        #   usual operational mode (like in toymodels/PacketSchemer)
        if debug is True:
            print(fields)
    else:
        if debug is True:
            print("Packet was bad!?")
            print(hed)
            print(msg)
    return None


def parserSimple(hed, msg, db=None, datatype='float'):
    """Parse a single-value message into an InfluxDB packet.

    Converts msg to the requested datatype (a failed conversion
    yields the -9999 error sentinel, matching the instrument
    convention), builds a one-field InfluxDB packet for the topic,
    and commits it via db.singleCommit when db is given.

    Args:
        hed: AMQ message headers (the 'destination' key is the topic)
        msg: Message body (the single value)
        db: A database object with singleCommit(); None to skip the
            write. Defaults to None
        datatype: Target type -- 'float', 'string', or 'bool'.
            Defaults to 'float'
    """
    # print("Parsing a simple float message: %s" % msg)
    topic = os.path.basename(hed['destination'])
    if datatype.lower() == 'float':
        try:
            val = float(msg)
        except ValueError as err:
            print(str(err))
            val = -9999.
    elif datatype.lower() == 'string':
        val = str(msg)
    elif datatype.lower() == 'bool':
        try:
            val = _strtobool(msg)
        except ValueError as err:
            print(str(err))
            val = -9999
    else:
        # Unsupported datatype: use the same error sentinel as float/bool
        print("DEFINITELY NOT YET FINISHED")
        val = -9999.

    # Make the InfluxDB style packet
    meas = [topic]
    tag = {}

    fields = {"value": val}

    # Make and store the influx packet
    # Note: passing ts=None lets python Influx do the timestamp for you
    packet = packetizer.makeInfluxPacket(meas=meas,
                                         ts=None,
                                         tags=tag,
                                         fields=fields)

    # Actually commit the packet. singleCommit opens it,
    #   writes the packet, and then optionally closes it.
    if db is not None:
        db.singleCommit(packet, table=db.tablename, close=True)


# tags is never mutated downstream (see packetizer.makeInfluxPacket,
#   which converts None -> {}); None default avoids a shared mutable
#   dict across calls. debug is part of the public calling
#   convention; keep the signature.
# pylint: disable-next=unused-argument
def parseJSON(hed, msg, makeFlat=True, tags=None, db=None, debug=False):
    """Parse a JSON message into an InfluxDB packet.

    The JSON body is flattened (makeFlat=True) and each value is
    converted to a float where possible, else kept as a string. The
    packet is committed via db.singleCommit when db is given.

    Args:
        hed: AMQ message headers (the 'destination' key is the topic)
        msg: JSON message body
        makeFlat: Flatten nested JSON into dot-separated keys.
            Defaults to True
        tags: Optional tags dict for the packet. Defaults to None
        db: A database object with singleCommit(); None to skip the
            write. Defaults to None
        debug: Part of the public calling convention; reserved.
            Defaults to False

    With makeFlat=True, this will very closely resemble the setup that
    the PWI4 values arrive in and let us use most of the same codepath.

    TODO: Consider the usage of json2xml to scab in schema based checking::

        from json2xml import json2xml
        from json2xml.utils import readfromurl, readfromstring, readfromjson

        j = '{"id":1,"current":0.020,"voltage":117.1,"act_power":0.0,
              "aprt_power":2.4,"pf":0.00,"freq":60.0,"calibration":"factory"}'
        d = readfromstring(j)
        d.update({"name": "casspwr1"})
        thisXML = json2xml.Json2xml(d, wrapper="shelly_pwrmon").to_xml()
        ...

    """
    topic = os.path.basename(hed['destination'])

    dat = json.loads(msg)
    if makeFlat is True:
        ndat = flatten(dat, sep=".")
    else:
        ndat = dat

    fdat = {}
    for key in ndat.keys():
        # Just try to make everything a float, and if it fails it's a string!
        try:
            newVal = float(ndat[key])
        except (ValueError, TypeError):
            # None (JSON null), lists, and nested objects (with
            #   makeFlat=False) aren't floats; keep as a string
            newVal = str(ndat[key])

        fdat.update({key: newVal})

    # Make the InfluxDB style packet
    meas = [topic]

    # Make and store the influx packet
    # Note: passing ts=None lets python Influx do the timestamp for you
    packet = packetizer.makeInfluxPacket(meas=meas,
                                         ts=None,
                                         tags=tags,
                                         fields=fdat)

    # Actually commit the packet. singleCommit opens it,
    #   writes the packet, and then optionally closes it.
    if db is not None:
        db.singleCommit(packet, table=db.tablename, close=True)
