# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 21 May 2018
#
#  @author: rhamilton

"""ActiveMQ message broker integration utilities.

This module provides a comprehensive interface to Apache ActiveMQ message
brokers using the STOMP protocol. It includes connection management,
topic subscription, message publishing, and connection health monitoring.

Classes:
    amqHelper: Main class for broker connection and message operations

Functions:
    setupAMQBroker: Create and configure a broker connection
    checkSingleConnection: Verify and maintain a single broker connection
    checkConnections: Verify and maintain multiple broker connections
    gatherTopics: Extract topics from configuration objects
    getAllTopics: Collect all topics from a configuration
    checkTopic: Normalize topic strings with proper prefixes
    disconnectAll: Clean shutdown of all broker connections

Example:
    from ligmos.utils.amq import amqHelper
    
    # Connect to broker and subscribe to topics
    broker = amqHelper('localhost', topics=['/topic/mytopic'])
    
    # Publish a message
    broker.publish('/topic/mytopic', 'Hello, World!')
    
    # Clean shutdown
    broker.disconnect()
"""


import secrets

import stomp

from . import classes
from . import amqListeners as amql


class amqHelper():
    """STOMP/ActiveMQ broker connection helper.

    Wraps the stomp.py connection lifecycle for the LIG stack:
    connect/disconnect, and subscribing to a list of topics with a
    listener (defaults to ParrotSubscriber, which prints messages).
    The STOMP protocol version is selected via the protocol argument
    ('stomp10', 'stomp11', or anything else for the latest).
    """

    def __init__(self, default_host, topics=None, user=None, passw=None,
                 port=61613, baseid='ligmos', connect=True, listener=None,
                 protocol=None):
        """Initialize amqHelper with broker connection parameters.
        
        Args:
            default_host: Default broker hostname
            topics: List of topics to subscribe to. Defaults to None
            user: Username for authentication. Defaults to None
            passw: Password for authentication. Defaults to None
            port: Broker port. Defaults to 61613
            baseid: Base identifier for subscriptions. Defaults to 'ligmos'
            connect: Whether to connect immediately. Defaults to True
            listener: Custom listener instance. Defaults to None
            protocol: STOMP protocol version. Defaults to None
        """
        self.host = default_host
        self.port = port
        self.topics = topics
        self.baseid = baseid
        self.user = user
        self.password = passw
        self.protocol = protocol

        # Setting up a default endpoint so we at least always see the
        #   messages on the subscribed topics. If you want a silent
        #   experience, then make one or directly pass in the default
        #   stomp.listener ConnectionListener
        if listener is None:
            listener = amql.ParrotSubscriber()

        if connect is True:
            self.connect(listener=listener)
            if topics is not None:
                # This is the class subscribe method, not the STOMP one
                # NOTE: By leaving topic=None here (the default) the method
                #   just picked up topics from self.topics instead.  That's
                #   confusing but it's vestigial and not super important.
                self.subscribe()
        else:
            self.conn = None

    def connect(self, listener=None, subscribe=True):
        """Establish the STOMP connection to self.host:port.

        Picks the stomp.py Connection class from self.protocol,
        registers the listener (as 'LIGmosSpy'; a warning is printed
        if none is given), and connects. If subscribe is True and
        self.topics is set, the topics are subscribed immediately.
        On any connection failure self.conn is left as None and the
        error is printed.

        Args:
            listener: A stomp ConnectionListener to receive messages.
                Defaults to None
            subscribe: Subscribe to self.topics after connecting.
                Defaults to True
        """
        # TODO:
        #   Put a timer on connection

        try:
            print("Connecting to %s" % (self.host))
            if self.protocol is None:
                self.protocol = 'stompLatest'

            if self.protocol.lower() == 'stomp10':
                self.conn = stomp.Connection10([(self.host, self.port)],
                                               auto_decode=False)
            elif self.protocol.lower() == 'stomp11':
                self.conn = stomp.Connection11([(self.host, self.port)],
                                               auto_decode=False,
                                               heartbeats=(10000, 10000),
                                               heart_beat_receive_scale=3.0)
            else:
                self.conn = stomp.Connection([(self.host, self.port)],
                                             auto_decode=False,
                                             heartbeats=(10000, 10000),
                                             heart_beat_receive_scale=3.0)

            # Note that self.conn is now type stomp.connect.StompConnectionXX
            #   where XX is either 10, 11, or 12 indicating STOMP version
            if listener is not None:
                # NOTE: listener must be a valid ConnectionListener type!!
                self.conn.set_listener('LIGmosSpy', listener)
            else:
                print("WARNING! No listener defined! Nothing will occur!")

            # For STOMP.py versions >= 4.1.20, .start() does nothing and
            #   actually won't even exist so it'll throw AttributeError.
            #   That's totally cool so just ignore it.
            # Old brokers might fall back to StompConnection10, which requires
            #   the start() method to actually be used before connect().
            #   The ancient broker for Solaris running for NASA42 is an
            #   example of this so I need this here still.
            try:
                self.conn.start()
            except AttributeError:
                pass

            self.conn.connect()
            print("Connection established. Hooray!")

            if subscribe is True:
                if self.topics is not None:
                    print("Subscribing to:")
                    print(self.topics)
                    self.subscribe(topic=self.topics)
        except stomp.exception.NotConnectedException:
            self.conn = None
            print("STOMP.py not connected!")
        except stomp.exception.ConnectFailedException:
            self.conn = None
            print("STOMP.py connection failed!")
        except stomp.exception.StompException as err:
            self.conn = None
            print("STOMP.py exception!")
            print(str(type(err)))

    def disconnect(self):
        """Disconnect from the ActiveMQ broker.
        
        Closes the active STOMP connection if one exists.
        """
        if self.conn is not None:
            self.conn.disconnect()
            print("Disconnected from %s" % (self.host))

    def subscribe(self, topic=None):
        """Subscribe to ActiveMQ topics.
        
        Subscribes to a single topic or to all topics configured in
        self.topics. Uses the STOMP protocol's native subscribe method
        with automatically generated subscription IDs.
        
        Note:
            This is the amqHelper class method, not the STOMP library method.
            If topic is provided, subscribes only to that topic. Otherwise
            subscribes to topics in self.topics. Does not do both simultaneously.
        
        Args:
            topic: Single topic string to subscribe to, or None to use
                self.topics. Defaults to None
        """
        if topic is not None:
            sub = topic
        else:
            sub = self.topics

        if self.conn is not None:
            if isinstance(sub, str):
                tid = "%s_%s" % (self.baseid, secrets.token_hex(nbytes=8))
                # checkTopic() leaves already-prefixed destinations alone
                tstr = checkTopic(sub)
                # NOTE this is the STOMP.py subscribe call here.  stomp10
                #   still lingers, and id is a keyword param so do it
                if self.protocol == 'stomp10':
                    self.conn.subscribe(tstr, id=tid)
                else:
                    self.conn.subscribe(tstr, tid)
            elif isinstance(sub, list):
                for activeTopic in sub:
                    print("Subscribing to %s" % (activeTopic))
                    tid = "%s_%s" % (self.baseid, secrets.token_hex(nbytes=8))
                    tstr = checkTopic(activeTopic)
                    if self.protocol == 'stomp10':
                        self.conn.subscribe(tstr, id=tid)
                    else:
                        self.conn.subscribe(tstr, tid)

    def publish(self, dest, message, mtype='text', replyto=None, debug=True):
        """Publish a message to an ActiveMQ topic.
        
        Sends a message to the specified destination topic with optional
        reply-to addressing. The message type header is set according to
        the mtype parameter.
        
        Args:
            dest: Destination topic name (will be prefixed with /topic/ if needed)
            message: Message body to send
            mtype: Message type for 'amq-msg-type' header. Defaults to 'text'
            replyto: Optional reply-to topic for responses. Defaults to None
            debug: Whether to print message details after sending. Defaults to True
        """

        topic = checkTopic(dest)

        if self.conn is not None:
            if replyto is None:
                self.conn.send(destination=topic, body=message,
                               headers={'amq-msg-type': mtype})
            else:
                replyto = checkTopic(replyto)
                self.conn.send(destination=topic, body=message,
                               headers={'amq-msg-type': mtype,
                                        'reply-to': replyto})
            # Only claim success if there was a connection to send over
            info = "\nMessage sent to {} on topic {}:\n{}\n"
            if debug is True:
                print(info.format(self.host, topic, message))


def setupAMQBroker(cblk, topics, baseid='ligmos', listener=None):
    """Set up an ActiveMQ broker connection.
    
    Creates and configures an amqHelper instance for connecting to an
    ActiveMQ broker, handling protocol version detection and listener setup.
    
    Args:
        cblk: Configuration block with broker connection details
        topics: List of topics to subscribe to
        baseid: Base identifier for subscriptions. Defaults to 'ligmos'
        listener: Custom listener instance. Defaults to None
    
    Returns:
        tuple: (amqHelper, listener) -- the configured connection
        helper and the listener instance actually registered (the
        default ParrotSubscriber when listener is None)
    """
    # ActiveMQ connection checker
    conn = None

    # Register the listener class for this connection.
    #   This will be the thing that parses packets depending
    #   on their topic name and does the hard stuff!
    # If you don't specify one, the default (print-only) one will be used.
    if listener is None:
        listener = amql.ParrotSubscriber()

    # Check to see if we have any specific ActiveMQ version hints
    #   NOTE: I forgot I did this, but it's handled better by the
    #         'protocol' config option added to the baseTarget class
    btype = cblk.type
    if cblk.protocol is None:
        # Check for this old hint
        bver = btype.strip().split("_")
        if len(bver) > 1:
            try:
                bver = int(bver[-1])
                if bver == 10:
                    bver = 'stomp10'
                elif bver == 11:
                    bver = 'stomp11'
                else:
                    print("Unknown version! %d" % (bver))
                    bver = None
            except ValueError:
                print("Unknown ActiveMQ/STOMP version hint!")
                print("%s" % (btype))
        else:
            bver = None
    else:
        # Assume whatever was in the common block was what we wanted
        #   This should all be cleaned up, someday...
        bver = cblk.protocol

    # Establish connections and subscriptions w/our helper
    # TODO: Figure out how to fold in broker passwords
    print("Connecting to %s" % (cblk.host))
    conn = amqHelper(cblk.host,
                     topics=topics,
                     user=cblk.user,
                     passw=cblk.password,
                     port=cblk.port,
                     baseid=baseid,
                     connect=False,
                     listener=listener,
                     protocol=bver)

    return conn, listener


def checkSingleConnection(broker, subscribe=True):
    """Check and maintain a single ActiveMQ broker connection.
    
    Monitors the health of an ActiveMQ connection and attempts automatic
    reconnection if the connection is lost or the heartbeat fails. Typically
    used within monitoring loops to ensure continuous broker connectivity.
    
    Args:
        broker: List containing [amqHelper instance, listener instance]
        subscribe: Whether to resubscribe to topics on reconnection.
            Defaults to True
    
    Returns:
        list: Updated broker list with reconnected amqHelper if needed
    
    Example:
        broker = [conn, listener]
        broker = checkSingleConnection(broker)
    """
    connChecking = broker[0]
    thisListener = broker[1]

    if connChecking.conn is None:
        print("No connection at all! Retrying...")
        # The topics were already stuffed into the connChecking object,
        #   but it's nice to remember that we're subscribing to them
        connChecking.connect(listener=thisListener, subscribe=subscribe)
    elif connChecking.conn.transport.connected is False:
        print("Connection died! Reestablishing...")
        connChecking.connect(listener=thisListener, subscribe=subscribe)
    else:
        print("Connection still valid")

    # Make sure we save any connection changes and give it back
    broker = [connChecking, thisListener]

    return broker


def checkConnections(amqbrokers, quiet=True, subscribe=True):
    """Check and maintain multiple ActiveMQ broker connections.
    
    Iterates through a dictionary of ActiveMQ broker connections and checks
    their health. Attempts automatic reconnection for any failed connections.
    Designed for use in monitoring loops with multiple broker connections.
    
    Args:
        amqbrokers: Dictionary mapping broker names to lists of
            [amqHelper instance, listener instance]
        quiet: Suppress the 'Connection still valid' status message
            if True (reconnection messages are always printed).
            Defaults to True
        subscribe: Whether to resubscribe to topics on reconnection.
            Defaults to True
    
    Returns:
        dict: Updated amqbrokers dictionary with reconnected instances
    
    Example:
        amqbrokers = {'broker1': [conn1, listener1], 'broker2': [conn2, listener2]}
        amqbrokers = checkConnections(amqbrokers)
    """
    for bconn in amqbrokers:
        # amqbrokers is a dict with values that are lists of
        #   [amqHelper instance, listener instance]
        connChecking = amqbrokers[bconn][0]
        thisListener = amqbrokers[bconn][1]
        if connChecking.conn is None:
            print("No connection at all! Retrying...")
            # The topics were already stuffed into the connChecking object,
            #   but it's nice to remember that we're subscribing to them
            connChecking.connect(listener=thisListener, subscribe=subscribe)
        elif connChecking.conn.transport.connected is False:
            print("Connection died! Reestablishing...")
            connChecking.connect(listener=thisListener, subscribe=subscribe)
        else:
            if quiet is False:
                print("Connection still valid")

        # Make sure we save any connection changes and give it back
        amqbrokers[bconn] = [connChecking, thisListener]

    return amqbrokers


def gatherTopics(iobj, queuerole=None):
    """Extract ActiveMQ topics from a configuration object.
    
    Determines which topics to subscribe to based on the type of
    configuration object provided. Different target types store
    topic information in different attributes, and this function
    handles the extraction logic for each type.
    
    Args:
        iobj: Configuration object (brokerCommandingTarget,
            instrumentDeviceTarget, sneakyTarget, or snoopTarget)
        queuerole: For brokerCommandingTarget, specifies 'client'
            (replytopic) or 'server' (cmdtopic). Defaults to None; if
            omitted for a brokerCommandingTarget, an error is printed
            and no topics are contributed for that object
    
    Returns:
        list: De-duplicated list of topic strings to subscribe to
    """
    topics = []
    if isinstance(iobj, classes.brokerCommandingTarget):
        # This is optional so check first. We don't actually need
        #   iobj.cmdtopic since it's a producer topic, and is where the
        #   commands will be coming in from.
        if queuerole is None:
            print("ERROR! Must supply a queue role (server or client)")
        else:
            if queuerole.lower() == 'client':
                if iobj.replytopic is not None:
                    topics.append(iobj.replytopic)
            elif queuerole.lower() == 'server':
                if iobj.cmdtopic is not None:
                    topics.append(iobj.cmdtopic)

    elif isinstance(iobj, classes.instrumentDeviceTarget):
        # This is optional so check first.
        if iobj.devbrokerreply is not None:
            topics.append(iobj.devbrokerreply)
    elif isinstance(iobj, classes.sneakyTarget):
        topics.append(iobj.pubtopic)
    elif isinstance(iobj, classes.snoopTarget):
        eachesTopics = iobj.topics
        # Attempt to deal with single vs. multi-topic possibilities
        if isinstance(eachesTopics, list):
            topics += eachesTopics
        elif isinstance(eachesTopics, str):
            topics.append(eachesTopics)

    # A final downselect to make sure we don't have any duplicates
    topics = list(set(topics))

    return topics


def getAllTopics(config, comm, queuerole=None):
    """Collect all ActiveMQ topics from a configuration.
    
    Scans through a parsed configuration and extracts all ActiveMQ
    broker topics, organizing them by broker tag. This consolidated
    view simplifies connection management and subscription logic for
    multi-broker setups.
    
    Args:
        config: Parsed configuration object containing target definitions
        comm: Common configuration block with broker definitions
        queuerole: Queue role for brokerCommandingTarget objects.
            Defaults to None
    
    Returns:
        dict: Dictionary mapping broker tags to lists of unique topics
    
    Example:
        topics = getAllTopics(config, comm)
        # Returns: {'broker1': ['/topic/topic1', '/topic/topic2'], ...}
    """
    amqtopics = {}
    alltopics = []

    for sect in config:
        csObj = config[sect]
        try:
            brokerTag = csObj.broker
            brokertype = comm[brokerTag].type
        except AttributeError:
            # If we end up in here, that means that it wasn't actually
            #   a broker section so just skip it
            brokerTag = ''
            brokertype = ''

        if brokertype.lower().startswith('activemq'):
            # Gather up broker stuff
            try:
                # First see if we have anything previously gathered, to make
                #   sure we don't accidentally clobber anything
                alltopics = amqtopics[brokerTag]
            except KeyError:
                alltopics = []

            # Get the topics; it's guaranteed to be a list
            thesetopics = gatherTopics(csObj, queuerole=queuerole)
            alltopics += thesetopics

            # list(set()) to quickly take care of any dupes
            amqtopics.update({brokerTag: list(set(alltopics))})

    # Now we need to check for any queue topics, and grab those
    for sect in comm:
        csObj = comm[sect]
        try:
            brokerTag = csObj.broker
            commtype = csObj.type
        except AttributeError:
            # If we end up in here, it wasn't a broker section so skip it
            brokerTag = ''
            commtype = ''

        if commtype.lower() == 'queue':
            # Start from this broker's already-gathered topics (if any)
            #   so queue topics merge in instead of clobbering, or
            #   leaking in topics from whichever section ran last
            try:
                alltopics = amqtopics[brokerTag]
            except KeyError:
                alltopics = []

            thesetopics = gatherTopics(csObj, queuerole=queuerole)
            alltopics += thesetopics

            # list(set()) to quickly take care of any dupes
            amqtopics.update({brokerTag: list(set(alltopics))})

    return amqtopics


def checkTopic(tpc):
    """Ensure topic string has proper ActiveMQ prefix.
    
    Validates and normalizes ActiveMQ topic strings by ensuring they
    start with the required '/topic/' or '/queue/' prefix. If neither
    prefix is present, adds '/topic/' by default.
    
    Args:
        tpc: Topic string to validate and normalize
    
    Returns:
        str: Topic string with appropriate prefix
    
    Example:
        >>> checkTopic('mytopic')
        '/topic/mytopic'
        >>> checkTopic('/queue/myqueue')
        '/queue/myqueue'
    """
    if not (tpc.lower().startswith('/topic/') or
            tpc.lower().startswith('/queue/')):
        # If it's not already a topic or a queue, assume that it's at least
        #   a topic so it won't get silently ignored. Not the best, but
        #   not bad of a start at least.
        topic = '/topic/' + tpc
    else:
        # Otherwise assume that it's ok as-is
        topic = tpc

    return topic


def disconnectAll(amqbrokers):
    """Disconnect from all ActiveMQ brokers.
    
    Gracefully disconnects from all brokers in the provided dictionary.
    Useful for cleanup during application shutdown or error recovery.
    
    Args:
        amqbrokers: Dictionary mapping broker names to lists of
            [amqHelper instance, listener instance]
    
    Example:
        disconnectAll(amqbrokers)  # Clean shutdown
    """
    for bconn in amqbrokers:
        # amqbrokers is a dict with values that are lists of
        #   [amqHelper instance, listener instance]
        connChecking = amqbrokers[bconn][0]
        connChecking.disconnect()
