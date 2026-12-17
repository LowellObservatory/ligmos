# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 6 Mar 2018
#
#  @author: rhamilton


"""CPU and memory monitoring utilities.

This module provides functions for monitoring system resources
including process lookup, load averages, CPU usage, and memory stats.

Functions:
    find_procs_by_name: Find processes by name
    checkProcess: Check if process is running
    checkLoadAvgs: Get system load averages
    checkCPUusage: Get CPU usage percentage
    checkMemStats: Get memory statistics
"""
import os
import datetime as dt

import psutil


def find_procs_by_name(name, ignore=None):
    """Find processes by name.

    Args:
        name: Process name to search for (matched against process
            name, exe basename, or any cmdline argv basename)
        ignore: List of names to exclude from the results; a matching
            process is skipped even if it also matches name.
            Defaults to None, which uses the built-in list
            ['yvette.py', 'alfred.py', 'wadsworth.py']

    Returns:
        list: psutil.Process objects for every matching process
    """
    if ignore is None:
        ignore = ['yvette.py', 'alfred.py', 'wadsworth.py']

    ls = []
    for p in psutil.process_iter(attrs=["name", "exe", "cmdline"]):
        skip = False
        try:
            _name = p.info['name']
            cmd = p.info['cmdline']
            exe = _name = p.info['exe']
            exe = p.exe()
        except (psutil.AccessDenied, psutil.ZombieProcess):
            skip = True
        except psutil.NoSuchProcess:
            skip = True

        if cmd is None:
            skip = True

        if skip is False:
            # Layer 1 check
            chk = False
            chk = name in [os.path.basename(each) for each in cmd]

            # Layer 2 checks
            chk2 = False
            for ig in ignore:
                chk2 = ig in [os.path.basename(each.lower()) for each in cmd]
                if chk2 is True:
                    chk = False

            if name == _name or\
               chk is True or\
               os.path.basename(exe) == name:
                ls.append(p)
    return ls


def checkProcess(name='lois'):
    """Look up running processes by name, with host diagnostics.

    Args:
        name: Process name to search for (psutil name or basename of
            the executable). The string 'none' (case-insensitive)
            means no search -- only the host info is returned.
            Defaults to 'lois'

    Returns:
        dict: Host info (boottime, hostname) plus a 'PIDS' entry:
        a dict keyed by PID with pid, cmdline, createtime, age
        (seconds), exe, name, num_fds, num_threads, ppid, status,
        terminal, and username for each matching process;
        {'ProcessNotFound': True}
        if a name was searched but nothing matched; None if no name
        was searched.
    """
    fpdict = {}
    piddict = {}

    boottime = psutil.boot_time()
    host = os.uname()[1]
    fpdict.update({'boottime': boottime})
    fpdict.update({'hostname': host})

    # Check to see if the name is [N,n]one indicating we really didn't want
    #   to search for anything. Can't depend on NoneType since it could
    #   be a remote request from Wadsworth or Alfred.
    if name.lower() == 'none':
        name = None

    ts = dt.datetime.now().timestamp()
    # tsu = dt.datetime.utcnow().timestamp()

    if name is not None:
        fprocs = find_procs_by_name(name)
        for p in fprocs:
            # Make sure this process still is what we think and it didn't die
            #   by the time we get down here to check on stuff.
            if p.is_running() is True:
                pd = p.as_dict()
                rd = {'cmdline': pd['cmdline'],
                      'createtime': pd['create_time'],
                      # THIS IS PRETTY WEIRD.
                      #   Docs say that 'create_time' is in UTC...BUT
                      #   tsu - pd['create_time']
                      #   is OFF by the UTC offset. WTF.
                      # Using local time to compensate for now.
                      'age': ts - pd['create_time'],
                      'exe': pd['exe'],
                      'name': pd['name'],
                      'num_fds': pd['num_fds'],
                      'num_threads': pd['num_threads'],
                      'pid': pd['pid'],
                      'ppid': pd['ppid'],
                      'status': pd['status'],
                      'terminal': pd['terminal'],
                      'username': pd['username']}
                piddict.update({p.pid: rd})
        if not piddict:
            # This means we didn't find anything, but tried, so panic
            piddict = {"ProcessNotFound": True}
    else:
        # If we didn't give a name, then we couldn't have failed. Perfection.
        piddict = None

    fpdict.update({"PIDS": piddict})

    return fpdict


def checkLoadAvgs():
    """Get system load averages.

    Returns:
        Dict with 1, 5, and 15 minute load averages
    """
    res = os.getloadavg()
    ans = {'Avg1Min': res[0],
           'Avg5Min': res[1],
           'Avg15Min': res[2]}

    return ans


def checkCPUusage():
    """Get CPU usage percentage.

    Returns:
        Dict with CPU usage statistics
    """
    # NOTE: interval MUST be > 0.1s otherwise it'll give garbage results
    res = psutil.cpu_times_percent(interval=1.0)

    # At this point res is a namedtuple type, so we need to dance a little bit
    #   (_asdict() is a builtin method and _fields is a builtin property)
    ans = {}
    rd = res._asdict()
    for each in res._fields:
        ans.update({each: rd[each]})

    return ans


def checkMemStats():
    """Get memory statistics.

    Returns:
        dict: psutil virtual_memory fields with byte values converted
        to GiB; the 'percent' entry is overwritten with the unitless
        available/total fraction.
    """
    res = psutil.virtual_memory()

    # See above; same dance routine
    ans = {}
    rd = res._asdict()
    for each in res._fields:
        # Just go ahead and put the values from bytes to GiB
        ans.update({each: rd[each]/1024./1024./1024.})

    # One last one to help plotting
    ans.update({"percent": ans["available"]/ans["total"]})

    return ans
