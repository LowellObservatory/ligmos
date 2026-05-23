# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on 25 May 2018
#
# @author: rhamilton

"""Worker setup framework for Data Servants.

This is for codes which are designed to live on one machine,
and do some actions possibly passing things to other workers.

There can only be one 'procname' instance running on a machine,
controlled via a PID file in /tmp/ as well as some command line options to
kill/restart the process.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple, Type

from . import defaultParser
from ..utils import common, logs, confparsers, classes


def toServeMan(conffile: str, passfile: str, log: str,
               extraargs: Optional[Callable[[Any], Any]] = None,
               conftype: Type[Any] = classes.baseTarget,
               logfile: bool = True,
               enableCheck: bool = True,
               desc: Optional[str] = None) -> Tuple[Dict[str, Any], Any, Any, common.HowtoStopNicely]:
    """Main entry point for worker setup.

    Main entry point, which also handles arguments.

    ... it's - it's a cookbook!

    This will parse the arguments specified in XXXXXXXX

    THIS IS OUT OF DATE! MUCH HAS CHANGED! LIVE IN FEAR!

    Args:
        conffile: Path to configuration file
        passfile: Path to password file
        log: Log file path
        extraargs: Optional function to add extra arguments. Defaults to None
        conftype: Configuration type class. Defaults to baseTarget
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
    # NOTE: This function sets up the default values when given no args!
    #
    # ALSO NOTE: If you give a custom one, it needs (at a minimum):
    # log, nlogs, config, passes
    parser = defaultParser.parseArguments(
        conf=conffile,
        passes=passfile,
        log=log,
        descr=desc
    )

    if extraargs is not None:
        parser = extraargs(parser)

    # Actually parse the things
    args = parser.parse_args()

    if logfile is True:
        # Setup logging (optional arguments shown for clarity)
        logs.setup_logging(logName=args.log, nLogs=args.nlogs)

    # Read in the configuration file and act upon it
    idict, cblk = confparsers.parseConfig(
        args.config,
        conftype,
        passfile=args.passes,
        searchCommon=True,
        enableCheck=enableCheck,
        debug=args.debug
    )

    return idict, cblk, args, runner
