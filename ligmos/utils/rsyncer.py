# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 19 Sep 2018
#
#  @author: rhamilton

"""Rsync utility wrappers.

This module provides wrapper functions for rsync operations
for file synchronization.
"""


import subprocess as sub


def subpRsync(src, dest, cmd=None, args=None, timeout=600., debug=True):
    """Execute rsync command via subprocess.

    Args:
        src: Source path
        dest: Destination path
        cmd: Rsync command. Defaults to None, which uses 'rsync'
        args: rsync arguments. Defaults to None, which uses
            ['-armz', '--stats', '--partial']
        timeout: Timeout in seconds. Defaults to 600.
        debug: Print rsync output and error details. Defaults to True

    Returns:
        tuple: (0, stats_dict) on success, where stats_dict comes from
        parseRsyncStats; (-99, errstr) on timeout; (-999, errstr) on a
        non-zero rsync return code; (-9999, errstr) if the rsync
        command itself is not found.
    """
    if cmd is None:
        cmd = 'rsync'

    if args is None:
        # a: archive mode; equals -rlptgoD (no -H,-A,-X)
        # r: recurse into directories
        # m: prune empty directory chains from file-list
        # z: compress file data during the transfer
        # partial: keep partially transferred files
        # stats: give some file-transfer stats
        args = ['-armz', '--stats', '--partial']

    try:
        subcmdwargs = [cmd] + args + [src, dest]
        # NOTE: subprocess.run() is ONLY in Python >= 3.5! Could rewrite to
        #   use subprocess.Popen, but I find the subprocess.CompletedProcess
        #   instance that run() returns pretty nice.
        # check_returncode() is called explicitly below
        # pylint: disable-next=subprocess-run-check
        output = sub.run(subcmdwargs, timeout=timeout,
                         stdout=sub.PIPE, stderr=sub.PIPE)

        # Check for anything on stdout/stderr
        if debug is True:
            if output.stdout != b'':
                print((output.stdout).decode("utf-8"))

        # If the return code was non-zero, this will raise CalledProcessError
        output.check_returncode()

        gudstr = parseRsyncStats(output.stdout)
        # If we're here, then we're fine. Stay golden, Ponyboy
        return 0, gudstr
    except sub.TimeoutExpired as err:
        errstr = parseRsyncErr(err.stderr)
        if debug is True and err.stderr is not None:
            print("Full STDERR: ", end='')
            print((err.stderr).decode("utf-8"))
        if errstr is None:
            errstr = "'%s' timed out" % (" ".join(err.cmd))
        else:
            # Keep the parsed rsync error so it doesn't get lost in
            #   the generic timeout message
            errstr = "'%s' timed out: %s" % (" ".join(err.cmd), errstr)
        return -99, errstr
    except sub.CalledProcessError as err:
        errstr = parseRsyncErr(err.stderr)
        if errstr is None:
            errstr = "'%s' returned code %d" % (" ".join(err.cmd),
                                                err.returncode)
        if debug is True:
            print("Full STDERR: ", end='')
            print((err.stderr).decode("utf-8"))

        return -999, errstr
    except FileNotFoundError as err:
        errstr = err.strerror
        if debug is True:
            print("rsync command not found!")

        return -9999, errstr


def parseRsyncErr(errbuf):
    """Extract error message from rsync stderr output.
    
    Parses rsync error output to extract the primary error message.
    Handles both bytes and string input, decoding bytes as UTF-8.
    
    Args:
        errbuf: rsync stderr output as bytes or string
    
    Returns:
        str or None: The first line of the stderr output when it
        starts with 'rsync: '; None otherwise (including when the
        input is neither bytes nor str).
    
    Example:
        err = parseRsyncErr(b"rsync: failed to open 'file.txt'")
        # Returns: "rsync: failed to open 'file.txt'"
    """
    # We're in Python 3 territory, so err.stderr is a bytestring!
    if isinstance(errbuf, bytes) is True:
        errstr = errbuf.decode("utf-8")
    elif isinstance(errbuf, str) is True:
        errstr = errbuf
    else:
        # None (or some other type) can't be parsed; the docstring
        #   promises None back, so bail before the split below
        print(errbuf)
        return None

    print(errstr)

    errsplit = errstr.split("\n")
    if errsplit[0].lower().startswith("rsync: "):
        errmsg = errsplit[0]
    else:
        errmsg = None

    return errmsg


def parseRsyncStats(outbuf):
    """Parse rsync --stats output into a dict of transfer statistics.

    Args:
        outbuf: The rsync stats output as a byte string or str

    Returns:
        dict: Keys nfiles (itself a dict with nreg/ndir counts),
        ncreated, ndeleted, and nregxfered (ints), plus totsize,
        totxfersize, literaldata, matchdata, flistsize, flisttime,
        flistxftertime, totsent, and totrecv (floats), for every
        statistic present in the output. Unparseable values are left
        as strings.
    """
    statusDict = {}

    # In theory, the rsync --stats option should output the same stuff
    #   so we'll YOLO it and search for strings to build our dict
    # We're in Python 3 territory, so err.stderr is a bytestring!
    if isinstance(outbuf, bytes) is True:
        outstr = outbuf.decode("utf-8")
    elif isinstance(outbuf, str) is True:
        outstr = outbuf
    else:
        outstr = None

    keysmap = {'Number of files:': 'nfiles',
               'Number of created files:': 'ncreated',
               'Number of deleted files:': 'ndeleted',
               'Number of regular files transferred:': 'nregxfered',
               'Total file size:': 'totsize',
               'Total transferred file size:': 'totxfersize',
               'Literal data:': 'literaldata',
               'Matched data:': 'matchdata',
               'File list size:': 'flistsize',
               'File list generation time:': 'flisttime',
               'File list transfer time:': 'flistxftertime',
               'Total bytes sent:': 'totsent',
               'Total bytes received:': 'totrecv'
               }

    if outstr is not None:
        outstr = outstr.strip()
        for key, mval in keysmap.items():
            print("Searching for '%s'" % (key))
            # Since the block of stats is terminated on each line by \n,
            #   we can search the entire string block and then snip it
            #   on the *next* \n instance rather than a double loop search.
            strBeg = outstr.find(key)
            if strBeg != -1:
                strEnd = outstr.find("\n", strBeg)
                if strEnd == -1:
                    # Key was on the final line of the output; snip on
                    #   the end of the string rather than losing the
                    #   last character to a slice to -1.
                    strEnd = len(outstr)
                subStr = outstr[strBeg: strEnd]
                val = subStr.split(key)[1].strip()
                # Some special handling of ones with extra stuff in the line
                if mval == 'nfiles':
                    if "(" in val:
                        vals = val.replace("(", "").replace(")", "")\
                            .split(",")
                        nf = int(vals[0].split(":")[1])
                        nd = int(vals[1].split(":")[1])
                    else:
                        # No (reg: N, dir: N) breakdown in this line
                        nf = int(val)
                        nd = 0
                    val = {"nreg": nf, "ndir": nd}
                elif mval in ('ncreated', 'ndeleted', 'nregxfered'):
                    try:
                        val = int(val)
                    except ValueError:
                        # Just leave it as a string, then
                        pass
                elif mval in ('totsize', 'totxfersize', 'literaldata',
                              'matchdata', 'flistsize', 'flisttime',
                              'flistxftertime', 'totsent', 'totrecv'):
                    val = val.split()[0].strip()
                    try:
                        # Kill any commas in the numbers
                        val = val.replace(",", "")
                        val = float(val)
                    except ValueError:
                        # Just leave it as a string, then
                        pass

                print(mval, val)
                statusDict.update({mval: val})
            print()

    return statusDict
