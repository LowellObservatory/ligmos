# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 24 Jun 2019
#
#  @author: rhamilton

"""Connection setup utilities.

This module provides functions for setting up various types
of connections (AMQ, InfluxDB).

Functions:
    connAMQ_simple: Simple AMQ connection
    connAMQ: Full AMQ connection setup
    connIDB_simple: Simple InfluxDB connection
    connIDB: Full InfluxDB connection setup
"""


from ..utils import amq
from ..utils import database


def connAMQ_simple(comm, topics, listener=None):
    """Set up a single AMQ broker connection.

    Set up the actual connections, which we'll then give back to the
    actual objects for them to do stuff with afterwards.

    Args:
        comm: A single baseTarget-like connection object
        topics: Topic(s) to subscribe the listener to
        listener: Optional pre-made listener to register. Defaults
            to None

    Returns:
        list: [connection, listener] when comm.type starts with
        'activemq'; None for any other type.
    """
    # Now check the properties of this object to see if it's something we
    #   actually regconize and then connect to
    if comm.type.lower().startswith('activemq'):
        # We get brokerlistener back as a return just in case it was
        #   None initially, in which case amq.setupBroker would give one
        conn, amqlistener = amq.setupAMQBroker(comm, topics, listener=listener)

        # Store this so we can check/use it later
        bkr = [conn, amqlistener]
    else:
        # No other types are defined yet
        bkr = None

    return bkr


def connAMQ(comm, amqtopics, baseid='ligmos', amqlistener=None):
    """Set up AMQ broker connections for every comm section.

    Set up the actual connections, which we'll then give back to the
    actual objects for them to do stuff with afterwards.

    Assumes that you're subscribing to many topics specified in
    different configuration sections in comm; if that's not the case, use
    connAMQ_simple() instead!

    Args:
        comm: Dict of baseTarget-like connection objects (one per
            configuration section)
        amqtopics: Dict mapping each comm section to its topic(s)
        baseid: Base identifier passed to the broker setup. Defaults
            to 'ligmos'
        amqlistener: Optional pre-made listener to register with each
            broker. Defaults to None

    Returns:
        dict: section title -> [connection, listener] for every
        section whose type starts with 'activemq' (other sections
        are skipped).
    """
    amqbrokers = {}

    for commsection in comm:
        # Rename for easier access/passing
        cobj = comm[commsection]

        # Now check the properties of this object to see if it's something we
        #   actually regconize and then connect to
        if cobj.type.lower().startswith('activemq'):
            # We get brokerlistener back as a return just in case it was
            #   None initially, in which case amq.setupBroker would give one
            conn, amqlistener = amq.setupAMQBroker(cobj,
                                                   amqtopics[commsection],
                                                   baseid=baseid,
                                                   listener=amqlistener)

            # Store this so we can check/use it later
            brokerbits = [conn, amqlistener]
            amqbrokers.update({commsection: brokerbits})
        else:
            # No other types are defined yet
            pass

    return amqbrokers


def connIDB_simple(cobj):
    """Set up a single InfluxDB connection (and briefly verify it).

    When cobj.type is 'influxdb', creates an influxobj from its
    connection properties, connects briefly to verify everything
    works, and disconnects again.

    Args:
        cobj: A single baseTarget-like database connection object

    Returns:
        The disconnected influxobj, or None when cobj.type is not
        'influxdb'.
    """
    idb = None
    # Now check the properties of this object to see if it's something we
    #   actually regconize and then connect to
    if cobj.type.lower() == 'influxdb':
        # Create an influxdb object that can be spread around to
        #   connect and commit packets when they're created.
        #   Leave it disconnected initially.
        # Check to see if we've stuffed in a table name to use
        if hasattr(cobj, 'tablename') is True:
            tbl = cobj.tablename
        else:
            tbl = None

        idb = database.influxobj(host=cobj.host,
                                    port=cobj.port,
                                    user=cobj.user,
                                    tablename=tbl,
                                    pw=cobj.password,
                                    connect=False)

        # Connect briefly to check/verify everything is working
        idb.connect()
        idb.disconnect()

    return idb


def connIDB(comm):
    """Set up InfluxDB connections for every comm section.

    Set up the actual connections, which we'll then give back to the
    actual objects for them to do stuff with afterwards.

    Each section whose type is 'influxdb' gets an influxobj created
    from its connection properties, connected briefly to verify,
    then disconnected again.

    Args:
        comm: Dict of baseTarget-like database connection objects
            (one per configuration section)

    Returns:
        dict: section title -> disconnected influxobj for every
        'influxdb' section (other sections are skipped).
    """
    influxdatabases = {}

    for commsection in comm:
        # Rename for easier access/passing
        cobj = comm[commsection]

        # Now check the properties of this object to see if it's something we
        #   actually regconize and then connect to
        if cobj.type.lower() == 'influxdb':
            # Create an influxdb object that can be spread around to
            #   connect and commit packets when they're created.
            #   Leave it disconnected initially.
            # Check to see if we've stuffed in a table name to use
            if hasattr(cobj, 'tablename') is True:
                tbl = cobj.tablename
            else:
                tbl = None

            idb = database.influxobj(host=cobj.host,
                                     port=cobj.port,
                                     user=cobj.user,
                                     tablename=tbl,
                                     pw=cobj.password,
                                     connect=False)

            # Connect briefly to check/verify everything is working
            idb.connect()
            idb.disconnect()

            # Store this so we can check/use it later
            influxdatabases.update({commsection: idb})
        else:
            # No other types are defined yet
            pass

    return influxdatabases
