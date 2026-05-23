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
        """Initialize timeout exception.

        Args:
            *args: Variable length argument list
            **kwargs: Arbitrary keyword arguments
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
    """Clear active alarm."""
    signal.alarm(0)


def raiseTimeout() -> None:
    """Raise timeout exception."""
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
        """Initialize alarming context."""
        self.alarm_set = False

    def setAlarm(self, timeout: int = 10) -> None:
        """Set alarm timeout.

        Args:
            timeout: Timeout in seconds. Defaults to 10
        """
        setAlarm(timeout=timeout)
        self.alarm_set = True

    def clearAlarm(self) -> None:
        """Clear active alarm."""
        clearAlarm()
        self.alarm_set = False

    def __enter__(self) -> 'alarming':
        """Enter context."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context and clear alarm."""
        if self.alarm_set:
            self.clearAlarm()
