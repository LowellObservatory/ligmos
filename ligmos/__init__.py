"""Lowell Observatory helper-utilities package.

Subpackages:
    utils: Instrument and data-link helper utilities (AMQ/STOMP
        messaging, configuration parsing, XML schema validation,
        database access, serial/SSH communication, alarms, and
        file/hash/rsync helpers).
    workers: Worker process setup utilities (configuration
        parsing/validation and broker connection setup).
"""

from . import utils
from . import workers

# Keep in sync with the version in setup.py.
__version__ = '0.5'
