# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on Thu Feb 22 20:05:07 2018
#
# @author: rhamilton

"""InfluxDB database utilities for time-series data storage.

This module provides classes and functions for interacting with InfluxDB
time-series databases, including writing data points, querying results,
and managing database connections.

Classes:
    influx2obj: Legacy InfluxDB connection wrapper
    influxobj: InfluxDB database access object

Functions:
    queryConstructor: Construct InfluxDB query from databaseQuery object
    getResultsDataFrame: Execute query and return pandas DataFrame
"""

from __future__ import annotations

import json
import datetime as dt
from typing import Any, Dict, List, Optional

import pytz
import numpy as np
import pandas as pd

from requests.exceptions import ConnectionError as RCE

# Import the influxdb library
try:
    import influxdb
    from influxdb import InfluxDBClient
    from influxdb import DataFrameClient
    from influxdb.exceptions import InfluxDBClientError
except (ImportError, ModuleNotFoundError) as err:
    influxdb = None

from . import alarms
from . import classes as db_classes


class influx2obj:
    """Legacy InfluxDB connection wrapper.

    Deprecated: Use influxobj instead. This class is maintained for
    backward compatibility.

    Args:
        tablename: Database table name. Defaults to None
        connect: Auto-connect on init. Defaults to True
        host: Database host. Defaults to 'localhost'
        port: Database port. Defaults to 8086
        user: Database username. Defaults to 'marty'
        pw: Database password. Defaults to 'mcfly'
    """

    def __init__(self, tablename: Optional[str] = None,
                 connect: bool = True, host: str = 'localhost',
                 port: int = 8086, user: str = 'marty',
                 pw: str = 'mcfly') -> None:
        """Initialize legacy InfluxDB wrapper.

        Args:
            tablename: Database table name. Defaults to None
            connect: Auto-connect on init. Defaults to True
            host: Database host. Defaults to 'localhost'
            port: Database port. Defaults to 8086
            user: Database username. Defaults to 'marty'
            pw: Database password. Defaults to 'mcfly'
        """
        self.host = host
        self.port = port
        self.username = user
        self.password = pw
        self.tablename = tablename


class influxobj:
    """InfluxDB database access object.

    Creates an InfluxDB database access object, specific to a database name.
    Handles connection management, writing data points, and query execution.

    Args:
        tablename: Database/table name. Defaults to None
        connect: Auto-connect on initialization. Defaults to True
        host: Database hostname. Defaults to 'localhost'
        port: Database port. Defaults to 8086
        user: Database username. Defaults to 'marty'
        pw: Database password. Defaults to 'mcfly'

    Attributes:
        host: Database hostname
        port: Database port number
        username: Database username
        password: Database password
        tablename: Current database/table name
        client: InfluxDBClient connection object
    """

    def __init__(self, tablename: Optional[str] = None,
                 connect: bool = True, host: str = 'localhost',
                 port: int = 8086, user: str = 'marty',
                 pw: str = 'mcfly') -> None:
        """Initialize InfluxDB connection object.

        Args:
            tablename: Database/table name. Defaults to None
            connect: Auto-connect on initialization. Defaults to True
            host: Database hostname. Defaults to 'localhost'
            port: Database port. Defaults to 8086
            user: Database username. Defaults to 'marty'
            pw: Database password. Defaults to 'mcfly'
        """
        self.host = host
        self.port = port
        self.username = user
        self.password = pw
        self.tablename = tablename

        # Reminder; influxdb is the actual import, this makes sure it worked
        if connect is True and influxdb is not None:
            self.openDB()
        else:
            self.client = None

    def openDB(self) -> None:
        """Open database connection.

        Establishes connection to InfluxDB using stored credentials.
        Sets self.client to None if connection fails.

        Note:
            Catches exceptions but prints errors rather than raising them.
            Check self.client after calling to verify connection success.
        """
        if influxdb is not None:
            try:
                self.client = InfluxDBClient(
                    self.host, self.port,
                    username=self.username,
                    password=self.password,
                    database=self.tablename,
                    timeout=5.
                )
            except Exception as err:
                # TODO: Catch the right exceptions here. Probably timeout
                # and one other (OSError?)
                self.client = None
                print("Could not open database %s:\n%s" %
                      (self.tablename, str(err)))
        else:
            print("InfluxDB-python not found or server not running!")

    def writeToDB(self, vals: List[Dict[str, Any]],
                  table: Optional[str] = None,
                  timeprec: str = 's',
                  debug: bool = False) -> bool:
        """Write data points to InfluxDB.

        Given an opened InfluxDBClient, write stuff to the given dbname.

        Note:
            BUG: InfluxDB errors are getting returned, not caught.
            e.g. 400: {"error":"field type conflict: input field \"ping\" on
            measurement \"PingResults\" is type integer, already exists as
            type float"}

        Args:
            vals: List of data points to write
            table: Target table name. Defaults to None (uses instance tablename)
            timeprec: Time precision string. Defaults to 's'
            debug: Enable debug output. Defaults to False

        Returns:
            bool: True if write successful, False otherwise
        """
        # Make sure we're actually connected first
        if self.client is not None:
            res = False
            try:
                # influxPostTimeout = alarms.alarming()
                # influxPostTimeout.setAlarm(timeout=10)
                if debug is True:
                    print("Trying to write_points...")

                try:
                    if table is None:
                        res = self.client.write_points(
                            vals, time_precision=timeprec)
                    else:
                        res = self.client.write_points(
                            vals, database=table, time_precision=timeprec)

                    # Clear the alarm if we made it through this far
                    # print("Success!")
                    # influxPostTimeout.clearAlarm()
                except InfluxDBClientError as err:
                    if err.code == 403:
                        print("Authentication error! %s" % (err.content))
                        # Clear the client to make other stuff break
                        self.client = None
                        res = False
                    if err.code == 400:
                        # This usually means a database table wasn't specified
                        # or there was a type mismatch. Either way,
                        # NO BUENO
                        print(err.content)
                        self.client = None
                        res = False
                except RCE as err:
                    print("Fatal Connection Error!")
                    print("Is InfluxDB running?")
                    # sys.exit(-1)
                except InfluxDBClientError as err:
                    print("ERROR: write_points to InfluxDB Failed!")
                    # If we're here, bad things happened with the database.
                    try:
                        econd = json.loads(err.content)
                        print(econd['error'])
                        print(vals)
                    except Exception as errp:
                        # TODO: Catch the right exception here. I honestly
                        # forget the logic/intent, for future subdividing
                        # down into other errors? Might be able to ditch this.
                        print(str(err))
                        print(str(errp))
                        print(vals)
                        print("Unparsable error condition from Influx :(")
                except TimeoutError as err:
                    print("InfluxDB post timed out!")
                    # influxPostTimeout.clearAlarm()

                if res is False:
                    print("INFLUXDB ERROR. Check above for more details :(")
            except Exception as err:
                print("Error: InfluxDBClient not connected!")
                print(str(err))
        else:
            print("Error: InfluxDBClient not connected!")

        return False if self.client is None else True

    def closeDB(self) -> None:
        """Close database connection.

        Closes the InfluxDB client connection if open.
        Catches and prints exceptions but does not raise them.
        """
        if self.client is not None:
            try:
                self.client.close()
            except Exception as err:
                print(str(err))

    def connect(self) -> None:
        """Open database connection (alias for openDB).

        Just a stub in case I can't remember...
        """
        self.openDB()

    def write(self, vals: List[Dict[str, Any]],
              debug: bool = False) -> None:
        """Write data to database (alias for writeToDB).

        Just a stub in case I can't remember...

        Args:
            vals: Data points to write
            debug: Enable debug output. Defaults to False
        """
        self.writeToDB(vals, debug=debug)

    def disconnect(self) -> None:
        """Close database connection (alias for closeDB).

        Just a stub in case I can't remember...
        """
        self.closeDB()

    def close(self) -> None:
        """Close database connection (alias for closeDB).

        Just a stub in case I can't remember...
        """
        self.closeDB()

    def singleCommit(self, packet: List[Dict[str, Any]],
                     table: Optional[str] = None,
                     timeprec: str = 's',
                     debug: bool = False,
                     close: bool = True) -> None:
        """Write single data point with connection cycling.

        Performs a write operation with explicit connection open/close
        cycle. Useful for ensuring data is committed immediately.

        Args:
            packet: Data point(s) to write
            table: Target table name. Defaults to None
            timeprec: Time precision. Defaults to 's'
            debug: Enable debug output. Defaults to False
            close: Close connection after write. Defaults to True
        """
        if self.client is not None:
            self.closeDB()
            self.openDB()
            self.writeToDB(packet, table=table, timeprec=timeprec,
                          debug=debug)
            if close is True:
                self.closeDB()


def queryConstructor(dbq: db_classes.databaseQuery,
                     debug: bool = False) -> str:
    """Construct InfluxDB query from databaseQuery object.

    dbq is type databaseQuery, which includes databaseConfig as
    dbq.db. More info in 'confHerder'.

    dtime is time from present (in hours) to query back

    Allows grouping of the results by a SINGLE tag with multiple values.
    No checking if you want all values for a given tag, so be explicit
    for now.

    Args:
        dbq: databaseQuery object containing query parameters
        debug: Enable debug output. Defaults to False

    Returns:
        str: Constructed InfluxQL query string
    """
    if isinstance(dbq.rangehours, str):
        try:
            dtime = int(dbq.rangehours)
        except ValueError:
            print("Can't convert %s to int!" % (dbq.rangehours))
            dtime = 1

    if dbq.database.type.lower() == 'influxdb':
        if debug is True:
            print("Searching for %s in %s.%s on %s:%s" %
                  (dbq.fields, dbq.tablename, dbq.metricname,
                   dbq.database.host, dbq.database.port))

        # Some renames since this was adapted from an earlier version
        tagnames = dbq.tagnames
        if tagnames is not None:
            tagvals = dbq.tagvals
        else:
            tagvals = []

        # TODO: Someone should write a query validator to make sure
        # this can't run amok. For now, make sure the user has
        # only READ ONLY privileges to the database in question!!!
        query = 'SELECT'
        if isinstance(dbq.fields, list):
            for i, each in enumerate(dbq.fields):
                # Catch possible fn/dn mismatch
                try:
                    query += ' "%s" AS "%s"' % (each.strip(),
                                               dbq.fieldlabels[i])
                except IndexError:
                    query += ' "%s"' % (each.strip())
                if i != len(dbq.fields) - 1:
                    query += ','
                else:
                    query += ' '
        else:
            if dbq.fieldlabels is not None:
                query += ' "%s" AS "%s" ' % (dbq.fields, dbq.fieldlabels)
            else:
                query += ' "%s" ' % (dbq.fields)

        query += 'FROM "%s"' % (dbq.metricname)
        query += ' WHERE time > now() - %02dh' % (dtime)

        if tagvals != []:
            query += ' AND ('
            if isinstance(dbq.tagvals, list):
                for i, each in enumerate(tagvals):
                    query += '"%s"=\'%s\'' % (tagnames, each.strip())

                    if i != len(tagvals) - 1:
                        query += ' OR '
                query += ') GROUP BY "%s"' % (tagnames)
            else:
                # If we're here, there was only 1 tag value so we don't
                # need to GROUP BY anything
                query += '"%s"=\'%s\')' % (tagnames, tagvals)

        return query

    return ""


def getResultsDataFrame(query: Any, debug: bool = False) -> pd.DataFrame:
    """Execute query and return results as pandas DataFrame.

    Attempts to distinguish queries that have results grouped by a tag
    vs. those which are just of multiple fields. May be buggy still.

    Handles no exceptions; take care of them yourself at call time,
    or submit pull requests to ligmos!

    Args:
        query: databaseQuery object or query string
        debug: Enable debug output. Defaults to False

    Returns:
        DataFrame: Query results with datetime index
    """
    querystr = queryConstructor(query, debug=debug)

    # Line length/clarity control
    db = query.database
    idfc = DataFrameClient(host=db.host, port=db.port,
                          username=db.user,
                          password=db.password,
                          database=query.tablename)

    results = idfc.query(querystr)

    # results is a dict of dataframes, but it's a goddamn mess.
    # Clean it up.
    betterResults = {}

    # Get the names of the expected columns
    expectedCols = query.fieldlabels

    # Quick fix for now; for single-value queries, the expectedCols
    # will get shredded into individual letters! Don't do that.
    if isinstance(expectedCols, str):
        expectedCols = [expectedCols]

    if results != {}:
        # If all went well, results.keys() should be the same as
        # query.metricname; if I do this right I can hopefully
        # ditch the first for loop below?
        # rframe = results[query.metricname]

        for rkey in results.keys():
            # If you had a tag that you "GROUP BY" in the query, you'll
            # now have a tuple of the metric name and the tag + value
            # pair. If you had no tag to group by, you'll have just the
            # flat result.
            if isinstance(rkey, tuple):
                # Someone tell me again why Pandas is so great?
                # I suppose it could be jankiness in influxdb-python?
                # This magic 'tval' line below is seriously dumb though.
                tval = rkey[1][0][1]
                dat = results[rkey]
                betterResults.update({tval: dat})
            elif isinstance(rkey, str):
                betterResults = results[rkey]

        # Check to make sure all of the expected columns are in our frame
        cols = betterResults.columns.to_list()
        for ecol in expectedCols:
            if ecol not in cols:
                print("Missing column %s in result set!" % (ecol))
                betterResults[ecol] = None
    else:
        # This means that the query literally returned nothing at all,
        # so we have to make the expected DataFrame ourselves so others
        # don't crash outright. We need to make sure the index of the
        # dataframe is of type DateTimeIndex as well so future screening
        # doesn't barf due to missing methods, too. Lil' bit hackish.
        print("Query returned no results!")

        then = dt.datetime.strptime("1983-04-15T02:00", "%Y-%m-%dT%H:%M")
        then = then.replace(tzinfo=pytz.UTC)

        betterResults = pd.DataFrame()
        dummyFrame = pd.Series([np.nan], index=[then])

        if isinstance(expectedCols, str):
            betterResults[expectedCols] = dummyFrame
        elif isinstance(expectedCols, list):
            for ecol in expectedCols:
                betterResults[ecol] = dummyFrame

    # This is at least a little better
    return betterResults
