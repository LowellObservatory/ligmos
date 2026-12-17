# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 15 11:01:52 2018
#
#  @author: rhamilton

"""Logging utilities.

Provides the MyLogger class (redirects stdout/stderr into a logger)
and setup_logging, which configures a midnight-rotating log file and
wires up the stdout/stderr redirection.
"""

import sys
import logging
import logging.handlers


class MyLogger:
    """
    The logger is a class so we can use it to capture stdout + stderr in the log
    """
    def __init__(self, logger, level):
        """Initialize the logger wrapper.
        
        Args:
            logger: logging.Logger instance to wrap
            level: Log level for messages (e.g., logging.INFO, logging.DEBUG)
        
        Example:
            logger = logging.getLogger('myapp')
            wrapper = MyLogger(logger, logging.INFO)
        """
        self.logger = logger
        self.level = level

    def write(self, message):
        """Write a message to the logger.
        
        Logs the message at the configured log level. Empty messages
        and whitespace-only strings are ignored to avoid cluttering
        the log with blank lines.
        
        Args:
            message: The message string to log. Trailing whitespace
                and newlines are stripped before logging.
        
        Example:
            logger_wrapper.write("Processing complete")
            # Logs: "Processing complete"
            
            logger_wrapper.write("\\n")
            # Ignored (empty after strip)
        """
        # Only log if there is a message (not just a new line)
        if message.rstrip() != "":
            self.logger.log(self.level, message.rstrip())

    def flush(self):
        """
        Need this noop to be happy in a threaded/multiprocessing world
        """


def setup_logging(logName='/tmp/wadsworth.log', nLogs=30, level='info'):
    """Configure logging with file rotation and stdout/stderr redirection.
    
    Sets up a rotating file handler that creates a new log file at midnight
    UTC and maintains a configurable number of backup files. Also redirects
    sys.stdout and sys.stderr to the logger for capturing all output.
    
    The logging system uses TimedRotatingFileHandler with midnight rotation
    in UTC timezone, making it suitable for distributed systems across
    multiple timezones.
    
    Args:
        logName: Fully qualified path for the log file.
            Defaults to '/tmp/wadsworth.log'
        nLogs: Number of backup log files to retain. Defaults to 30
        level: Log level threshold. Options are 'debug', 'info', or
            'fatal' (any other value also maps to FATAL).
            Defaults to 'info'

    Example::

        setup_logging(
            logName='/var/log/myapp.log',
            nLogs=7,
            level='debug'
        )
    """
    # The below could also be "DEBUG" or "WARNING"
    if level.lower() == 'info':
        LOG_LEVEL = logging.INFO
    elif level.lower() == 'debug':
        LOG_LEVEL = logging.DEBUG
    else:
        LOG_LEVEL = logging.FATAL

    # Configure logging to log to a file, making a new file at midnight and
    #  keeping the last nLogs backups
    logger = logging.getLogger(__name__)
    # Set the log level to LOG_LEVEL
    logger.setLevel(LOG_LEVEL)
    # Make a handler that writes to a file, making a new file at midnight
    #  and keeping X backups

    # For the DCT, midnight UTC is ~5 PM local time
    handler = logging.handlers.TimedRotatingFileHandler(logName,
                                                        when="midnight",
                                                        utc=True,
                                                        backupCount=nLogs)
    # Format each log message like this
    formatter = logging.Formatter('%(asctime)s %(levelname)-8s %(message)s')
    # Attach the formatter to the handler
    handler.setFormatter(formatter)
    # Attach the handler to the logger
    logger.addHandler(handler)

    print("NOTE: Henceforth, STDOUT and STDERR are redirected to %s" %
          (logName))

    # Replace stdout with logging to file at INFO level
    sys.stdout = MyLogger(logger, logging.INFO)
    # Replace stderr with logging to file at ERROR level
    sys.stderr = MyLogger(logger, logging.ERROR)
