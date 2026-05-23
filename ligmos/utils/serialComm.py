# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on 24 May 2018
#
# @author: rhamilton

"""Serial communication utilities for device interfacing.

This module provides functions for serial communication with devices,
including encoding, decoding, and connection management.
"""

from __future__ import annotations

import datetime as dt
from typing import Union


def encoder(msg: Union[str, bytes]) -> bytes:
    """Encode message for serial transmission.

    Converts string messages to bytes with UTF-8 encoding.
    If message is already bytes, returns unchanged.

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
