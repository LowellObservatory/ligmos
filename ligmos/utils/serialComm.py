# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 24 May 2018
#
#  @author: rhamilton

"""Serial communication utilities for device interfacing.

This module provides functions for serial communication with devices,
including encoding, decoding, and connection management.
"""


import datetime as dt

import serial


def encoder(msg):
    """Encode message for serial transmission.

    Converts string messages to bytes with UTF-8 encoding.
    Messages that are not strings (e.g. bytes) are returned unchanged.

    Args:
        msg: Message to encode (string or bytes)

    Returns:
        bytes: Encoded message

    Example:
        >>> encoder("hello")
        b'hello'
    """
    if isinstance(msg, str):
        # msg = msg + "\r\n"
        msg = msg.encode("utf-8")

    return msg


def read_all(port, chunk_size=1024):
    """Read all currently available characters on the serial port.

    Reads in chunks until a short read (fewer than chunk_size bytes
    returned, which means the port waited its full timeout without
    more data).

    Args:
        port: An open serial.Serial instance with a timeout set
        chunk_size: Bytes to read per chunk; larger values fail
            (time out) faster. Defaults to 1024

    Returns:
        bytes: Everything read from the port

    Raises:
        TypeError: If port.timeout is not set
    """
    # https://stackoverflow.com/a/47614497
    if not port.timeout:
        raise TypeError('Port needs to have a timeout set!')

    read_buffer = b''

    while True:
        # Read in chunks. Each chunk will wait as long as specified by
        # timeout. Increase chunk_size to fail quicker
        byte_chunk = port.read(size=chunk_size)
        read_buffer += byte_chunk
        if not len(byte_chunk) == chunk_size:
            break

    return read_buffer


def serWriter(ser, msg):
    """Write a message to an open serial port.

    Args:
        ser: An open serial.Serial instance
        msg: Message string to write

    Prints whether the full write succeeded, or the caught exception
    on failure.
    """
    try:
        nwritten = ser.write(msg)
        if nwritten != len(msg):
            print("Wrote less bytes than in the message?")
        else:
            print("Good write: %s" % (str(msg)))
    except Exception as err:
        print(str(err))


def serComm(host, port, cmds, timeout=1., debug=False):
    """Send commands to a device over a serial-over-TCP link.

    WARNING: By using just a plain old "socket://" URL below, the
    connection is NOT encrypted and NO authentication is supported!
    Only use it in trusted environments.  To get authentication,
    reconfigure the MOXA (or whatever serial <-> socket server) to
    use RFC2217 ports.

    timeout is treated symmetrically as a read AND write timeout.

    Args:
        host: Hostname/IP of the serial-to-socket server
        port: TCP port of the serial-to-socket server
        cmds: Dict mapping a description to the actual command string
            to send; the description tags the reply in the result
        timeout: Read and write timeout in seconds. Defaults to 1.
        debug: Print the raw replies. Defaults to False

    Returns:
        dict: description -> [reply bytes, naive UTC datetime the
        reply started being read]; an empty dict when cmds is not a
        dict.
    """
    allreplies = {}
    hosturl = "socket://%s:%s" % (host, port)
    with serial.serial_for_url(hosturl,
                               write_timeout=timeout, timeout=timeout) as ser:
        if isinstance(cmds, dict):
            # NOTE: cmds should be a dict mapping a description to the
            #   actual command string that is sent. The description is
            #   used to tag the reply for later processing so make it good.
            for each in cmds:
                msg = encoder(cmds[each])
                serWriter(ser, msg)
                # Get the time right after we sent the message
                t = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
                # print(t.strptime("%Y-%m-%dT%H:%M:%S.%f UTC"))

                # Get the answer; it'll take timeout seconds to return
                byteReply = read_all(ser)
                if debug is True:
                    print("%d bytes received in response" % (len(byteReply)))
                    print(byteReply)

                # Store the stuff for returning
                allreplies.update({each: [byteReply, t]})
        else:
            print("Commands need to be given as a dict! Ignoring %s" % (cmds))

        return allreplies


def serLocalComm(devpath, cmds, sParams, timeout=1., debug=True):
    """Send commands to a device on a local serial port.

    Ideally I would just combine this with the above and pass in
    appropriate args as needed for a bare Serial instance, but this
    works for now.

    See
    https://github.com/pyserial/pyserial/blob/31fa4807d73ed4eb9891a88a15817b439c4eea2d/serial/serialutil.py#L79-L81
    for the definitions in pyserial; the only tricky ones are the parity
    definitions but they make sense.

    Args:
        devpath: Local serial device path (e.g. /dev/ttyUSB0)
        cmds: Dict mapping a description to the actual command string
            to send; the description tags the reply in the result
        sParams: Dict with the serial parameters 'baud', 'data',
            'parity', and 'stop'; missing keys fall back to 4800
            baud, 8 data bits, no parity, 1 stop bit (present keys
            are passed through to pyserial as-is)
        timeout: Read and write timeout in seconds. Defaults to 1.
        debug: Print the raw replies. Defaults to True (unlike
            serComm)

    Returns:
        dict: description -> [reply bytes, naive UTC datetime the
        reply started being read]; an empty dict when cmds is not a
        dict.
    """
    allreplies = {}

    try:
        baud = sParams['baud']
        data = sParams['data']
        parity = sParams['parity']
        stop = sParams['stop']
    except KeyError:
        print("Malformed or wrong serial parameters! Trying defaults.")
        baud = 4800
        data = serial.EIGHTBITS
        parity = serial.PARITY_NONE
        stop = serial.STOPBITS_ONE

    with serial.Serial(devpath, baud,
                       bytesize=data, parity=parity, stopbits=stop,
                       write_timeout=timeout, timeout=timeout) as ser:
        if isinstance(cmds, dict):
            # NOTE: cmds should be a dict mapping a description to the
            #   actual command string that is sent. The description is
            #   used to tag the reply for later processing so make it good.
            for each in cmds:
                msg = encoder(cmds[each])
                serWriter(ser, msg)
                # Get the time right after we sent the message
                t = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
                # print(t.strptime("%Y-%m-%dT%H:%M:%S.%f UTC"))

                # Get the answer; it'll take timeout seconds to return
                byteReply = read_all(ser)
                if debug is True:
                    print("%d bytes received in response" % (len(byteReply)))
                    print(byteReply)

                # Store the stuff for returning
                allreplies.update({each: [byteReply, t]})
        else:
            print("Commands need to be given as a dict! Ignoring %s" % (cmds))

    return allreplies
