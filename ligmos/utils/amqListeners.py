# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 21 May 2018
#
#  @author: rhamilton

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


import time
from uuid import uuid4
from copy import deepcopy
from collections import OrderedDict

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
    def __init__(self):
        """Initialize silent subscriber with no configuration."""


class ParrotSubscriber(ConnectionListener):
    """
    Default subscriber that will at least print out stuff
    """
    def __init__(self, dictify=True, baseid='ligmos'):
        """Initialize parrot subscriber.

        Args:
            dictify: Convert XML to dict. Defaults to True
            baseid: Base identifier for this subscriber. Defaults to 'ligmos'
        """
        self.dictify = dictify
        self.baseid = baseid

    # Subclassing stomp.listener.ConnectionListener
    def on_message(self, frame):
        """Print a received frame, optionally dictifying its XML body.

        Technically this could just be all replaced with the equivalent
        stomp.py printing parser, but that prints out stuff for every single
        message and action and that's just too much honestly.

        Args:
            frame: The STOMP frame to print; its destination's last
                segment is used as the topic name and its body is
                decoded as UTF-8 (a dictified XML parse when
                self.dictify is True, otherwise the raw text)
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

        # Initialized up front so a message that fails to parse below
        #   prints None instead of crashing on an undefined variable
        res = None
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
                #   packet with little/no structure. Attach the sub name
                #   as a tag so someone else can deal with the thing
                res = {tname: [headers, body]}
            except Exception:
                # This means that there was some kind of transport error
                #   or it couldn't figure out the encoding for some reason.
                #   Scream into the log but keep moving
                print("="*42)
                print(headers)
                print(body)
                print("="*42)
                badMsg = True

        print("Message Source: %s" % (tname))
        if badMsg:
            print("Header: %s" % (headers))
            print("Body: %s" % (body))
        else:
            if self.dictify is True:
                print(res)
            else:
                # Not every broker stamps a 'timestamp' header; .get()
                #   keeps a message without one from killing the printer
                print(headers.get('timestamp'), body)


class LIGBaseConsumer(ConnectionListener):
    """Base AMQ message consumer for the LIG stack.

    Routes incoming messages to the right parser based on the topic:
    topics mapped in the special parser dicts get topic-specific
    handling, and everything else is handled by the generic parsers
    (XML schema, float, string, bool, or JSON). Parsed XML packets
    are optionally committed to a database via the dbconn handle.
    The queueMaintainer subclass specializes the routing by adding
    command-queue handling.
    """

    def __init__(self, dbconn=None,
                 tXML=None, tFloat=None, tStr=None, tBool=None,
                 tSpecial=None, tkXMLSpecial=None, tJSON=None):
        """Register the topic-to-parser maps for message routing.

        Args:
            dbconn: Database connection handle used by parsers that
                commit. Defaults to None
            tXML: List of topics fully parsed by an XML schema and
                stored. Defaults to None
            tFloat: List of topics parsed as floats. Defaults to None
            tStr: List of topics parsed as strings. Defaults to None
            tBool: List of topics parsed as bools. Defaults to None
            tSpecial: Dict mapping topic name to a custom parser
                method. Defaults to None
            tkXMLSpecial: Dict mapping topic name to a custom parser
                for messages that can be parsed with an XML schema
                but then require further work (usually due to the use
                of tags). Defaults to None
            tJSON: Dict mapping topic name to its tags, for JSON
                messages. Defaults to None
        """
        # This should be a *dict* mapping the topic name to a bound method
        #   that is the special/specific parser for that topic.  That lets us
        #   handle any any special cases that aren't generic
        self.specialMap = None
        self.specialTopics = []
        if isinstance(tSpecial, dict):
            self.specialMap = tSpecial
            self.specialTopics = list(tSpecial.keys())

        self.jSpecialTopics = []
        if isinstance(tJSON, dict):
            self.jSpecialTopics = list(tJSON.keys())

        # This should be a *dict* mapping the topic name to a bound method
        #   that is the special/specific parser for that topic.
        # The difference from the above is that the first step will be to
        #   parse the message using an XML schema, and not just a totally
        #   custom parser or any sort
        self.specialXMLMap = None
        self.specialXMLTopics = []
        if isinstance(tkXMLSpecial, dict):
            self.specialXMLMap = tkXMLSpecial
            self.specialXMLTopics = list(tkXMLSpecial.keys())

        # These topics are handled entirely by generic parsers
        self.tXML = tXML
        self.tFloat = tFloat
        self.tStr = tStr
        self.tBool = tBool
        self.tJSON = tJSON

        # Database handle
        self.dbconn = dbconn

        if self.tXML is None and not self.specialXMLTopics:
            # If we have no XML packets, skip the schema business because
            #   it's really not needed at all for this listener
            self.schemaDict = None
            self.schemaList = None
        else:
            # Grab all the schemas that are in the ligmos library
            self.schemaDict = myxml.schemaDicter()
            self.schemaList = list(self.schemaDict.keys())
            print(self.schemaDict)

    def on_message(self, frame):
        """Route a received frame to the appropriate generic parser.

        Routes the messages (picked up from the frame) to the appropriate
        generic parsers.  Some capability for custom/special handling
        such as parsing with an XML schema and then handing off the result
        for further actions (especially queue command messages)

        Args:
            frame: The STOMP frame to route; its destination's last
                segment is the topic name looked up in the special
                topic lists, with a fallback through the JSON, XML,
                and single-type (float/bool/str) parsers
        """
        # Makes it easier to move from STOMP 6->7
        headers = frame.headers
        body = frame.body

        badMsg = False
        tname = headers['destination'].split('/')[-1].strip()

        # Manually turn the bytestring into a string
        try:
            body = body.decode("utf-8")
            badMsg = False
            print("Processing message on %s: %s" % (tname, body))
        except UnicodeDecodeError as err:
            print(str(err))
            print("Badness 10000")
            print(body)
            badMsg = True

        # Now send the packet to the right place for processing.
        if badMsg is False:
            try:
                if tname in self.specialTopics:
                    print("Defined special topic")
                    # Look for special topics first!
                    funcRef = self.specialMap[tname]
                    funcRef(headers, body, db=self.dbconn)
                elif tname in self.specialXMLTopics:
                    print("Defined special XML topic")
                    # Look for kinda XML special topics second!
                    schema = myxml.findNamedSchema(self.schemaList,
                                                   self.schemaDict,
                                                   tname)
                    funcRef = self.specialXMLMap[tname]

                    # To make sure nothing gets posted early, I'm
                    #   specifically _not_ handing over the db connection.
                    rP = mp.parserFlatPacket(headers, body,
                                             schema=schema, db=None,
                                             returnParsed=True)

                    # Now pass it off to the custom parsing function
                    #   The custom parsing function MUST follow this call,
                    #   accepting one positional argument and a keyword arg
                    #   of 'db'.  The latter can just be a dummy but it's
                    #   gotta be there!
                    funcRef(rP, db=self.dbconn)
                elif tname in self.jSpecialTopics:
                    theseTags = self.tJSON[tname]
                    mp.parseJSON(headers, body, tags=theseTags,
                                 db=self.dbconn, makeFlat=True)
                elif (self.tXML is not None) and (tname in self.tXML):
                    print("Defined regular XML topic")
                    # full parsing of XML (schema-based) third
                    schema = myxml.findNamedSchema(self.schemaList,
                                                   self.schemaDict,
                                                   tname)
                    # A note about time (timestampKey):
                    #   It should be given in sec/ms/nanosec from the epoch,
                    #   already localized to the timezone of your influxdb
                    #   instance.  For many of my things, I've done that in
                    #   the device parsing/preparation state and stored it in
                    #   the XML as "influx_ts_" + ("s" ||  "ms" || "ns")
                    #   depending on the precision available from each device.
                    # If the packet has no key called influx_ts,
                    #   the timestamp will not be parsed and influx itself will
                    #   timestamp the data upon injestion.
                    mp.parserFlatPacket(headers, body,
                                        timestampKey='influx_ts',
                                        schema=schema, db=self.dbconn,
                                        returnParsed=False)
                elif (self.tFloat is not None) or\
                     (self.tBool is not None) or (self.tStr is not None):
                    print("Defined single type (float, str, bool)")
                    # Everything else goes last
                    if (self.tFloat is not None) and (tname in self.tFloat):
                        simpleDtype = 'float'
                    elif (self.tStr is not None) and (tname in self.tStr):
                        simpleDtype = 'string'
                    elif (self.tBool is not None) and (tname in self.tBool):
                        simpleDtype = 'bool'
                    else:
                        print("WARNING - Unknown type! Skipping %s" % (tname))
                        simpleDtype = None

                    if simpleDtype is not None:
                        mp.parserSimple(headers, body, db=self.dbconn,
                                        datatype=simpleDtype)
                else:
                    print("Orphan topic: %s" % (tname))
                    print(headers)
                    print(body)
            except Exception as err:
                # Mostly this catches instances where the topic name doesn't
                #   have a schema, but it catches all oopsies really
                print("="*11)
                print("WTF!!!")
                print(str(err))
                print(headers)
                print(body)
                print("="*11)


class queueMaintainer(LIGBaseConsumer):
    """LIGBaseConsumer variant that maintains a command queue.

    The first two positional arguments are the command topic and the
    reply topic. Command packets (flat-parsed XML, with a cmd_id tag)
    are queued with a time-on-queue stamp so workers can pull them,
    do the work, and send the results back on the reply topic.
    """

    def __init__(self, *args, **kwargs):
        """Store the command/reply topics and register the queue handler.

        Args:
            *args: First is the command topic, second is the reply
                topic (order matters!)
            **kwargs: Passed through to LIGBaseConsumer.__init__
        """
        # Pull out the command and reply topics from the arguments;
        #    cmd is first, reply is second!
        self.cmdTopic = args[0]
        self.replyTopic = args[1]

        self.brokerQueue = OrderedDict()

        # Init the base class and pass thru the keyword arguments
        super().__init__(**kwargs)

        # Link up the command and reply topics with the class methods
        #   so they can actually be processed and acted upon
        if self.specialXMLMap is None:
            # This means that there was nothing previously specified
            self.specialXMLMap = {self.cmdTopic: self.queueAdd}
        else:
            print(self.specialXMLMap)
            self.specialXMLMap.update({self.cmdTopic: self.queueAdd})
        self.specialXMLTopics = list(self.specialXMLMap.keys())

    # pylint: disable-next=unused-argument
    def queueAdd(self, parsedPacketInfo, db=None):
        """Add a parsed command packet to the broker's command queue.

        NOTE: parsedPacketInfo is really a tuple since it's coming in from
            parserFlatPacket (with returnParsed=True)!   That means we need
            to unpack it:

            parsedPacketInfo == meas, ts, timeprec, fields

        db=None is needed for ligmos LIGBaseConsumer compatibility!!

        Args:
            parsedPacketInfo: The parserFlatPacket return tuple
                (meas, ts, timeprec, fields); only the fields dict is
                used. A packet whose fields dict is empty is skipped
                (nothing is queued). The packet is queued under its
                'cmd_id' (a random UUID is generated when that is
                missing)
            db: Database connection, kept for LIGBaseConsumer
                compatibility. Defaults to None
        """
        # Only the fields dict (index 3) is needed here
        _, _, _, parsedDict = parsedPacketInfo

        if parsedDict != {}:
            # Track the time it was on the queue for later diagnostics.
            #   This will be updated to just the difference/elapsed time
            #   when the action is done and sent back on the reply topic
            parsedDict.update({"timeonqueue": time.time()})
            # This lets us make sure that we remove the right one from
            #   the queue when it's processed
            try:
                cmduuid = parsedDict['cmd_id']
            except KeyError:
                # The cmd producer SHOULD have appended a (UNIQUE!) tag
                #   to the cmd XML before it sent it, but if it wasn't
                #   there, generate a random UUID so it could be tracked
                #   at least part of the way back to the source.
                cmduuid = str(uuid4())

            # Finally put it all on the queue for later consumption
            self.brokerQueue.update({cmduuid: parsedDict})

    def queueEmpty(self):
        """Pop all current entries off the command queue for action elsewhere.

        Returns:
            list: One dict per queued command packet, in queue order;
            each 'timeonqueue' entry is replaced with the seconds the
            entry sat on the queue (rounded to 5 decimals). An empty
            list is returned when the queue was empty.
        """
        # We NEED deepcopy() here to prevent the loop from being
        #   confused by a mutation/addition from the listener
        checkQueue = deepcopy(self.brokerQueue)
        if len(checkQueue.items()) > 0:
            print("%d items in the queue" % len(checkQueue.items()))

        newactions = []

        if checkQueue != {}:
            for uuid in checkQueue:
                # Update the timeonqueue entry to show how long it sat
                action = self.brokerQueue.pop(uuid)
                toq = time.time() - action['timeonqueue']
                action['timeonqueue'] = round(toq, 5)

                # Really just a debug print but it helps here
                print("Removed %s from the queue, ready for action" % (uuid))
                print(action)

                newactions.append(action)

        return newactions
