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

from importlib.resources import files
from os import listdir
from os.path import basename

import xmlschema as xmls


def findNamedSchema(schemaList, schemaDict, tname):
    """Find an XML schema by topic name.
    
    Searches for an XML schema definition matching the given topic name.
    First attempts exact match in schemaDict, then falls back to prefix
    matching across all available schemas.
    
    Args:
        schemaList: List of available schema names
        schemaDict: Dictionary mapping schema names to XMLSchema
            objects; a topic with versioned schemas maps to a
            {version tag: XMLSchema} dict instead (see schemaDicter)
        tname: Topic name to search for
    
    Returns:
        XMLSchema object, or a {version tag: XMLSchema} dict for a
        topic with versioned schemas (parserFlatPacket consumes that
        dict and tries each version in turn); None when no schema
        matches
    
    Note:
        If multiple schemas match the prefix, the first match is used
        and a warning is printed. If no match is found, returns None.

    Example::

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
    """Load and validate the XSD schema for a topic.

    Args:
        topicname: Topic name (the schema file must be
            <topicname>.xsd)
        packageName: Package holding the schemas. Defaults to
            'ligmos'
        basepath: Explicit path to the schema directory; None means
            the package's schemas/ directory. Defaults to None

    Returns:
        xmlschema.XMLSchema or None: The validated schema; None if
        the schema is missing or fails to load (the problem is
        printed).
    """
    # Put together the expected schema name
    if basepath is None:
        basepath = "schemas/"
        sn = basepath + topicname + '.xsd'
        sf = str(files(packageName).joinpath(sn))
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
    except OSError:
        print("Schema %s not found!" % (sf))
        return None


def checkSample(topicname, packageName="ligmos", basepath=None):
    """Read the sample XML for a topic (for testing/validation).

    Args:
        topicname: Topic name (the sample file must be
            <topicname>.xml)
        packageName: Package holding the samples. Defaults to
            'ligmos'
        basepath: Explicit path to the samples directory; None means
            the package's schemas/xmlsamples/ directory. Defaults to
            None

    Returns:
        str: The sample XML content; an empty string if the sample is
        missing or unreadable (the problem is printed).
    """
    # Put together the expected schema name
    if basepath is None:
        basepath = "schemas/xmlsamples/"
        sn = basepath + topicname + '.xml'
        sf = str(files(packageName).joinpath(sn))
    else:
        sf = basepath + topicname + '.xml'

    try:
        # Read the sample; if it doesn't exist or can't be read, the
        #   exception below makes us return '' to show that the sample
        #   didn't exist where it was expected
        xmlstr = ""
        with open(sf, 'r', encoding='utf-8') as f:
            xmlstr = f.read()
        return xmlstr
    except xmls.exceptions.XMLSchemaException:
        print("Problem with schema for topic %s!" % (topicname))
        return ""
    except (IOError, OSError):
        print("Sample for topic %s not found!" % (topicname))
        return ""


def schemaDicter(packageName="ligmos", schemaBasePath=None):
    """Load every XSD schema and organize them by topic name.

    Grab all of the schemas in the package directory and return
    a dict organized by topic name.

    Args:
        packageName: Package holding the schemas directory.
            Defaults to 'ligmos'
        schemaBasePath: Explicit path to the schema directory; None
            means the package's schemas/ directory. Defaults to None

    Returns:
        dict: topic name -> xmlschema.XMLSchema. A versioned schema
        (the final dot-separated part of the file name is
        "@tag_with_underscores", e.g. broker.topic.name.@v1_0_0.xsd)
        is stored as topic name -> {version tag: XMLSchema} instead.
        If a topic has both a plain schema and versioned ones, the
        plain schema is stored under the reserved version key
        'latest'. Versioned dicts have their keys in sorted order
        with 'latest' last, so a consumer that tries the versions in
        dict order gets a deterministic result.
    """
    sdict = {}

    if schemaBasePath is None:
        # Get the list of everything in the schema repo
        schemaBasePath = "schemas"
        allschemas = [e.name for e in files(packageName).joinpath(schemaBasePath).iterdir()]
    else:
        allschemas = listdir(schemaBasePath)

    for tsch in allschemas:
        spath = "%s/%s" % (schemaBasePath, tsch)
        schname = basename(tsch)

        # Strip the file extension off of it!
        # Only .xsd files are schemas; anything else gets skipped
        dirBail = False
        if schname.lower().endswith(".xsd"):
            schname = schname[:-4]
        else:
            dirBail = True

        # if schemaBasePath is None:
        #     if pkgr.resource_isdir('ligmos', spath):
        #         print("%s is a directory! Skipping it." % (tsch))
        #         dirBail = True
        # else:
        #     if isdir(spath):
        #         print("%s is a directory! Skipping it." % (tsch))
        #         dirBail = True

        if files(packageName).joinpath(spath).is_dir():
            print("%s is a directory! Skipping it." % (tsch))
            dirBail = True

        if dirBail is False:
            print("%s is a potential schema! Looking at it." % (schname))

            # If the final dot-separated part of the filename looks like
            #   "@vX_Y_Z" (e.g. "broker.topic.name.@v1_0_0.xsd") it's a
            #   versioned schema. We'll store it as a dict of versions.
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
                    # An "@"-prefixed tail with no underscore isn't a valid
                    #   version tag; treat it like a plain schema
                    origtag = schname
                    vtag = None
            else:
                origtag = schname
                vtag = None

            try:
                # Define the schema we'll use to convert datatypes
                sf = str(files(packageName).joinpath(spath))
                schema = xmls.XMLSchema(sf)
                # Deal with our multi-version case
                if vtag is not None:
                    print("Storing %s %s" % (origtag, vtag))
                    versionedSchema = {vtag: schema}
                    # Make sure that if we have a version tag, we don't
                    #   clobber something else already stored
                    if origtag in sdict:
                        existingEntry = sdict[origtag]
                        if not isinstance(existingEntry, dict):
                            # A plain (unversioned) schema for this topic
                            #   was stored first; keep it under the
                            #   reserved 'latest' key alongside the
                            #   versioned ones
                            existingEntry = {'latest': existingEntry}
                        existingEntry.update(versionedSchema)
                        sdict.update({origtag: existingEntry})
                    else:
                        sdict.update({origtag: versionedSchema})
                else:
                    print("Storing %s %s" % (origtag, schema))
                    if origtag in sdict and isinstance(sdict[origtag], dict):
                        # A versioned dict was stored for this topic
                        #   first; keep the plain schema alongside the
                        #   versions under the reserved 'latest' key
                        sdict[origtag]['latest'] = schema
                    else:
                        sdict.update({origtag: schema})
            except xmls.exceptions.XMLSchemaException as err:
                print("xmlschema error!")
                print(str(err))
                print("Schema for topic %s has been abandoned!" % (schname))
            except xmls.exceptions.ParseError as err:
                print("xmlschema error!")
                print(str(err))
                print("Schema for topic %s has been abandoned!" % (schname))

    # Make the iteration order of versioned topics deterministic:
    #   sorted version tags with the reserved 'latest' key last, so
    #   parserFlatPacket's try-in-order resolution doesn't depend on
    #   the filesystem listing order
    for topic in list(sdict):
        entry = sdict[topic]
        if isinstance(entry, dict):
            ordered = {k: entry[k] for k in sorted(k for k in entry
                                                   if k != "latest")}
            if "latest" in entry:
                ordered["latest"] = entry["latest"]
            sdict[topic] = ordered

    return sdict
