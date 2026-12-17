# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 15 10:43:55 2018
#
#  @author: rhamilton

"""PID-file utilities.

Check whether a named process (e.g. a data servant) is already
running, based on its pidfile.
"""

import os
import tempfile

import psutil


def check_if_running(pname='wadsworth', debug=False):
    """Check whether a named process appears to already be running.

    Looks for a ``<pname>.pid`` file in the common pidfile locations
    (/tmp, the platform tempdir, ~, /var/run) and checks whether the
    recorded process still exists. Stale pidfiles are reported (and
    removal is attempted).

    Args:
        pname: Process name to look for. Defaults to 'wadsworth'
        debug: Print debug information. Defaults to False

    Returns:
        int: The actual PID if the running process's cmdline (or one
        of its open files) references pname; the sentinel 1 if a
        pidfile's process is alive but neither its cmdline nor its
        open files reference pname; -1 if no pidfile was found or
        none of the recorded processes are running.
    """
    # Most common PID file locations. Uses the tempfile module to attempt to
    #   get a cross-platform thing at least in place for the future
    #   the others are hardcoded because YOLO
    locs = ['/tmp', tempfile.gettempdir(), os.path.expanduser('~'),
            '/var/run']
    # Quick cludge for OS X keeping its tempdir as private but linux as public
    locs = set(locs)
    pid = []
    found = []
    running_pid = -1

    if debug is True:
        this_pid = os.getpid()
        print("I am running as PID: %d" % (this_pid))

    for loc in locs:
        try:
            tfile = loc + '/' + pname.lower() + '.pid'
            # If that worked, then save the PID and the filename
            #   Saving them as lists in case multiples are found
            #   Save the filename AFTER the PID in case there's crud
            #   in the PID file other than just an int-string
            with open(tfile, encoding='utf-8') as f:
                pid.append(int(f.readline()))
            found.append(tfile)
        except IOError:
            # Move along, this was not the file we were looking for
            pass
        except ValueError as e:
            print("Invalid data found in %s!" % (tfile))
            print(str(e))

    # If we got this far, then the at least one of those PID files
    #   both existed and had stuff in it
    if len(pid) > 0:
        for i, each in enumerate(pid):
            status = psutil.pid_exists(each)
            if status is True:
                # Sentinel value
                running_pid = 1
                # Important to use as_dict/ oneshot to grab info!
                proc = psutil.Process(each).as_dict()
                if debug is True:
                    print(proc)
                # Check to see if the process name is on the cmdline first
                # You HAVE to search thru each element of the cmdline since
                #   the program can accept arguments and they'll be here too!
                for part in proc['cmdline']:
                    if (pname.lower() in part.lower()) is True:
                        print("%s is running! Check PID %d" % (pname, each))
                        running_pid = each
                if running_pid == 1:
                    # The cmdline check didn't match (the sentinel is
                    #   1, set above), so now check the open files to
                    #   see if one of them is the procname; could
                    #   happen with debuggers
                    for ofile in proc['open_files']:
                        # Make sure we're not just seeing the open PID file
                        #   running process, otherwise we'll get confused
                        if debug is True:
                            print(ofile.path)
                        if ofile.path != found[i]:
                            if (pname.lower() in ofile.path.lower()) is True:
                                print("%s is running! Check PID %d" % (pname,
                                                                       each))
                                running_pid = each
            else:
                print("Stale PID %d found. Removing it." % (each))
                try:
                    os.remove(found[i])
                except OSError:
                    print("File %s was unremovable!" % (found[i]))

    return running_pid
