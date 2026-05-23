# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on Thu Feb 15 16:58:53 2018
#
# @author: rhamilton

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

from __future__ import annotations

import signal
from typing import Any, Callable, Optional


class TimeoutException(Exception):
    """Exception thrown when signal.alarm goes off.

    This class really does nothing except throw a generic exception class.
    It isn't subclassed any further and the arbitrary arguments are
    passed through verbatim.

    Args:
        *args: Variable length argument list
        **kwargs: Arbitrary keyword arguments
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize TimeoutException with optional message.
        
        Args:
            *args: Exception message(s). If provided, will be converted
                to string and used as the exception message
            **kwargs: Additional keyword arguments (unused)
        
        Example:
            raise TimeoutException("Operation timed out after 60s")
            raise TimeoutException()  # Default message
        """
        super().__init__(*args, **kwargs)


def setAlarm(handler: Optional[Callable] = None, timeout: int = 10,
             debug: bool = False) -> None:
    """Set alarm with optional handler.

    Args:
        handler: Signal handler function. Defaults to None
        timeout: Timeout in seconds. Defaults to 10
        debug: Enable debug output. Defaults to False
    """
    if handler is not None:
        signal.signal(signal.SIGALRM, handler)
    signal.alarm(timeout)
    if debug:
        print(f"Alarm set for {timeout} seconds")


def clearAlarm() -> None:
    """Clear any active SIGALRM timer.
    
    Cancels any pending alarm by setting the alarm time to 0.
    Safe to call even if no alarm is currently set.
    
    Example:
        setAlarm(timeout=60)
        # ... do work ...
        clearAlarm()  # Cancel the alarm
    """
    signal.alarm(0)


def raiseTimeout() -> None:
    """Raise a TimeoutException immediately.
    
    Utility function to explicitly raise a timeout exception
    without waiting for an alarm signal.
    
    Raises:
        TimeoutException: Always raised when called
    
    Example:
        if operation_takes_too_long():
            raiseTimeout()
    """
    raise TimeoutException("Timeout occurred")


class alarming:
    """Alarm management class.

    Provides context manager interface for alarm handling.

    Example:
        >>> with alarming() as alarm:
        ...     alarm.setAlarm(timeout=10)
        ...     # Do something that might timeout
        ...     alarm.clearAlarm()
    """

    def __init__(self) -> None:
        """Initialize alarming context manager.
        
        Sets up the context manager for alarm handling. The alarm
        is automatically cleared when exiting the context.
        
        Example:
            with alarming() as alarm:
                alarm.setAlarm(timeout=30)
                # Do work with 30-second timeout
        """
        self.alarm_set = False

    def setAlarm(self, timeout: int = 10) -> None:
        """Set an alarm with the specified timeout.
        
        Sets a SIGALRM timer that will interrupt the process after
        the specified number of seconds. Use within a context manager
        for automatic cleanup.
        
        Args:
            timeout: Timeout duration in seconds. Defaults to 10
        
        Example:
            with alarming() as alarm:
                alarm.setAlarm(timeout=60)  # 60-second timeout
                risky_operation()
        """
        setAlarm(timeout=timeout)
        self.alarm_set = True

    def clearAlarm(self) -> None:
        """Clear the current alarm.
        
        Cancels any pending alarm. Safe to call multiple times.
        Automatically called when exiting the context manager.
        
        Example:
            with alarming() as alarm:
                alarm.setAlarm(timeout=60)
                if operation_complete():
                    alarm.clearAlarm()  # Success, cancel timeout
        """
        clearAlarm()
        self.alarm_set = False

    def __enter__(self) -> 'alarming':
        """Enter the alarming context manager.
        
        Returns:
            alarming: Self, for use in 'with' statement
        
        Example:
            with alarming() as alarm:  # __enter__ called here
                alarm.setAlarm(timeout=30)
        """
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit the alarming context manager.
        
        Automatically clears any active alarm when exiting the context,
        ensuring no stray timers remain.
        
        Args:
            exc_type: Exception type if exception occurred
            exc_val: Exception value if exception occurred
            exc_tb: Exception traceback if exception occurred
        
        Note:
            Clears alarm if one was set during the context
        """
        if self.alarm_set:
            self.clearAlarm()
