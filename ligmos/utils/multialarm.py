# -*- coding: utf-8 -*-

"""Multiple alarm handling with SIGALRM support.

This module provides a context manager for setting multiple concurrent
timeouts using Python's SIGALRM signal. Unlike the standard alarm()
function which only supports one timer, this allows multiple named
timers to be active simultaneously.

Classes:
    TimeoutError: Exception raised when timeout occurs
    Timeout: Context manager for timeout handling

Functions:
    alarm: Set a callback to be called after specified seconds
    cancel: Cancel a previously set alarm
"""


import heapq
import signal
from time import time

__version__ = '$Revision: 2539 $'.split()[1]

alarmlist = []


def __new_alarm(t, f, a, k):
    """Build a heap entry: (absolute fire time, callback, args, keys).

    The fire time is time() plus the requested delay, so the heap can
    be ordered by when each alarm is due.
    """
    return (t + time(), f, a, k)


def __next_alarm():
    """Seconds until the next alarm fires, or None if none are pending."""
    return int(round(alarmlist[0][0] - time())) if alarmlist else None


def __set_alarm():
    """Arm the signal alarm for the next pending entry (minimum 1s)."""
    return signal.alarm(max(__next_alarm(), 1))


# Pre-3.3 exception name; part of the public API, keep as-is
# pylint: disable-next=redefined-builtin
class TimeoutError(Exception):
    """Exception raised when a multialarm timeout fires.

    Carries the configured error message and the alarm's ``id_``,
    which callers use to tell their own timeouts apart from nested
    ones.
    """

    def __init__(self, message, id_=None):
        """Store the error message and alarm id.

        Args:
            message: Human-readable error message
            id_: Identifier of the alarm that fired. Defaults to None
        """
        self.message = message
        self.id_ = id_


class Timeout:
    ''' ``id_`` allows for nested timeouts. '''
    def __init__(self, id_=None, seconds=1, error_message='Timeout'):
        """Initialize the timeout context manager.

        Args:
            id_: Identifier used to distinguish nested timeouts when
                the TimeoutError is raised. Defaults to None
            seconds: Number of seconds before the timeout fires.
                Defaults to 1. The underlying SIGALRM mechanism only
                resolves whole seconds (minimum 1), so fractional
                values are clamped.
            error_message: Message carried by the raised
                TimeoutError. Defaults to 'Timeout'
        """
        self.this_alarm = None
        self.seconds = seconds
        self.error_message = error_message
        self.id_ = id_

    def handle_timeout(self):
        """Raise the TimeoutError; the SIGALRM callback body."""
        raise TimeoutError(self.error_message, self.id_)

    def __enter__(self):
        """Arm an alarm for self.seconds that calls handle_timeout."""
        self.this_alarm = alarm(self.seconds, self.handle_timeout)

    # Dunder signature convention: type/value/traceback
    # pylint: disable-next=redefined-builtin
    def __exit__(self, type, value, traceback):
        """Cancel the pending alarm; a ValueError means it already fired."""
        try:
            cancel(self.this_alarm)
        except ValueError:
            pass


def __clear_alarm():
    """Clear an existing alarm.

    If the alarm signal was set to a callable other than our own, queue the
    previous alarm settings.
    """
    oldsec = signal.alarm(0)
    oldfunc = signal.signal(signal.SIGALRM, __alarm_handler)
    # Comparing handler identity on purpose (not truthiness)
    if oldsec > 0 and oldfunc != __alarm_handler:  # pylint: disable=comparison-with-callable
        heapq.heappush(alarmlist, (__new_alarm(oldsec, oldfunc, [], {})))


# Signal handlers must accept (signum, frame) even though neither is used
# pylint: disable-next=unused-argument
def __alarm_handler(*zargs):
    """Handle an alarm by calling any due heap entries and resetting the alarm.

    Note that multiple heap entries might get called, especially if calling an
    entry takes a lot of time.
    """
    try:
        nextt = __next_alarm()
        while nextt is not None and nextt <= 0:
            # (tm, func, args, keys) = heapq.heappop(alarmlist)
            (_, func, args, keys) = heapq.heappop(alarmlist)
            func(*args, **keys)
            nextt = __next_alarm()
    finally:
        if alarmlist:
            __set_alarm()


def alarm(sec, func, *args, **keys):
    """Set an alarm.

    When the alarm is raised in `sec` seconds, the handler will call `func`,
    passing `args` and `keys`. Return the heap entry (which is just a big
    tuple), so that it can be cancelled by calling `cancel()`.
    """
    __clear_alarm()
    try:
        newalarm = __new_alarm(sec, func, args, keys)
        heapq.heappush(alarmlist, newalarm)
        return newalarm
    finally:
        __set_alarm()


def cancel(alarm):
    """Cancel an alarm by passing the heap entry returned by `alarm()`.

    It is an error to try to cancel an alarm which has already occurred.
    """
    __clear_alarm()
    try:
        alarmlist.remove(alarm)
        heapq.heapify(alarmlist)
    finally:
        if alarmlist:
            __set_alarm()
