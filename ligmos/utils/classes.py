# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 7 Jun 2019
#
#  @author: rhamilton

"""Target classes for configuration objects.

This module contains class definitions for various target types used
throughout ligmos for configuration parsing and object instantiation.

Classes:
    baseTarget: Base class for all target types
    snoopTarget: Target for AMQ snooping
    dataTarget: Target for data movement
    hostTarget: Target for host monitoring
    brokerCommandingTarget: Target for broker commands
    instrumentDeviceTarget: Target for instrument devices
    sneakyTarget: Target for simple publishers
    Webcam: Target for webcam capture
    databaseQuery: Database query configuration
    snmpTarget: SNMP monitoring target
    onlineTarget: Online service target
"""



class onlineTarget:
    """Class to contain the info needed to push data to an online service.

    Class to contain the info needed to push data/info to an online
    service through some sort of API (like WeatherUnderground).

    Attributes:
        type: Target type identifier
        apiloc: API location
        id: Target ID
        key: API key
        apikey: Alternative API key
    """
    def __init__(self):
        """Initialize an onlineTarget instance with default values."""
        self.type = None
        self.apiloc = None
        self.id = None
        self.key = None
        self.apikey = None


class snmpTarget:
    """SNMP monitoring target configuration.

    Attributes:
        host: Target hostname
        database: Database name
        databasetable: Database table
        devicetype: Device type identifier
        miblocation: MIB location
        snmpversion: SNMP version (default: 1)
        snmpport: SNMP port (default: 161)
        snmpcommunity: SNMP community string (default: 'public')
        snmpendpoints: List of SNMP endpoints
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize an snmpTarget instance with default values."""
        self.host = None
        self.database = None
        self.databasetable = None
        self.devicetype = None
        self.miblocation = None
        self.snmpversion = 1
        self.snmpport = 161
        self.snmpcommunity = 'public'
        self.snmpendpoints = []
        self.enabled = False


class brokerCommandingTarget:
    """Target for broker commanding operations.

    Subclasses nothing!

    Attributes:
        type: Target type
        broker: Broker identifier
        cmdtopic: Command topic
        replytopic: Reply topic
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize a brokerCommandingTarget instance with default values."""
        self.type = None
        self.broker = None
        self.cmdtopic = None
        self.replytopic = None
        self.enabled = False


class instrumentDeviceTarget:
    """Target for instrument device configuration.

    Standalone!

    Attributes:
        instrument: Instrument name
        extratag: Extra tag identifier
        broker: Broker identifier
        brokertopic: Broker topic
        database: Database name
        tablename: Table name
        devhost: Device host
        devport: Device port
        devtype: Device type
        devbrokercmd: Device broker command
        devbrokerreply: Device broker reply
        queryinterval: Query interval
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize an instrumentDeviceTarget instance with default values."""
        self.instrument = None
        self.extratag = None
        self.broker = None
        self.brokertopic = None
        self.database = None
        self.tablename = None
        self.devhost = None
        self.devport = None
        self.devtype = None
        self.devbrokercmd = None
        self.devbrokerreply = None
        self.queryinterval = None
        self.enabled = False


class Webcam:
    """Class to contain webcam connection information.

    Attributes:
        name: Webcam name
        type: Webcam type
        url: Webcam URL
        fmas: FMAS identifier
        auth: Authentication info
        odir: Output directory
        oname: Output name
        thumbsize: Thumbnail size tuple
        user: Username
        password: Password
        extracopy: Extra copy location
        extracopy_prefix: Extra copy prefix
        archive: Whether to archive
        archiveDays: Archive retention days
        site: Site identifier
        sitename: Site name
        sunvalid: Sun validity threshold
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize a Webcam instance with default values."""
        self.name = None
        self.type = None
        self.url = None
        self.fmas = None
        self.auth = None
        self.odir = None
        self.oname = None
        self.thumbsize = (400, 200)
        self.user = None
        self.password = None
        self.extracopy = None
        self.extracopy_prefix = None
        self.archive = True
        self.archiveDays = 7
        self.site = None
        self.sitename = None
        self.sunvalid = -20.0
        self.enabled = False


class sneakyTarget:
    """Target for simple publishing operations.

    Subclasses ... nothing! Mostly a standalone affair.

    Attributes:
        name: Target name
        broker: Broker identifier
        pubtopic: Publication topic
        devicetype: Device type
        resourcemethod: Resource method
        resourcelocation: Resource location
        resourceport: Resource port
        onlinepush: Online push target
        user: Username
        password: Password
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize a sneakyTarget instance with default values."""
        self.name = None
        self.broker = None
        self.pubtopic = None
        self.devicetype = None
        self.resourcemethod = None
        self.resourcelocation = None
        self.resourceport = None
        self.onlinepush = None
        self.user = None
        self.password = None
        self.enabled = False


class databaseQuery:
    """Database query configuration.

    Subclasses...nothing! It's mostly standalone, though it's intended that
    an instance describing the database connection gets shoved into
    self.connection after this is created.

    This isn't intended to be for writing to a database.

    Attributes:
        database: Database connection
        tablename: Table name
        metricname: Metric name
        fields: List of fields
        fieldlabels: Field labels
        tagnames: Tag names
        tagvals: Tag values
        rangehours: Query time range in hours
    """
    def __init__(self):
        """Initialize a databaseQuery instance with default values."""
        self.database = None
        self.tablename = None
        self.metricname = None
        self.fields = None
        self.fieldlabels = None
        self.tagnames = None
        self.tagvals = None
        self.rangehours = 24


class baseTarget:
    """Base class for all target configuration objects.

    Empty class that gets inherited by basically everything since it contains
    most/all the usual stuff you'd need to connect to a ... thing.

    Attributes:
        name: Human-readable name
        host: Hostname or IP address
        port: Port number (default: 22)
        type: Target type identifier
        user: Username for authentication
        protocol: Communication protocol
        password: Password for authentication
        enabled: Whether target is enabled
    """
    def __init__(self):
        """Initialize a baseTarget instance with default values."""
        self.name = None
        self.host = None
        self.port = 22
        self.type = None
        self.user = None
        self.protocol = None
        self.password = None
        self.enabled = False


class snoopTarget(baseTarget):
    """Target for AMQ snooping operations.

    Subclasses baseTarget class.

    Attributes:
        broker: Broker identifier
        topics: List of topics to snoop
        database: Database name
        tablename: Table name
        listenertype: Listener type
    """
    def __init__(self):
        """Initialize a snoopTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.broker = None
        self.topics = None
        self.database = None
        self.tablename = None
        self.listenertype = None


class dataTarget(baseTarget):
    """Target for data movement operations.

    Subclasses baseTarget class.

    Primarily for Wadsworth the DataServant, who buttles data.

    Attributes:
        srcdir: Source directory
        dirmask: Directory mask
        filemask: File mask
        destdir: Destination directory
        engEnabled: Engineering data enabled flag
        running: Whether currently running
        timeout: Timeout value
    """
    def __init__(self):
        """Initialize a dataTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.srcdir = None
        self.dirmask = None
        self.filemask = None
        self.destdir = None
        self.engEnabled = False

        # These are updated/used elsewhere functionally
        self.running = False
        self.timeout = 60


class hostTarget(baseTarget):
    """Target for host machine monitoring.

    Subclasses baseTarget class.

    Primarily for Alfred the DataServant, who looks after instrument
    host machines.

    Note:
        The inherited ``type`` attribute is deleted in ``__init__``,
        so a hostTarget is not usable for the connAMQ/connIDB
        connection setup (which read ``cobj.type``).

    Attributes:
        srcdir: Directory in which to measure free space
        procmon: Process to monitor
        database: Database name
        tablename: Table name
    """
    def __init__(self):
        """Initialize a hostTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.srcdir = None
        self.procmon = None
        self.database = None
        self.tablename = None

        # Is this legit? Should one delete attributes inherited from a base
        #   that you actually don't really need?  Who knows!
        delattr(self, 'type')
        #delattr(self, 'name')
