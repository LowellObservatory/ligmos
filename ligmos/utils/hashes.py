# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Feb 15 16:51:38 2018
#
#  @author: rhamilton


import io
import csv

from os.path import basename

try:
    # This one should always work (Python std module)
    import hashlib
    # This one might fail
    import xxhash
except ImportError:
    xxhash = None


def hashfunc(fname, bsize=2**25, htype='xx64', debug=False):
    """Compute hash of a file using specified algorithm.
    
    Computes the hash of a file by reading it in blocks to handle
    large files efficiently. Supports multiple hash algorithms including
    xxHash (fastest), SHA-1, MD5, and SHA-2/SHA-3 family.
    
    Args:
        fname: Path to the file to hash
        bsize: Block size in bytes for reading file. Larger values
            may be faster for large files. Defaults to 2**25 (32MB)
        htype: Hash algorithm to use. Options:
            - 'xx64': xxHash 64-bit (default, fastest)
            - 'sha1': SHA-1
            - 'md5': MD5
            - 'sha256': SHA-256
            - 'sha512': SHA-512
            - 'sha3_256': SHA-3 256-bit
            - 'sha3_512': SHA-3 512-bit
            Defaults to 'xx64'
        debug: Print debug information about hash algorithm selection.
            Defaults to False
    
    Returns:
        str: Hexadecimal hash string
    
    Raises:
        FileNotFoundError: If fname does not exist
        IOError: If file cannot be read
    
    Example:
        >>> hash = hashfunc('/path/to/file.txt')
        >>> print(hash)
        'a1b2c3d4...'
        
        >>> hash = hashfunc('/path/to/file.txt', htype='sha256')
    """
    if htype.lower() == 'xx64':
        if xxhash is not None:
            hasher = xxhash.xxh64()
        else:
            if debug is True:
                print("XX64 hash unavailable; falling back to sha1")
            hasher = hashlib.sha1()
    # SHA1
    elif htype.lower() == 'sha1':
        hasher = hashlib.sha1()
    # Strongly discouraged
    elif htype.lower() == 'md5':
        hasher = hashlib.md5()
    # SHA-2 family
    elif htype.lower() == 'sha256':
        hasher = hashlib.sha256()
    elif htype.lower() == 'sha512':
        hasher = hashlib.sha512()
    # SHA-3 family (pylint might complain here, ignore it)
    elif htype.lower() == 'sha3_256':
        hasher = hashlib.sha3_256
    elif htype.lower() == 'sha3_512':
        hasher = hashlib.sha3_512
    else:
        if debug is True:
            print("Unknown hash: %s; using sha1" % (htype))
        hasher = hashlib.sha1()

    # Actually compute the hash one chunk (of size blocksize) at a time
    #   to be gentler on memory usage for big files
    with io.open(fname, mode="rb") as fd:
        for chunk in iter(lambda: fd.read(bsize), b''):
            hasher.update(chunk)

    return hasher


def readHashFile(hfname, debug=False, basenamed=False):
    """Read hash values from a CSV file.
    
    Reads a CSV file containing filename,hash pairs and returns
    them as a dictionary. Useful for comparing computed hashes
    against stored values.
    
    Args:
        hfname: Path to the CSV hash file
        debug: Print debug messages. Defaults to False
        basenamed: If True, use only the basename (filename without
            path) as dictionary keys. Defaults to False
    
    Returns:
        dict: Dictionary mapping filenames to hash values.
            Empty dict if file cannot be read.
    
    Example:
        # Read hashes from file.csv
        hashes = readHashFile('file.csv')
        # Returns: {'file1.txt': 'a1b2c3...', 'file2.txt': 'd4e5f6...'}
        
        # Use basenames as keys
        hashes = readHashFile('file.csv', basenamed=True)
    """
    if debug is True:
        print("Reading %s " % (hfname))

    dat = {}
    try:
        with open(hfname, 'r') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if basenamed is True:
                    cdict = {basename(row[0]): row[1]}
                else:
                    cdict = {row[0]: row[1]}
                dat.update(cdict)
    except IOError as err:
        if debug is True:
            print("%s" % (err))
        dat = {}

    return dat


def writeHashFile(mdict, hfname, debug=False):
    """Write hash values to a CSV file.
    
    Writes a dictionary of filename:hash pairs to a CSV file.
    Creates the file if it doesn't exist, overwrites if it does.
    
    Args:
        mdict: Dictionary mapping filenames to hash values.
            Keys are filenames, values are hash strings.
        hfname: Path to the output CSV file
        debug: Print debug messages. Defaults to False
    
    Returns:
        None
    
    Example:
        # Write hashes to file
        hashes = {'file1.txt': 'a1b2c3...', 'file2.txt': 'd4e5f6...'}
        writeHashFile(hashes, 'hashes.csv')
        
        # File format:
        # file1.txt,a1b2c3...
        # file2.txt,d4e5f6...
    """
    try:
        with open(hfname, 'w') as csvfile:
            writer = csv.writer(csvfile)
            # Check for a potentially empty directory, and empty file list
            if len(mdict) != 0:
                for item in mdict.keys():
                    writer.writerow([item, mdict[item]])
            else:
                return False
        return True
    except IOError as err:
        if debug is True:
            print("%s" % (err))
        return False
