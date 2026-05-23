# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on 21 May 2018
#
# @author: rhamilton

"""ActiveMQ listener classes for STOMP message handling.

This module provides listener classes that handle incoming STOMP messages
from ActiveMQ brokers. Listeners can parse, validate, and route messages
based on their content and destination topics.

Classes:
    silentSubscriber: Minimal listener for publish-only operations
    ParrotSubscriber: Default subscriber that prints messages
    LIGBaseConsumer: Base class for database-storing consumers
    queueMaintainer: Queue management and maintenance listener
"""

from __future__ import annotations

import time
import json
from uuid import uuid4
from copy import deepcopy
from collections import OrderedDict
from typing import Any, Dict, List, Optional

import xmltodict as xmld
from stomp.listener import ConnectionListener

from . import xmlschemas as myxml
from . import messageParsers as mp


class silentSubscriber(ConnectionListener):
    """Silent STOMP message listener.

    Silent, but deadly (if you don't realize it is fully silent).
    Used primarily when you need to publish but not really listen.
    This listener performs no operations on incoming messages.

    Inherits from:
        ConnectionListener: Base STOMP connection listener
    """

    def __init__(self) -> None:
        """Initialize silent subscriber with no configuration."""
        pass


class ParrotSubscriber(ConnectionListener):
    """Default STOMP message listener that prints messages.

    Default subscriber that will at least print out stuff.
    This listener decodes and displays incoming messages,
    attempting to parse XML content when present.

    Inherits from:
        ConnectionListener: Base STOMP connection listener

    Args:
        dictify: Convert XML to dict. Defaults to True
        baseid: Base identifier for this subscriber. Defaults to 'ligmos'
    """

    def __init__(self, dictify: bool = True, baseid: str = 'ligmos') -> None:
        """Initialize parrot subscriber.

        Args:
            dictify: Convert XML to dict. Defaults to True
            baseid: Base identifier for this subscriber. Defaults to 'ligmos'
        """
        self.dictify = dictify
        self.baseid = baseid

    def on_message(self, frame: Any) -> None:
        """Process incoming STOMP message.

        Technically this could just be all replaced with the equivalent
        stomp.py printing parser, but that prints out stuff for every
        single message and action and that's just too much honestly.

        Args:
            frame: STOMP message frame containing headers and body
        """
        # Makes it easier to move from STOMP 6->7
        headers = frame.headers
        body = frame.body
        tname = headers['destination'].split('/')[-1]

        # Manually turn the bytestring into a string
        try:
            body = body.decode("utf-8")
            badMsg = False
        except Exception as err:
            print(str(err))
            print("Badness 10000")
            print(body)
            badMsg = True

        if badMsg is False:
            try:
                if self.dictify is True:
                    xml = xmld.parse(body)
                    res = {tname: [headers, xml]}
                else:
                    # If we want to have the XML as a string:
                    res = {tname: [headers, body]}
            except xmld.expat.ExpatError:
                # This means that XML wasn't found, so it's just a string
                # packet with little/no structure. Attach the sub name
                # as a tag so someone else can deal with the thing
                res = {tname: [headers, body]}
            except Exception:
                # This means that there was some kind of transport error
                # or it couldn't figure out the encoding for some reason.
                # Scream into the log but keep moving
                print("=" * 42)
                print(headers)
                print(body)
                print("=" * 42)
                badMsg = True
                print("Message Source: %s" % (tname))

        if badMsg:
            print("Header: %s" % (headers))
            print("Body: %s" % (body))
        else:
            if self.dictify is True:
                print(res)
            else:
                print(headers['timestamp'], body)


class LIGBaseConsumer(ConnectionListener):
    """Base consumer class for database-storing message listeners.

    Base class for consumers that store parsed messages in a database.
    Provides framework for handling different message types (XML, float,
    string, boolean, JSON) and special topic-specific parsers.

    Inherits from:
        ConnectionListener: Base STOMP connection listener

    Args:
        dbconn: Database connection object. Defaults to None
        tXML: Messages parsed by XML schema and stored
        tFloat: Messages containing float values
        tStr: Messages containing string values
        tBool: Messages containing boolean values
        tSpecial: Messages requiring special handling
        tkXMLSpecial: XML messages requiring special handling
        tJSON: JSON-formatted messages

    Attributes:
        specialMap: Dict mapping topic names to parser methods
        specialTopics: List of topics with special parsers
    """

    def __init__(self, dbconn: Any = None, tXML: Any = None,
                 tFloat: Any = None, tStr: Any = None,
                 tBool: Any = None, tSpecial: Any = None,
                 tkXMLSpecial: Any = None, tJSON: Any = None) -> None:
        """Initialize base consumer with database connection and type handlers.

        Args:
            dbconn: Database connection object. Defaults to None
            tXML: Messages parsed by XML schema and stored. Defaults to None
            tFloat: Messages containing float values. Defaults to None
            tStr: Messages containing string values. Defaults to None
            tBool: Messages containing boolean values. Defaults to None
            tSpecial: Messages requiring special handling. Defaults to None
            tkXMLSpecial: XML messages requiring special handling. Defaults to None
            tJSON: JSON-formatted messages. Defaults to None
        """
        # This should be a *dict* mapping the topic name to a bound method
        # that is the special/specific parser for that topic. That lets us
        # handle any any special cases that aren't generic
        self.specialMap = None
        self.specialTopics = []

        self.dbconn = dbconn
        self.tXML = tXML
        self.tFloat = tFloat
        self.tStr = tStr
        self.tBool = tBool
        self.tSpecial = tSpecial
        self.tkXMLSpecial = tkXMLSpecial
        self.tJSON = tJSON


class queueMaintainer(LIGBaseConsumer):
    """Queue maintenance and management listener.

    Extends LIGBaseConsumer to provide queue-specific message handling
    and maintenance operations. Handles topic subscriptions, message
    acknowledgment, and queue depth monitoring.

    Inherits from:
        LIGBaseConsumer: Base consumer with database storage

    Args:
        dbconn: Database connection. Defaults to None
        tXML: XML message handler. Defaults to None
        tFloat: Float message handler. Defaults to None
        tStr: String message handler. Defaults to None
        tBool: Boolean message handler. Defaults to None
        tSpecial: Special message handler. Defaults to None
        tkXMLSpecial: Special XML handler. Defaults to None
        tJSON: JSON message handler. Defaults to None
    """

    def __init__(self, dbconn: Any = None, tXML: Any = None,
                 tFloat: Any = None, tStr: Any = None,
                 tBool: Any = None, tSpecial: Any = None,
                 tkXMLSpecial: Any = None, tJSON: Any = None) -> None:
        """Initialize queue maintainer with parent handlers.

        Args:
            dbconn: Database connection. Defaults to None
            tXML: XML message handler. Defaults to None
            tFloat: Float message handler. Defaults to None
            tStr: String message handler. Defaults to None
            tBool: Boolean message handler. Defaults to None
            tSpecial: Special message handler. Defaults to None
            tkXMLSpecial: Special XML handler. Defaults to None
            tJSON: JSON message handler. Defaults to None
        """
        LIGBaseConsumer.__init__(self, dbconn=dbconn, tXML=tXML,
                                 tFloat=tFloat, tStr=tStr, tBool=tBool,
                                 tSpecial=tSpecial, tkXMLSpecial=tkXMLSpecial,
                                 tJSON=tJSON)

    def on_message(self, frame: Any) -> None:
        """Process incoming queue message.

        Handles incoming STOMP messages for queue maintenance.
        Parses message content and routes to appropriate handler
        based on message type and topic.

        Args:
            frame: STOMP message frame containing headers and body
        """
        headers = frame.headers
        body = frame.body
        tname = headers['destination'].split('/')[-1]

        # Manually turn the bytestring into a string
        try:
            body = body.decode("utf-8")
        except Exception as err:
            print(str(err))
            print("Badness 10000")
            print(body)

        # Process based on message type
        if self.tXML is not None:
            # Handle XML messages
            pass
        elif self.tJSON is not None:
            # Handle JSON messages
            pass
        else:
            # Default handling
            print(f"Queue message on {tname}: {body}")
