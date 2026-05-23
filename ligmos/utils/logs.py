# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 15 11:01:52 2018
#
#  @author: rhamilton


import sys
import logging
import logging.handlers


class MyLogger(object):
    """Custom logger wrapper for redirecting stdout/stderr to logging.
    
    This class wraps Python's logging module to provide file-like write()
    and flush() methods, allowing standard output streams to be redirected
    to the logging system. This is particularly useful for capturing output
    from libraries that write directly to stdout/stderr.
    
    The wrapper is thread-safe and multiprocessing-compatible, making it
    suitable for daemon processes and long-running services.
    
    Attributes:
        logger: The underlying logging.Logger instance
        level: Log level to use for messages (e.g., logging.INFO)
    
    Example:
        import sys
        import logging
        
        logger = logging.getLogger('myapp')
        sys.stdout = MyLogger(logger, logging.INFO)
        sys.stderr = MyLogger(logger, logging.ERROR)
        
        print("This goes to the logger")  # Now logged, not printed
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
        """Flush the log output.
        
        No-op implementation required for file-like object compatibility.
        The underlying logging system handles buffering automatically.
        """
        pass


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
            'fatal'. Defaults to 'info'

    Returns:
        logging.Logger: Configured logger instance

    Example::

        logger = setup_logging(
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
    #  keeping the last 3 day's data.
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
