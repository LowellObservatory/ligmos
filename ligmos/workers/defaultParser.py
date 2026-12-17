# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 10 Aug 2018
#
#  @author: rhamilton

"""Default argument parser.

This module provides the default argument parser for ligmos
command-line tools.

Functions:
    parseArguments: Parse command-line arguments
"""


import argparse as argp


def parseArguments(conf=None, passes=None, log=None, descr=None):
    """Build the shared command line argument parser.

    Setup command line arguments that everyone will use.

    Args:
        conf: Default for --config. Defaults to None, which falls
            back to './config/programname.conf'
        passes: Default for --passes. Defaults to None, which falls
            back to './config/passwords.conf'
        log: Default for --log. Defaults to None, which falls back
            to '/tmp/programname.log'
        descr: Parser description string. Defaults to None, which
            falls back to "ADataServant: Doing Things That Are
            Helpful"

    Returns:
        argparse.ArgumentParser: Configured with --config/-c,
        --passes/-p, --log/-l, --nlogs/-n (default 30; with nargs=1
        a command-line value arrives as a single-element list), and
        --debug (store_true).
    """
    fclass = argp.ArgumentDefaultsHelpFormatter

    if descr is None:
        description = "ADataServant: Doing Things That Are Helpful"
    else:
        description = descr

    parser = argp.ArgumentParser(description=description,
                                 formatter_class=fclass)

    if conf is None:
        parser.add_argument('-c', '--config', metavar='/path/to/file.conf',
                            type=str,
                            help='File for configuration information',
                            default='./config/programname.conf', nargs='?')
    else:
        parser.add_argument('-c', '--config', metavar='/path/to/file.conf',
                            type=str,
                            help='File for configuration information',
                            default=conf, nargs='?')

    if passes is None:
        parser.add_argument('-p', '--passes', metavar='/path/to/file.conf',
                            type=str,
                            help='File for instrument password information',
                            default='./config/passwords.conf', nargs='?')
    else:
        parser.add_argument('-p', '--passes', metavar='/path/to/file.conf',
                            type=str,
                            help='File for instrument password information',
                            default=passes, nargs='?')

    if log is None:
        parser.add_argument('-l', '--log', metavar='/path/to/file.log',
                            type=str,
                            help='File for logging of messages',
                            default='/tmp/programname.log', nargs='?')
    else:
        parser.add_argument('-l', '--log', metavar='/path/to/file.log',
                            type=str,
                            help='File for logging of messages',
                            default=log, nargs='?')

    parser.add_argument('-n', '--nlogs', type=int,
                        help='Number of previous logs to keep after rotation',
                        default=30, nargs=1)

    parser.add_argument('--debug', action='store_true',
                        help='Print extra debugging messages while running',
                        default=False)

    return parser
