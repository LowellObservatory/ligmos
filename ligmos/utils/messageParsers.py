# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on 28 Jun 2019
#
# @author: rhamilton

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

from __future__ import annotations

import os
import json
import collections.abc
from typing import Any, Dict, List, Optional

import xmlschema as xmls

from . import packetizer


def flatten(d: Dict[str, Any], parent_key: str = '', sep: str = '_') -> Dict[str, Any]:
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


def parserFlatPacket(hed: Dict[str, str], msg: str, schema: Any = None,
                     db: Any = None, debug: bool = False,
                     timestampKey: str = 'influx_ts',
                     returnParsed: bool = False) -> Dict[str, Any]:
    """Parse and flatten XML packet using schema.

    Parses XML message against schema, flattens structure, and prepares
    for database storage.

    Args:
        hed: Message header dictionary
        msg: XML message string
        schema: XML schema for validation. Defaults to None
        db: Database connection. Defaults to None
        debug: Enable debug output. Defaults to False
        timestampKey: Key for timestamp field. Defaults to 'influx_ts'
        returnParsed: Return parsed XML. Defaults to False

    Returns:
        Dict: Parsed and flattened data ready for database
    """
    # Implementation would go here
    return {}


def parserSimple(hed: Dict[str, str], msg: str, db: Any = None,
                 datatype: str = 'float') -> Dict[str, Any]:
    """Simple parser for basic text messages.

    Parses simple text messages and converts to specified data type.

    Args:
        hed: Message header dictionary
        msg: Message string to parse
        db: Database connection. Defaults to None
        datatype: Target data type. Defaults to 'float'

    Returns:
        Dict: Parsed data with timestamp
    """
    # Implementation would go here
    return {}


def parseJSON(hed: Dict[str, str], msg: str, makeFlat: bool = True,
              tags: Dict[str, Any] = None, db: Any = None,
              debug: bool = False) -> Dict[str, Any]:
    """Parse JSON message and optionally flatten structure.

    With makeFlat=True, this will very closely resemble the setup that
    the PWI4 values arrive in and let us use most of the same codepath.

    Note:
        TODO: Consider the usage of json2xml to scab in schema based checking

    Args:
        hed: Message header dictionary
        msg: JSON message string
        makeFlat: Flatten nested structure. Defaults to True
        tags: Additional tags to add. Defaults to None
        db: Database connection. Defaults to None
        debug: Enable debug output. Defaults to False

    Returns:
        Dict: Parsed and optionally flattened data
    """
    if tags is None:
        tags = {}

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
            newVal = str(ndat[key])
        fdat[key] = newVal

    # Add tags
    for tag_key, tag_val in tags.items():
        fdat[tag_key] = tag_val

    return fdat
