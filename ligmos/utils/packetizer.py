# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Mon Feb 26 13:16:35 2018
#
#  @author: rhamilton

"""InfluxDB data packet builders.

Assembles the measurement/tag/field dictionaries used to write
time-series points to InfluxDB.
"""

import sys
import datetime as dt


def makeInfluxPacket(meas='', ts=None, tags=None,
                     fields=None, debug=False):
    """Construct InfluxDB data packet.

    Args:
        meas: List of measurement names; the last one wins (passing a
            plain string would iterate its characters). Defaults to ''
        ts: Timestamp stored as-is when an int. datetime instances are
            currently ignored (the ns conversion is commented out), and
            a float timestamp terminates the process. Defaults to None,
            which omits the timestamp from the packet entirely
        tags: Tags dictionary. Defaults to None
        fields: Fields dictionary. Defaults to None
        debug: Print the packet. Defaults to False

    Returns:
        list: A list containing the single constructed packet dict.

    Note:
        Non-dict tags or fields, and float timestamps, print an error
        and terminate the process (sys.exit(-1)).
    """
    packet = {}
    if tags is None:
        tags = {}
    if fields is None:
        fields = {}

    # Validate up front so bad tags/fields/ts fail even when meas is
    #   empty (these checks used to live inside the loop below)
    if not isinstance(tags, dict):
        print("ERROR! tags must be of type dict.")
        sys.exit(-1)
    if isinstance(ts, dt.datetime):
        # InfluxDB wants timestamps in nanoseconds from Epoch (1970/01/01)
        #   but Grafana defaults to ms precision from Epoch.
        #   influxdb-python is a little fuzzy here, so convert it ourselves
        #   (dt.datetime.utcnow() doesn't supply .tzinfo, I think, and
        #     that is what influxdb-python looks for to autoconvert)
        # nsts = int(ts.timestamp() * 1e3)
        pass
    elif isinstance(ts, float):
        print("ERROR! Timestamp can not be a float because dumb.")
        sys.exit(-1)
    if not isinstance(fields, dict):
        print("ERROR! fields must be of type dict.")
        sys.exit(-1)

    for m in meas:
        packet.update({'measurement': m})
        packet.update({'tags': tags})
        if ts is not None and not isinstance(ts, dt.datetime):
            # If we don't specify a timestamp, don't even put it in
            #   the packet. Otherwise assume that it's right. But this
            #   is probably the weakest link of all of these
            packet.update({'time': ts})
        packet.update({'fields': fields})

    if debug is True:
        print(packet)

    return [packet]
