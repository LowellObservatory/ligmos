# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 22 14:40:01 2018
#
#  @author: rhamilton

"""Alarm and timeout utilities using SIGALRM.

This module provides alarm functionality using SIGALRM for timeout
handling in long-running operations.

Classes:
    TimeoutException: Exception raised when alarm timeout occurs
    alarming: Alarm management class

Functions:
    setAlarm: Set alarm with handler
    clearAlarm: Clear active alarm
    raiseTimeout: Raise timeout exception
"""


import signal


class TimeoutException(Exception):
    """Exception thrown when signal.alarm goes off.

    This class really does nothing except throw a generic exception class.
    It isn't subclassed any further and the arbitrary arguments are
    passed through verbatim.

    Args:
        *args: Variable length argument list.
        **kwargs: Arbitrary keyword arguments.
    """
    def __init__(self, *args, **kwargs):
        """Initialize with arbitrary arguments passed verbatim to Exception."""
        Exception.__init__(self, *args, **kwargs)


def setAlarm(handler=None, timeout=10, debug=False):
    """Set an alarm via :mod:`signal.alarm` for timeout seconds.

    Analogous to :func:`dataservants.utils.alarms.setAlarm`.
    If no handler is given, :func:`raiseTimeout` is installed,
    so an expired timeout raises :class:`TimeoutException`.

    Args:
        handler (function, optional)
            Pointer or reference to function to be called when the alarm
            runs out and TimeoutException is thrown.  Defaults to None.
            If None, then the handler :func:`raiseTimeout` is used.
        timeout (:obj:`int`, optional)
            Integer number of seconds to wait after which TimeoutException
            is thrown and the handler is used.  Defaults to 10.
        debug (:obj:`bool`, optional)
            Bool to trigger additional debugging outputs. Defaults to False.

    .. note::
        Timeout can be integer only!
    """
    if timeout < 1:
        if debug is True:
            print("Warning: Timeout must be an integer >= 1")
        timeout = 1
    if isinstance(timeout, float):
        if debug is True:
            print("Warning: Timeout %f set to %d" % (timeout,
                                                     int(timeout)))
        timeout = int(timeout)

    if handler is None:
        signal.signal(signal.SIGALRM, raiseTimeout)
    else:
        signal.signal(signal.SIGALRM, handler)

    signal.alarm(timeout)


def clearAlarm():
    """Clear any active SIGALRM timer.
    
    Cancels any pending alarm by setting the alarm time to 0.
    Safe to call even if no alarm is currently set.
    
    Example:
        setAlarm(timeout=60)
        # ... do work ...
        clearAlarm()  # Cancel the alarm
    """
    signal.alarm(0)


def raiseTimeout(signum, frame):
    """Raise the :class:`TimeoutException` when the alarm goes off.

    Args:
        signum (:obj:`int`)
            A signal number indicating which signal was received.
            See :obj:`signal` for details or in a terminal look
            at the output of ``kill -l``.
        frame (:obj:`frame`)
            Stack frame of where the interrupt occurred.

    Raises:
        :class:`TimeoutException`
    """
    raise TimeoutException


class alarming:
    """Stateless alarm convenience wrapper.

    Holds no state of its own: the three methods simply delegate to
    the module-level setAlarm, clearAlarm, and raiseTimeout functions,
    so an instance can be passed around as a handle to the alarm API.

    .. warning::
        It references and calls functions defined already, so it's really
        just a convenience class that could probably be done away with.
    """
    def raiseTimeout(self, signum, frame):
        """Raise the :class:`TimeoutException` when the alarm goes off.

        .. seealso:: :func:`raiseTimeout`
        """
        raise TimeoutException

    def setAlarm(self, handler=None, timeout=10, debug=False):
        """Set an alarm via :func:`signal.alarm` for timeout seconds.

        .. seealso:: :func:`setAlarm`
        """
        if handler is None:
            handler = raiseTimeout
        setAlarm(handler=handler, timeout=timeout, debug=debug)

    def clearAlarm(self):
        """Clear any active signal alarms.

        .. seealso:: :func:`clearAlarm`
        """
        clearAlarm()
