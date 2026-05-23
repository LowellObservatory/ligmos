# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on 7 Jun 2019
#
# @author: rhamilton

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

from __future__ import annotations

from typing import Any, List, Optional, Tuple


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

    def __init__(self) -> None:
        """Initialize an onlineTarget instance with default values."""
        self.type: Optional[str] = None
        self.apiloc: Optional[str] = None
        self.id: Optional[str] = None
        self.key: Optional[str] = None
        self.apikey: Optional[str] = None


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

    def __init__(self) -> None:
        """Initialize an snmpTarget instance with default values."""
        self.host: Optional[str] = None
        self.database: Optional[str] = None
        self.databasetable: Optional[str] = None
        self.devicetype: Optional[str] = None
        self.miblocation: Optional[str] = None
        self.snmpversion: int = 1
        self.snmpport: int = 161
        self.snmpcommunity: str = 'public'
        self.snmpendpoints: List[Any] = []
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize a brokerCommandingTarget instance with default values."""
        self.type: Optional[str] = None
        self.broker: Optional[str] = None
        self.cmdtopic: Optional[str] = None
        self.replytopic: Optional[str] = None
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize an instrumentDeviceTarget instance with default values."""
        self.instrument: Optional[str] = None
        self.extratag: Optional[str] = None
        self.broker: Optional[str] = None
        self.brokertopic: Optional[str] = None
        self.database: Optional[str] = None
        self.tablename: Optional[str] = None
        self.devhost: Optional[str] = None
        self.devport: Optional[int] = None
        self.devtype: Optional[str] = None
        self.devbrokercmd: Optional[str] = None
        self.devbrokerreply: Optional[str] = None
        self.queryinterval: Optional[int] = None
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize a Webcam instance with default values."""
        self.name: Optional[str] = None
        self.type: Optional[str] = None
        self.url: Optional[str] = None
        self.fmas: Optional[str] = None
        self.auth: Optional[str] = None
        self.odir: Optional[str] = None
        self.oname: Optional[str] = None
        self.thumbsize: Tuple[int, int] = (400, 200)
        self.user: Optional[str] = None
        self.password: Optional[str] = None
        self.extracopy: Optional[str] = None
        self.extracopy_prefix: Optional[str] = None
        self.archive: bool = True
        self.archiveDays: int = 7
        self.site: Optional[str] = None
        self.sitename: Optional[str] = None
        self.sunvalid: float = -20.0
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize a sneakyTarget instance with default values."""
        self.name: Optional[str] = None
        self.broker: Optional[str] = None
        self.pubtopic: Optional[str] = None
        self.devicetype: Optional[str] = None
        self.resourcemethod: Optional[str] = None
        self.resourcelocation: Optional[str] = None
        self.resourceport: Optional[int] = None
        self.onlinepush: Optional[Any] = None
        self.user: Optional[str] = None
        self.password: Optional[str] = None
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize a databaseQuery instance with default values."""
        self.database: Optional[Any] = None
        self.tablename: Optional[str] = None
        self.metricname: Optional[str] = None
        self.fields: Optional[Any] = None
        self.fieldlabels: Optional[Any] = None
        self.tagnames: Optional[Any] = None
        self.tagvals: Optional[Any] = None
        self.rangehours: int = 24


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

    def __init__(self) -> None:
        """Initialize a baseTarget instance with default values."""
        self.name: Optional[str] = None
        self.host: Optional[str] = None
        self.port: int = 22
        self.type: Optional[str] = None
        self.user: Optional[str] = None
        self.protocol: Optional[str] = None
        self.password: Optional[str] = None
        self.enabled: bool = False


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

    def __init__(self) -> None:
        """Initialize a snoopTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.broker: Optional[str] = None
        self.topics: Optional[Any] = None
        self.database: Optional[str] = None
        self.tablename: Optional[str] = None
        self.listenertype: Optional[str] = None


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

    def __init__(self) -> None:
        """Initialize a dataTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.srcdir: Optional[str] = None
        self.dirmask: Optional[str] = None
        self.filemask: Optional[str] = None
        self.destdir: Optional[str] = None
        self.engEnabled: bool = False

        # These are updated/used elsewhere functionally
        self.running: bool = False
        self.timeout: int = 60


class hostTarget(baseTarget):
    """Target for host machine monitoring.

    Subclasses baseTarget class.

    Primarily for Alfred the DataServant, who looks after instrument
    host machines.

    Attributes:
        srcdir: Directory in which to measure free space
        procmon: Process to monitor
        database: Database name
        tablename: Table name
    """

    def __init__(self) -> None:
        """Initialize a hostTarget instance, inheriting from baseTarget."""
        # Gather up the properties from the base class
        super().__init__()

        self.srcdir: Optional[str] = None
        self.procmon: Optional[str] = None
        self.database: Optional[str] = None
        self.tablename: Optional[str] = None

        # Is this legit? Should one delete attributes inherited from a base
        # that you actually don't really need? Who knows!
        delattr(self, 'type')
        # delattr(self, 'name')
