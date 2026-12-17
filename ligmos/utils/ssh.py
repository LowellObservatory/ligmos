# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Wed Jan 31 14:43:10 2018
#
#  @author: rhamilton

"""SSH connection wrapper.

Wraps paramiko for remote instrument access: host key handling,
authentication, command execution, and timed-out retries.
"""

import time
import socket

import paramiko
# from paramiko import SSHException, AuthenticationException

from . import multialarm


class SSHWrapper():
    """Paramiko SSH/SFTP wrapper for remote instrument access.

    Loads system host keys with AutoAddPolicy for unknown hosts,
    connects with retries under a multialarm.Timeout, and provides
    sendCommand for remote shell commands and getFile/putFile for
    SFTP transfers (each transfer bounded by its own timeout).
    """

    def __init__(self, host='', username='',
                 port=22, password='', retries=5, timeout=30.,
                 connectOnInit=True):
        """Initialize SSH wrapper with connection parameters.
        
        Sets up SSH client configuration and optionally establishes
        the initial connection.
        
        Args:
            host: Target hostname or IP address. Defaults to ''
            username: SSH username for authentication. Defaults to ''
            port: SSH port number. Defaults to 22
            password: SSH password for authentication. Defaults to ''
            retries: Number of connection retry attempts. Defaults to 5
            timeout: Connection timeout in seconds. Defaults to 30.0
            connectOnInit: Whether to establish connection immediately.
                Defaults to True
        
        Example:
            ssh = SSHWrapper('host.com', 'user', password='secret')
        """
        self.host = host
        self.username = username
        self.port = port
        self.passw = password
        self.retries = retries
        self.timeout = timeout

        # Paramiko stuff
        self.ssh = paramiko.SSHClient()
        self.ssh.load_system_host_keys()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.sftp = None

        if connectOnInit is True:
            self.connect()

    def connect(self, maxtime=60):
        """Establish SSH connection with retry logic.
        
        Attempts to connect to the remote host, retrying up to
        self.retries times with a fixed 3-second delay between
        attempts. Uses multialarm.Timeout to prevent the whole
        connect/retry process from hanging past maxtime.
        
        Args:
            maxtime: Maximum time to spend attempting connection
                in seconds. Defaults to 60
        """
        # Hardcoded wait/timeout of 10 seconds for SSH connection
        #   BUT, that timeout is pretty janky and doesn't always
        #   work or even timeout properly so that's why we have
        #   a multialarm.Timeout wrapper on everything here below
        sshitimeout = 10

        # Counter and flag related to retries
        ctries = 0
        self.success = False

        try:
            # Set a timer for the whole connect/retry process
            with multialarm.Timeout(id_="SSHConnTotal", seconds=maxtime):
                while ctries < self.retries and self.success is False:
                    try:
                        self.ssh.connect(self.host, port=self.port,
                                         username=self.username,
                                         password=self.passw,
                                         timeout=sshitimeout,
                                         banner_timeout=sshitimeout,
                                         auth_timeout=sshitimeout)
                        print("SSH connection to %s opened" % (self.host))
                        self.success = True
                    except socket.error as err:
                        # Using base socket class to try to catch all the
                        #   bad stuff that could go wrong...
                        #   paramiko documentation kinda sucks here.
                        print("SSH connection to %s failed!" % (self.host))
                        print(str(err))
                        print("Retry %d" % (ctries))
                        ctries += 1
                        if ctries >= self.retries:
                            self.ssh = None
                        else:
                            time.sleep(3)
        except multialarm.TimeoutError as err:
            # Only deal with our specific SSH timeout error
            if err.id_ == "SSHConnTotal":
                print(str(err))
                ctries += 1
                if ctries >= self.retries:
                    self.ssh = None
                else:
                    time.sleep(3)

    def closeConnection(self, timeout=3):
        """Close the SSH connection.
        
        Args:
            timeout: Maximum time to wait for connection close
                in seconds. Defaults to 3
        """
        try:
            with multialarm.Timeout(id_="SSHClose", seconds=timeout):
                if self.ssh is not None:
                    self.ssh.close()
        except multialarm.TimeoutError as err:
            if err.id_ == "SSHClose":
                self.ssh = None
                print("SSH connection close failed? WTF?")

    def openSFTP(self, timeout=30.):
        """Open an SFTP session on the SSH connection.
        
        Args:
            timeout: Maximum time to wait for SFTP session open
                in seconds. Defaults to 30.0
        """
        try:
            with multialarm.Timeout(id_="SFTPOpen", seconds=timeout):
                if self.ssh is not None:
                    self.sftp = self.ssh.open_sftp()
        except multialarm.TimeoutError as err:
            if err.id_ == "SFTPOpen":
                self.sftp = None
                print("Could not open SFTP connection")

    def closeSFTP(self, timeout=3.):
        """Close the SFTP session.
        
        Args:
            timeout: Maximum time to wait for SFTP session close
                in seconds. Defaults to 3.0
        """
        try:
            with multialarm.Timeout(id_="SFTPClose", seconds=timeout):
                if self.sftp is not None:
                    self.sftp.close()
                    self.sftp = None
        except multialarm.TimeoutError as err:
            if err.id_ == "SFTPClose":
                self.sftp = None
                print("Could not close SFTP connection")

    def getFile(self, lfile, rfile, timeout=120.):
        """Copy a file from the remote host to local (SFTP get).

        Args:
            lfile: Local destination path (filename must be included)
            rfile: Remote source path
            timeout: Seconds before the transfer is declared hung.
                Defaults to 120.0

        Returns:
            bool or None: True on success; False if the transfer
            timed out (the SFTP session is dropped); None if there is
            no active SFTP session.
        """
        try:
            with multialarm.Timeout(id_="SFTPXfer", seconds=timeout):
                if self.sftp is not None:
                    # Transfer the file from the remote to local locations
                    self.sftp.get(rfile, lfile)
                    return True
        except multialarm.TimeoutError as err:
            if err.id_ == "SFTPXfer":
                self.sftp = None
                print("File transfer took too long!")
                return False
        # No SFTP session: nothing to transfer
        return None

    def putFile(self, lfile, rfile, timeout=120.):
        """Copy a local file to the remote host over SFTP.

        From the Paramiko SFTP docs:

        Note that the filename should be included.
        Only specifying a directory may result in an error.

        Args:
            lfile: Local file path to send
            rfile: Remote file path to write to
            timeout: Transfer timeout in seconds (armed as a
                multialarm Timeout). Defaults to 120.

        Returns:
            bool or None: True on success; False when the transfer
            timed out (the SFTP session is then dropped); None when
            there is no SFTP session to transfer over.
        """
        try:
            with multialarm.Timeout(id_="SFTPXfer", seconds=timeout):
                if self.sftp is not None:
                    # Transfer the file from the local location to the remote
                    self.sftp.put(lfile, rfile)
                    return True
        except multialarm.TimeoutError as err:
            if err.id_ == "SFTPXfer":
                self.sftp = None
                print("File transfer took too long!")
                return False
        # No SFTP session: nothing to transfer
        return None

    def sendCommand(self, command, debug=False):
        """Execute a command on the remote host via SSH.
        
        Args:
            command: Shell command to execute
            debug: Whether to print command output line by line.
                Defaults to False
        
        Returns:
            tuple: (exit_status, stdout_data, stderr_data) where:
                - exit_status: Command exit code (None if no connection)
                - stdout_data: Standard output as string (None if no
                    connection)
                - stderr_data: An empty list on a live connection
                    (stderr is never read); None if no connection
        """
        ses, stdout_data, stderr_data = None, None, None
        if self.ssh:
            stdin, stdout, stderr = self.ssh.exec_command(command)
            # Close stdin since we're not using it
            stdin.close()

            # Just use the channel object in a simple way.
            #   Went through many itterations with buffered reads,
            #   all of which failed eventually in some obscure way.
            #   This is way easier for now and this should be visited
            #   if things start to drop out in the future.
            stdout_data = []
            # If stuff gets put onto stderr, it could block...I think.
            for line in stdout:
                if debug is True:
                    print(line)
                stdout_data.append(line)

            stdout_data = "".join(stdout_data)
            stderr_data = []
            ses = stdout.channel.exit_status

            stdout.close()
            stderr.close()
        else:
            # There is no automatic reconnect here; the caller must
            #   reconnect (self.connect()) and retry
            print("SSH connection not opened! Reconnect and retry.")

        return ses, stdout_data, stderr_data
