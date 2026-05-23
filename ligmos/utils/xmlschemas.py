# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 16 Aug 2021
#
#  @author: rhamilton

"""XML schema validation utilities.

This module provides XML schema validation functions using xmlschema
library for validating message formats.
"""

from os import listdir
from os.path import isdir, basename

import xmlschema as xmls
import pkg_resources as pkgr


def findNamedSchema(schemaList, schemaDict, tname):
    """Find an XML schema by topic name.
    
    Searches for an XML schema definition matching the given topic name.
    First attempts exact match in schemaDict, then falls back to prefix
    matching across all available schemas.
    
    Args:
        schemaList: List of available schema names
        schemaDict: Dictionary mapping schema names to XMLSchema objects
        tname: Topic name to search for
    
    Returns:
        XMLSchema object if found, None otherwise
    
    Note:
        If multiple schemas match the prefix, the first match is used
        and a warning is printed. If no match is found, returns None.
    
    Example:
        schema = findNamedSchema(schema_list, schema_dict, 'instrument.status')
        if schema:
            schema.validate(data)
    """
    print("schemaList: ", schemaList)
    print("schemaDict: ", schemaDict)
    print("tname: ", tname)
    try:
        schema = schemaDict[tname]
    except KeyError:
        # If we didn't get it right on the first try, fall
        #   back to a full search of the schemas using the
        #   current tname as a prefix. Eventually this can
        #   be optimized at initialization to make a map of
        #   topic names to schemas/parsers once instead of
        #   every single time, but that's 2.0 talk.
        schema = [e for e in schemaList if tname.lower().startswith(e)]

        # Some last minute checks
        if schema == []:
            print("WARNING - No schema found!")
            schema = None
        else:
            # If there are multiple results, warn about it
            #   but then just take the first
            if len(schema) > 1:
                print("WARNING - Multiple matching schemas!")
                print(schema)

            schemaSelected = schema[0]
            schema = schemaDict[schemaSelected]

    print("Schema found:", schema)

    return schema


def checkSchema(topicname, packageName="ligmos", basepath=None):
    """Load and validate an XML schema for a topic.
    
    Loads an XML Schema Definition (XSD) file for validating messages
    of a specific topic type. The schema file is expected to be located
    in the package's schemas directory.
    
    Args:
        topicname: Name of the topic (without .xsd extension)
        packageName: Package containing the schema. Defaults to 'ligmos'
        basepath: Optional custom base path for schemas. If None,
            uses package resource path. Defaults to None
    
    Returns:
        xmlschema.XMLSchema: Loaded schema object if successful,
            None if schema file not found or invalid
    
    Raises:
        xmlschema.XMLSchemaException: If schema file is malformed
    
    Example:
        schema = checkSchema('instrument.status')
        if schema:
            schema.validate(message_data)
    """
    # Put together the expected schema name
    if basepath is None:
        basepath = "schemas/"
        sn = basepath + topicname + '.xsd'
        sf = pkgr.resource_filename(packageName, sn)
    else:
        sf = basepath + topicname + '.xsd'

    try:
        # Define the schema we'll use to convert datatypes. If it doesn't
        #   exist, catch the exception and return 'None' to show that
        #   the schema didn't exist where it was expected
        schema = xmls.XMLSchema(sf)
        return schema
    except xmls.exceptions.XMLSchemaException as err:
        print("Problem with schema for topic %s!" % (topicname))
        print(str(err))
        return None
    except OSError as err:
        print("Schema %s not found!" % (sf))
        return None


def checkSample(topicname, packageName="ligmos", basepath=None):
    """Load an XML sample file for a topic.
    
    Reads an XML sample/instance file for a specific topic from the
    package's sample directory. Useful for testing schema validation
    or providing example data.
    
    Args:
        topicname: Name of the topic (without .xml extension)
        packageName: Package containing the sample. Defaults to 'ligmos'
        basepath: Optional custom base path for samples. If None,
            uses package resource path. Defaults to None
    
    Returns:
        str: XML file contents as string, or empty string if not found
    
    Example:
        sample_xml = checkSample('instrument.status')
        if sample_xml:
            schema.validate(sample_xml)
    """
    # Put together the expected schema name
    if basepath is None:
        basepath = "schemas/xmlsamples/"
        sn = basepath + topicname + '.xml'
        sf = pkgr.resource_filename(packageName, sn)
    else:
        sf = basepath + topicname + '.xml'

    try:
        # Define the schema we'll use to convert datatypes. If it doesn't
        #   exist, catch the exception and return 'None' to show that
        #   the schema didn't exist where it was expected
        xmlstr = ""
        with open(sf, 'r') as f:
            xmlstr = f.read()
        return xmlstr
    except xmls.exceptions.XMLSchemaException:
        print("Problem with schema for topic %s!" % (topicname))
        return ""
    except (IOError, OSError):
        print("Sample for topic %s not found!" % (topicname))
        return ""


def schemaDicter(packageName="ligmos", schemaBasePath=None):
    """
    Grab all of the schemas in the package directory and return
    a dict organized by topic name.
    """
    sdict = {}

    if schemaBasePath is None:
        # Get the list of everything in the schema repo
        schemaBasePath = "schemas"
        allschemas = pkgr.resource_listdir(packageName, schemaBasePath)
    else:
        allschemas = listdir(schemaBasePath)

    for tsch in allschemas:
        spath = "%s/%s" % (schemaBasePath, tsch)
        schname = basename(tsch)

        # Strip the file extension off of it!
        if schname.lower().endswith(".xsd"):
            schname = schname[:-4]
            dirBail = False

        # if schemaBasePath is None:
        #     if pkgr.resource_isdir('ligmos', spath):
        #         print("%s is a directory! Skipping it." % (tsch))
        #         dirBail = True
        # else:
        #     if isdir(spath):
        #         print("%s is a directory! Skipping it." % (tsch))
        #         dirBail = True

        if pkgr.resource_isdir(packageName, spath):
            print("%s is a directory! Skipping it." % (tsch))
            dirBail = True

        if dirBail is False:
            print("%s is a potential schema! Looking at it." % (schname))

            # Try to peel off a version tag, if there is one. It needs to be a
            #   very specific format!
            # broker.topic.name.vX-Y-Z.xsd
            schparts = schname.split(".")
            # if it starts with "@" AND also has underscores, it's probably
            #   a tag.  It's dumb but it works for now. Could be improved.
            if schparts[-1].startswith("@"):
                #print("Likely versioned schema found!")
                if "_" in schparts[-1]:
                    # We want to skip the delimiter ("@") so start at pos. 1
                    #  for the actual tag, and go to pos. -2 for the name
                    #  since we're no longer splitting cleanly on "."
                    vtag = schparts[-1][1:]
                    origtag = schname[:-len(vtag)-2]
                    # Some more transformations to clean it up to what should
                    #   be in the packets themselves
                    vtag = vtag.replace("_", ".")
                    #print("Schema: %s\nTag: %s" % (origtag, vtag))
            else:
                origtag = schname
                vtag = None

            try:
                # Define the schema we'll use to convert datatypes
                sf = pkgr.resource_filename(packageName, spath)
                schema = xmls.XMLSchema(sf)
                # Deal with our multi-version case
                if vtag is not None:
                    print("Storing %s %s" % (origtag, vtag))
                    versionedSchema = {vtag: schema}
                    # Make sure that if we have a version tag, we don't
                    #   clobber something else already stored
                    if origtag in sdict.keys():
                        existingEntry = sdict[origtag]
                        existingEntry.update(versionedSchema)
                        sdict.update({origtag: existingEntry})
                    else:
                        sdict.update({origtag: versionedSchema})
                else:
                    print("Storing %s %s" % (origtag, schema))
                    sdict.update({origtag: schema})
            except xmls.exceptions.XMLSchemaException as err:
                print("xmlschema error!")
                print(str(err))
                print("Schema for topic %s has been abandoned!" % (schname))
            except xmls.etree.ParseError as err:
                print("xmlschema error!")
                print(str(err))
                print("Schema for topic %s has been abandoned!" % (schname))

    return sdict
