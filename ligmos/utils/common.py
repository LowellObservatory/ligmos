# -*- coding: utf-8 -*-
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
# Created on Thu Feb 15 16:58:53 2018
#
# @author: rhamilton

"""Classes and functions used by any and all servants."""

from __future__ import annotations

import sys
import time
import signal
import datetime as dt
from typing import Any, Dict, List, Optional

from . import ssh as mssh
from . import multialarm as malarms


class processDescription:
    """Container for function references and their execution parameters.
    
    This class encapsulates a function along with its arguments, timing
    information, and execution parameters. It's designed for use in
    scheduled or queued task execution systems where functions need to
    be called with specific arguments at specific times.
    
    All attributes can be set during class instantiation via keyword
    arguments. The class accepts arbitrary attributes without validation,
    allowing flexible configuration.
    
    Warning:
        The ``**kwargs`` passed to processDescription initialization
        are used to set instance attributes, which is **different** from
        the ``kwargs`` attribute that stores keyword arguments to pass
        to the function. The former configures the class instance;
        the latter configures the function call.
    
    Args:
        **kwargs: Arbitrary keyword arguments to set as instance attributes.
    
    Attributes:
        func: Reference to the function to be called
        name: Process name identifier
        maxtime: Maximum execution time in seconds (default: 60)
        timedelay: Time to sleep before calling func (default: 0.0)
        needSSH: Whether SSH connection is required (default: False)
        args: Positional arguments to pass to func (default: [])
        kwargs: Keyword arguments to pass to func (default: {})
        priority: Priority level for scheduling (unused by default)

    Example::

        def my_function(x, y):
            return x + y

        # Create process description with arguments
        proc = processDescription(
            func=my_function,
            args=[1, 2],
            timedelay=5,
            maxtime=30
        )

        # Execute the function
        result = proc.func(*proc.args)
    """

    def __init__(self, **kwargs: Any) -> None:
        """Initialize processDescription with function reference and arguments.
        
        Sets default values for all attributes, then updates with any
        provided keyword arguments.
        
        Args:
            **kwargs: Keyword arguments to set as instance attributes.
                Common attributes include func (function reference),
                name (process name), args (list of positional arguments),
                kwargs (dict of keyword arguments), timedelay (delay before
                execution), maxtime (maximum execution time), needSSH
                (whether SSH is required).

        Example::

            proc = processDescription(func=my_func, args=[1, 2, 3])
        """
        self.func: Optional[Any] = None
        self.name: str = ''
        self.maxtime: int = 60
        self.timedelay: float = 0.
        self.needSSH: bool = False
        self.args: List[Any] = []
        self.kwargs: Dict[str, Any] = {}

        for each in kwargs:
            # print("Setting %s to %s" % (each, kwargs[each]))
            setattr(self, each, kwargs[each])


class HowtoStopNicely:
    """Signal handler for graceful process termination.
    
    This class sets up signal handlers to catch termination signals
    (SIGHUP, SIGINT, SIGTERM) and sets a flag that allows the main
    process to exit cleanly. It's designed for long-running daemon
    processes that need to shut down gracefully.
    
    The class catches the following signals:
        - SIGHUP: Hangup signal (not available on Windows)
        - SIGINT: Interrupt signal (Ctrl+C)
        - SIGTERM: Termination signal
    
    Warning:
        The instantiating process must periodically check the ``halt``
        attribute and exit when it becomes True. The signal handler
        only sets the flag; it does not force termination.
    
    Attributes:
        pidfile: Path to the PID sentinel file. Must be set after
            initialization. Defaults to None.
        halt: Boolean flag indicating whether termination has been
            requested. Check this in your main loop. Defaults to False.
    
    Note:
        - ``kill PID`` sends SIGTERM, which is caught gracefully
        - ``kill -9`` (SIGKILL) cannot be caught and will force
          immediate termination
        - On Windows, SIGHUP is not available and will be skipped
    
    Example:
        import time
        from ligmos.utils.common import HowtoStopNicely
        
        runner = HowtoStopNicely()
        runner.pidfile = '/tmp/mypid.pid'
        
        while not runner.halt:
            # Do work
            time.sleep(1)
        
        # Clean shutdown
        print("Shutting down gracefully...")
    """

    def __init__(self) -> None:
        """Initialize signal handlers for graceful process termination.
        
        Registers signal handlers for SIGHUP, SIGINT, and SIGTERM.
        On Windows, SIGHUP registration is skipped as it's not available.
        
        Example:
            runner = HowtoStopNicely()
        """
        # Set up signal handling before anything else!
        self.pidfile: Optional[str] = None
        self.halt: bool = False
        # NOTE: SIGHUP doesn't exist on Windows! Bah.
        #
        # DEAL WITH THIS STUPID CRAP
        #
        try:
            signal.signal(signal.SIGHUP, self.signal_handler)
        except Exception as e:
            print(str(e))
            print("Are you on Windows?")
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

    def signal_handler(self, signum: int, frame: Any) -> None:
        """Actions to take after a signal is caught.

        Sets the ``halt`` attribute to True, allowing the calling function
        to know that someone wants it to stop.

        Args:
            signum: A signal number indicating which signal was recieved.
                See :obj:`signal` for details or in a terminal look
                at the output of ``kill -l``.
            frame: Stack frame of where the interrupt occured.
        """
        # Python3's signal module is way nicer...
        try:
            print("Got %s; stopping..." % (signal.Signals(signum).name))
        except AttributeError:
            # Shouldn't ever really get here, but I'll handle it anyways
            print("Got signal num. %s; stopping..." % (signum))

        self.halt = True


def nicerExit(err: Optional[Any] = None) -> None:
    """Signal handling function to reset any logging and then exit.

    Assuming logging is set up, this handler will reset :obj:`sys.stdout` and
    :obj:`sys.stderr` back to their original values to allow output to the
    console rather then hidden away in a log.

    If ``err`` is specified then print that to the log, **then** reset
    :obj:`sys.stdout` and :mod:`obj.stderr`.

    Args:
        err: Could be either Exception or str data type, depending on how
            it is called. Defaults to None, indicating a clean exit.
            If it is not None, then :func:`sys.exit` will be called with
            ``-1`` and a traceback might ensue, depending on your settings.
    """
    cond = 0
    if err is not None:
        print("FATAL ERROR: %s" % (str(err)))
        cond = -1

    # Returning STDOUT and STDERR to the console/whatever
    sys.stdout = sys.__stdout__
    sys.stderr = sys.__stderr__

    sys.exit(cond)


def printPreamble(p: int, idict: Dict[str, Any]) -> None:
    """Print process preamble information.

    Helps to put context on when things are stopped/started/restarted.

    Args:
        p: Process ID
        idict: Instrument dictionary
    """
    # Helps to put context on when things are stopped/started/restarted
    print("Current PID: %d" % (p))

    # Preamble/contextual messages before we really start
    print("Beginning to monitor the following hosts:")
    print("%s\n" % (' '.join(idict.keys())))
    print("Starting the infinite loop.")
    print("Kill PID %d to stop it." % (p))


def instAction(each: processDescription,
               outertime: Optional[dt.datetime] = None) -> tuple:
    """Execute a single action with timeout handling.

    Args:
        each: processDescription instance
        outertime: Outer loop start time. Defaults to None

    Returns:
        Tuple of (result, estop) where estop indicates emergency stop
    """
    ans = None
    estop = False
    try:
        with malarms.Timeout(id_=each.name, seconds=each.maxtime):
            astart = dt.datetime.utcnow()
            ans = each.func(*each.args, **each.kwargs)
            # print(ans)
    except malarms.TimeoutError as e:
        # SHOULD put this on STDERR so Wadsworth can catch it and see...
        print("Raised TimeOut for " + e.id_)
        print(e)
        # Need a little extra care here since
        # TimeOutError could be from InstLoop
        # *or* each.func, so if we got the
        # InstLoop exception, break out
        if e.id_ == "InstLoop":
            estop = True
        # print(ans)
    finally:
        rnow = dt.datetime.utcnow()
        print("Done with action, %f since start" %
              ((rnow - astart).total_seconds()))
        if outertime is not None:
            rnow = dt.datetime.utcnow()
            print("%f since outer loop start" %
                  ((rnow - outertime).total_seconds()))

    return ans, estop


def instLooper(idict: Dict[str, Any], runner: HowtoStopNicely,
               args: Any, actions: Any, updateArguments: Any,
               baseYcmd: Any, db: Optional[Any] = None,
               alarmtime: int = 600) -> List[Any]:
    """Loop through instruments and execute actions.

    Could bump the instrument loop out and back to the main calling function
    if we want to do stuff per-instrument rather than on all the instruments'
    results.

    Args:
        idict: Instrument dictionary
        runner: Signal handler instance
        args: Command line arguments
        actions: List of actions to execute
        updateArguments: Function to update arguments
        baseYcmd: Base YAML command
        db: Database connection. Defaults to None
        alarmtime: Timeout in seconds. Defaults to 600

    Returns:
        List of answers from all actions
    """
    for inst in idict:
        iobj = idict[inst]

        if db is not None:
            # Get the correct database object for this particular inst
            try:
                dbtab = iobj.database
                dbObj = db[dbtab]
            except AttributeError:
                print("Database tag not found for section %s!" % (inst))
                dbObj = None
            except KeyError:
                print("Database tag %s not specified!" % (dbtab))
                dbObj = None

            # Update all function arguments with new iobj
            cactions = updateArguments(actions, iobj, args, baseYcmd, db=dbObj)

            # Pre-fill our expected answers so we can see fails
            allanswers = [None]*len(cactions)

            if args.debug is True:
                print("\n%s" % ("=" * 11))
                print("Instrument: %s" % (inst))
            try:
                # Arm an alarm that will stop this inner section
                # in case one instrument starts to hog the show
                startt = dt.datetime.utcnow()

                with malarms.Timeout(id_='InstLoop', seconds=alarmtime):
                    # This will run through each action in turn
                    for i, each in enumerate(cactions):
                        # If we need SSH, it's always the first
                        # positional argument so add it
                        if each.needSSH is True:
                            # Open the SSH connection; SSHHandler
                            # does all the hard stuff.
                            eSSH = mssh.SSHWrapper(
                                host=iobj.host,
                                port=iobj.port,
                                username=iobj.user,
                                timeout=60,
                                password=iobj.password,
                                connectOnInit=True
                            )
                            each.args = [eSSH] + each.args
                        else:
                            eSSH = None

                        if args.debug is True:
                            print("Calling %s" % (str(each.func)))

                        # Perform the action
                        ans, estop = instAction(each, outertime=startt)
                        print("ans:", ans)
                        print("estop:", estop)

                        # If it actually worked, close the connection
                        if eSSH is not None:
                            eSSH.closeConnection()

                        # Save the result if there was one
                        allanswers[i] = ans

                        # Check to see if the action caught
                        # a timeout intended for the whole
                        # instrument actionset or just itself
                        if estop is True or runner.halt is True:
                            print("An emergency halt has been requested")
                            print("estop:", estop)
                            print("runner.halt", runner.halt)
                            print("issuing 'break'")
                            break
                        else:
                            time.sleep(each.timedelay)

                # Check to see if someone asked us to quit
                if runner.halt is True:
                    print("Quit inner instrument loop")
                    print("issuing 'break'")
                    break
                else:
                    # Time to sleep between instruments
                    print("Sleeping between instruments")
                    time.sleep(5)
            except malarms.TimeoutError as err:
                print(str(err))
                print("%s took too long! Moving on." % (inst))

    return allanswers
