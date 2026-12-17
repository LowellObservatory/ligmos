# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 15 16:58:53 2018
#
#  @author: rhamilton

"""Classes and functions used by any and all servants."""


import sys
import time
import signal
import datetime as dt

from . import ssh as mssh
from . import multialarm as malarms


class processDescription():
    """Class to collect function references and associated arguments.

    All attributes can be set during class instantiation and will be
    set to the specified values.  No checks are done for KeyErrors so it'll
    just make attributes all day.

    .. warning::
        ``**kwargs`` sent to processDescription as an argument
        are **different** than ``kwargs`` assigned to the attribute!
        The former allows setting all (and other) attributes of this class;
        the latter allows the sending of specific keyword arguments to
        ``func``!

    Args:
        **kwargs: Arbitrary keyword arguments.

    Attributes:
        func (:obj:`function`)
            Reference to the function that will be called with ``args``
            and ``kwargs`` specified in this class. Defaults to None.
        name (:obj:`str`)
            Identifier for the action. Defaults to ''.
        maxtime (:obj:`int`)
            Timeout (seconds) armed around ``func`` by instAction.
            Defaults to 60.
        timedelay (:obj:`int`)
            Time to sleep after ``func`` runs. Defaults to 0.
        needSSH (:obj:`bool`)
            Whether an SSH connection must be prepended to ``args``
            first. Defaults to False.
        args (:obj:`list`)
            Positional arguments to send along to ``func``.
        kwargs (:obj:`dict`)
            Keyword arguments to send along to ``func``.
    """
    def __init__(self, **kwargs):
        """Populate the action attributes from keyword arguments.

        Defaults are set for every attribute (func=None, name='',
        maxtime=60, timedelay=0., needSSH=False, args=[], kwargs={}),
        then each keyword argument overrides the matching attribute,
        so an action (a processDescription) can be fully described
        from a configuration section.

        Args:
            **kwargs: Attribute name to value mappings.
        """
        self.func = None
        self.name = ''
        self.maxtime = 60
        self.timedelay = 0.
        self.needSSH = False
        self.args = []
        self.kwargs = {}

        for each, val in kwargs.items():
            # print("Setting %s to %s" % (each, val))
            setattr(self, each, val)


class HowtoStopNicely():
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
        pidfile: Optional path to a PID sentinel file (the class
            neither reads nor deletes it; set it if your supervisor
            needs it). Defaults to None.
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
    def __init__(self):
        """Initialize signal handlers for graceful process termination.
        
        Registers signal handlers for SIGHUP, SIGINT, and SIGTERM.
        On Windows, SIGHUP registration is skipped as it's not available.
        
        Example:
            runner = HowtoStopNicely()
        """
        # Set up signal handling before anything else!
        self.pidfile = None
        self.halt = False
        # NOTE: SIGHUP doesn't exist on Windows!  Bah.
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

    # pylint: disable-next=unused-argument
    def signal_handler(self, signum, frame):
        """Actions to take after a signal is caught.

        Sets the ``halt`` attribute to True, allowing the calling function
        to know that someone wants it to stop.

        Args:
            signum: A signal number indicating which signal was received.
                See :obj:`signal` for details or in a terminal look
                at the output of ``kill -l``.
            frame: Stack frame of where the interrupt occurred.
        """
        # Python3's signal module is way nicer...
        try:
            print("Got %s; stopping..." % (signal.Signals(signum).name))
        except AttributeError:
            # Shouldn't ever really get here, but I'll handle it anyways
            print("Got signal num. %s; stopping..." % (signum))

        self.halt = True


def nicerExit(err=None):
    """Signal handling function to reset any logging and then exit.

    Assuming logging is set up, this handler will reset :obj:`sys.stdout` and
    :obj:`sys.stderr` back to their original values to allow output to the
    console rather then hidden away in a log.

    If ``err`` is specified then print that to the log, **then** reset
    :obj:`sys.stdout` and :obj:`sys.stderr`.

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


def printPreamble(p, idict):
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


def instAction(each, outertime=None):
    """Run a single processDescription action under its maxtime timeout.

    Calls each.func with each.args/each.kwargs inside a
    multialarm.Timeout armed with each.maxtime seconds. Elapsed-time
    diagnostics are printed, including time since the outer loop
    start when outertime is given.

    Args:
        each: A processDescription describing one action (func, args,
            kwargs, maxtime, name)
        outertime: Optional naive datetime of the outer loop start,
            used for the extra elapsed-time print. Defaults to None

    Returns:
        tuple: (ans, estop) -- the action's return value (None if it
        timed out), and a flag that is True when the TimeoutError
        came from the outer 'InstLoop' context, meaning the caller
        should stop looping.
    """
    ans = None
    estop = False
    # Set before the try so the finally's timing print can't hit an
    #   undefined variable if the timeout context manager fails
    astart = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    try:
        with malarms.Timeout(id_=each.name, seconds=each.maxtime):
            ans = each.func(*each.args,
                            **each.kwargs)
            # print(ans)
    except malarms.TimeoutError as e:
        # SHOULD put this on STDERR so Wadsworth can catch it and see...
        print("Raised TimeOut for " + e.id_)
        print(e)
        # Need a little extra care here since
        #   TimeOutError could be from InstLoop
        #   *or* each.func, so if we got the
        #   InstLoop exception, break out
        if e.id_ == "InstLoop":
            estop = True
        # print(ans)
    finally:
        rnow = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        print("Done with action, %f since start" %
              ((rnow - astart).total_seconds()))
        if outertime is not None:
            rnow = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
            print("%f since outer loop start" %
                  ((rnow - outertime).total_seconds()))

    return ans, estop


def instLooper(idict, runner, args, actions, updateArguments, baseYcmd,
               db=None, alarmtime=600):
    """Loop over the instruments and run each instrument's action set.

    Could bump the instrument loop out and back to the main calling
    function if we want to do stuff per-instrument rather than on
    all the instruments' results.

    Each instrument's actions run in order under a per-action maxtime
    timeout and a per-instrument alarmtime timeout; the loop breaks
    early when an action sees the outer 'InstLoop' timeout or
    runner.halt is set.

    Args:
        idict: Dict mapping instrument name to its configuration
            object (host, port, user, password, database, ...)
        runner: A HowtoStopNicely (or similar) whose ``halt`` flag is
            checked between instruments
        args: Parsed command line arguments (must have a ``debug``
            bool)
        actions: List of processDescription actions for this instrument set
        updateArguments: Callable (actions, iobj, args, baseYcmd,
            db=dbObj) returning the per-instrument action list
        baseYcmd: Base ycmd value handed to updateArguments
        db: Optional dict of database objects keyed by the
            instrument's ``database`` attribute. Defaults to None
        alarmtime: Per-instrument timeout in seconds. Defaults to 600

    Returns:
        list: The per-action answers for the last instrument
        processed (None where an action was not reached); an empty
        list when idict is empty.
    """
    allanswers = []
    for inst in idict:
        iobj = idict[inst]
        dbObj = None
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
            #   in case one instrument starts to hog the show
            startt = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)

            with malarms.Timeout(id_='InstLoop',
                                 seconds=alarmtime):
                # This will run through each action in turn
                for i, each in enumerate(cactions):
                    # If we need SSH, it's always the first
                    #   positional argument so add it
                    if each.needSSH is True:
                        # Open the SSH connection; SSHHandler
                        #   does all the hard stuff.
                        eSSH = mssh.SSHWrapper(host=iobj.host,
                                               port=iobj.port,
                                               username=iobj.user,
                                               timeout=60,
                                               password=iobj.password,
                                               connectOnInit=True)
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
                    #  a timeout intended for the whole
                    #  instrument actionset or just itself
                    if estop is True or runner.halt is True:
                        print("An emergency halt has been requested")
                        print("estop:", estop)
                        print("runner.halt", runner.halt)
                        print("issuing 'break'")
                        break
                    time.sleep(each.timedelay)

            # Check to see if someone asked us to quit
            if runner.halt is True:
                print("Quit inner instrument loop")
                print("issuing 'break'")
                break
            # Time to sleep between instruments
            print("Sleeping between instruments")
            time.sleep(5)
        except malarms.TimeoutError as err:
            print(str(err))
            print("%s took too long! Moving on." % (inst))

    return allanswers
