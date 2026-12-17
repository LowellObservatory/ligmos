# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 25 May 2018
#
#  @author: rhamilton

"""Worker setup framework for Data Servants.

This is for codes which are designed to live on one machine,
and do some actions possibly passing things to other workers.

toServeMan is the main entry point: it builds the default command
line parser (config, passes, log, nlogs, debug), optionally extends
it, parses the arguments, optionally sets up rotating logging, and
parses the configuration into instrument and common blocks.
"""


from . import defaultParser
from ..utils import common, logs, confparsers, classes


def toServeMan(conffile, passfile, log,
               extraargs=None,
               conftype=classes.baseTarget,
               logfile=True, enableCheck=True, desc=None):
    """Main entry point for worker setup.

    Builds the default argument parser (with conffile, passfile, log,
    and desc as the defaults), extends it with extraargs if given,
    parses the command line, sets up rotating logging when logfile is
    True, and parses the configuration file into instrument and
    common blocks.

    Args:
        conffile: Path to configuration file
        passfile: Path to password file
        log: Log file path
        extraargs: Optional function to add extra arguments. Defaults to None
        conftype: Class to instantiate each configuration section
            into. Defaults to classes.baseTarget
        logfile: Enable logging to file. Defaults to True
        enableCheck: Check enabled status. Defaults to True
        desc: Description for argument parser. Defaults to None

    Returns:
        Tuple of (idict, cblk, args, runner) where:
        - idict: Dictionary of instrument host configurations
        - cblk: Common block configuration
        - args: Parsed command line arguments
        - runner: Signal handler for graceful shutdown
    """
    # Setup termination signals
    runner = common.HowtoStopNicely()

    # Setup argument parsing *before* logging so help messages go to stdout
    #   NOTE: This function sets up the default values when given no args!
    #
    #   ALSO NOTE: If you give a custom one, it needs (at a minimum):
    #       log, nlogs, config, passes
    parser = defaultParser.parseArguments(conf=conffile, passes=passfile,
                                          log=log, descr=desc)

    if extraargs is not None:
        parser = extraargs(parser)

    # Actually parse the things
    args = parser.parse_args()

    if logfile is True:
        # Setup logging (optional arguments shown for clarity).
        # --nlogs uses nargs=1, so a command-line value arrives as a
        #   single-element list; unwrap it so backupCount stays an int
        #   (a list would TypeError at the first midnight rollover)
        nlogs = args.nlogs[0] if isinstance(args.nlogs, list) \
            else args.nlogs
        logs.setup_logging(logName=args.log, nLogs=nlogs)

    # Read in the configuration file and act upon it
    idict, cblk = confparsers.parseConfig(args.config, conftype,
                                          passfile=args.passes,
                                          searchCommon=True,
                                          enableCheck=enableCheck,
                                          debug=args.debug)

    return idict, cblk, args, runner
