# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on Thu Feb 15 16:58:53 2018
#
# @author: rhamilton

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

from __future__ import annotations

import signal
from typing import Any, Callable, Dict, List, Optional, Tuple


# Alarm storage
__alarms: Dict[str, Tuple[int, Callable, Any, Any]] = {}
__next_id = 0


def __new_alarm(t: int, f: Callable, a: Any, k: Any) -> str:
    """Create a new alarm entry in the global alarm dictionary.
    
    Internal function that registers a new alarm with a unique ID,
    storing the timeout duration, callback function, and arguments.
    
    Args:
        t: Timeout duration in seconds
        f: Callback function to execute when alarm fires
        a: Positional arguments to pass to callback
        k: Keyword arguments to pass to callback
    
    Returns:
        str: Unique alarm identifier (format: "alarm_N")
    
    Note:
        This is an internal function. Use Timeout context manager
        or alarm() function for user-facing alarm functionality.
    """
    global __next_id
    alarm_id = f"alarm_{__next_id}"
    __next_id += 1
    __alarms[alarm_id] = (t, f, a, k)
    return alarm_id


def __next_alarm() -> Optional[int]:
    """Get the timeout value for the next scheduled alarm.
    
    Returns the minimum timeout among all pending alarms,
    which determines when the next SIGALRM should fire.
    
    Returns:
        int: Timeout in seconds for the next alarm, or None if no alarms
    
    Note:
        Internal function used by the alarm scheduling system.
    """
    if __alarms:
        return min(alarm[0] for alarm in __alarms.values())
    return None


def __set_alarm() -> None:
    """Schedule the next SIGALRM signal.
    
    Sets the real-time interval timer to fire at the time
    of the next pending alarm. Called automatically whenever
    a new alarm is added or an alarm fires.
    
    Note:
        Internal function. Uses signal.ITIMER_REAL for precision.
    """
    timeout = __next_alarm()
    if timeout is not None:
        signal.setitimer(signal.ITIMER_REAL, timeout)


def __clear_alarm() -> None:
    """Clear all pending alarms and cancel the timer.
    
    Removes all registered alarms and cancels any pending
    SIGALRM signal. Safe to call even if no alarms are active.
    
    Note:
        Internal function. Called when cleaning up or on exit.
    """
    global __alarms
    __alarms = {}
    signal.setitimer(signal.ITIMER_REAL, 0)


def __alarm_handler(signum: int, frame: Any) -> None:
    """Handle SIGALRM signal when timer expires.
    
    Signal handler that processes expired alarms, executes their
    callbacks, and schedules the next alarm if any remain.
    
    Args:
        signum: Signal number (should be SIGALRM)
        frame: Current stack frame when signal received
    
    Note:
        Internal signal handler. Automatically called by the
        signal system when ITIMER_REAL expires.
    """
    global __alarms
    now = signal.getitimer(signal.ITIMER_REAL)[0]

    # Find expired alarms
    expired = []
    for alarm_id, (timeout, func, args, kwargs) in list(__alarms.items()):
        if timeout <= 0:
            expired.append(alarm_id)
            try:
                func(*args, **kwargs)
            except TimeoutError:
                pass

    # Remove expired alarms
    for alarm_id in expired:
        del __alarms[alarm_id]

    # Set next alarm
    __set_alarm()


class TimeoutError(Exception):
    """Exception raised when a timeout occurs.

    Attributes:
        id: Timeout identifier string
        message: Error message
    """

    def __init__(self, id: str = "", message: str = "Timeout occurred") -> None:
        """Initialize timeout error.

        Args:
            id: Timeout identifier. Defaults to ""
            message: Error message. Defaults to "Timeout occurred"
        """
        self.id = id
        self.message = message
        super().__init__(self.message)


class Timeout:
    """Context manager for timeout handling.

    Sets a timeout that will raise TimeoutError if exceeded.
    Can be used as a context manager with the 'with' statement.

    Args:
        id: Timeout identifier string. Defaults to ""
        seconds: Timeout duration in seconds. Defaults to 10

    Example:
        >>> with Timeout(id="myop", seconds=5):
        ...     # Operation that might timeout
        ...     pass
    """

    def __init__(self, id: str = "", seconds: int = 10) -> None:
        """Initialize timeout context.

        Args:
            id: Timeout identifier. Defaults to ""
            seconds: Timeout duration in seconds. Defaults to 10
        """
        self.id = id
        self.seconds = seconds
        self.alarm_id = None

    def __enter__(self) -> 'Timeout':
        """Enter timeout context.

        Sets up the alarm handler and schedules timeout.
        """
        signal.signal(signal.SIGALRM, __alarm_handler)
        self.alarm_id = __new_alarm(self.seconds, self._timeout_handler, (), {})
        __set_alarm()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit timeout context.

        Cancels the scheduled alarm.
        """
        if self.alarm_id in __alarms:
            del __alarms[self.alarm_id]
        __set_alarm()

    def _timeout_handler(self) -> None:
        """Internal timeout handler."""
        raise TimeoutError(self.id, f"Timeout after {self.seconds} seconds")


def alarm(sec: int, func: Callable, *args: Any, **keys: Any) -> str:
    """Set a callback to be called after specified seconds.

    Args:
        sec: Seconds until callback
        func: Function to call
        *args: Positional arguments for function
        **keys: Keyword arguments for function

    Returns:
        str: Alarm identifier for cancellation
    """
    return __new_alarm(sec, func, args, keys)


def cancel(alarm_id: str) -> None:
    """Cancel a previously set alarm.

    Args:
        alarm_id: Identifier of alarm to cancel
    """
    if alarm_id in __alarms:
        del __alarms[alarm_id]
        __set_alarm()
