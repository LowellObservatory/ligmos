# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 9 May 2019
#
#  @author: rhamilton

"""Astronomical calculations and observing utilities.

This module provides astronomical calculations for observing,
including sun position, airmass, and observing site management.

Note:
    Requires the 'ephem' package for astronomical calculations.

Classes:
    observingSite: Observing site location and parameters
    solarsystemAngles: Solar system object calculations
"""


import ephem
import numpy as np
import pandas as pd
from pytz import timezone


class observingSite:
    """Observing site location and astronomical parameters.
    
    Represents a specific observatory location with pre-configured
    coordinates and elevation. Automatically calculates sun and moon
    positions for the site.
    
    Attributes:
        eObserver: ephem.Observer instance for the site
        sunmoon: solarsystemAngles instance with calculated positions
    """
    
    def __init__(self, sitename='ldt'):
        """Initialize observing site with predefined location.
        
        Args:
            sitename: Site identifier. Options: 'dlt', 'ldt', 'mesa',
                'marshill'. Defaults to 'ldt'
        
        Raises:
            NotImplementedError: If sitename is not recognized
        """
        self.eObserver = None
        self.sunmoon = None

        if sitename.lower() == 'dct' or sitename.lower() == 'ldt':
            # Remaking the observer here updates the time automagically for us.
            #   Could change the date/time manually, but this is fine for now.
            self.eObserver = ephem.Observer()
            self.eObserver.lat = '34.7443'
            self.eObserver.lon = '-111.4223'
            self.eObserver.elevation = 2361
            self.eObserver.name = "Lowell Discovery Telescope"

            # Go ahead and calculate all the angles/times we care about
            self.sunmoon = solarsystemAngles(self.eObserver)
        elif sitename.lower() == "mesa":
            self.eObserver = ephem.Observer()
            self.eObserver.lat = '35.096944'
            self.eObserver.lon = '-111.535833'
            self.eObserver.elevation = 2163
            self.eObserver.name = "Anderson Mesa"

            # Go ahead and calculate all the angles/times we care about
            self.sunmoon = solarsystemAngles(self.eObserver)
        elif sitename.lower() == "marshill":
            # Slipher basement windowsill
            self.eObserver = ephem.Observer()
            self.eObserver.lat = '35.202976'
            self.eObserver.lon = '-111.664855'
            self.eObserver.elevation = 2150
            self.eObserver.name = "Mars Hill"

            # Go ahead and calculate all the angles/times we care about
            self.sunmoon = solarsystemAngles(self.eObserver)
        else:
            print("UNKNOWN OBSERVATORY SITE! ABORTING.")
            raise NotImplementedError

    def toPandasDataFrame(self):
        """Convert site data to a pandas DataFrame.
        
        Creates a DataFrame with sun/moon observation data indexed
        by UTC timestamp.
        
        Returns:
            pandas.DataFrame: DataFrame with columns: sun, sunrise,
                nextsunrise, sunset, nextsunset, sun_dms, moon_dms,
                moonphase
        """
        colNames = ['sunrise', 'nextsunrise',
                    'sunset', 'nextsunset',
                    'sun_dms', 'moon_dms', 'moonphase']

        # Loop over these and make a dict as we go
        ddict = {}
        for col in colNames:
            entry = {col: getattr(self.sunmoon, col)}
            ddict.update(entry)

        # Thankfully, pyephem always uses UTC. So add that tzinfo just
        #   so we can compare stuff without warnings/exceptions later on
        index = self.eObserver.date.datetime()
        storageTZ = timezone('UTC')
        index = index.replace(tzinfo=storageTZ)

        return pd.DataFrame(data=ddict, index=[index])


class solarsystemAngles:
    """Solar system object position calculations.
    
    Computes astronomical positions and events for sun and moon
    relative to an observing site.
    
    Attributes:
        site: ephem.Observer instance for the observation location
        sun: ephem.Sun instance
        sun_alt: Sun altitude in degrees
        sun_dms: Sun position as degrees/minutes/seconds string
        sunrise: Current sunrise time
        nextsunrise: Next sunrise time
        sunset: Current sunset time
        nextsunset: Next sunset time
        moon: ephem.Moon instance
        moon_alt: Moon altitude in degrees
        moon_dms: Moon position as degrees/minutes/seconds string
        moonphase: Moon phase (0-1)
    """
    
    def __init__(self, obssite, autocalc=True):
        """Initialize solar system calculations for an observing site.
        
        Args:
            obssite: ephem.Observer instance for the location
            autocalc: Whether to automatically calculate positions.
                Defaults to True
        """
        self.site = obssite

        self.sun = ephem.Sun()
        self.sun_alt = None
        self.sun_dms = None
        self.sunrise = None
        self.nextsunrise = None
        self.sunset = None
        self.nextsunset = None

        self.moon = ephem.Moon()
        self.moon_alt = None
        self.moon_dms = None
        self.moonphase = None

        if autocalc is True:
            self.updateSunInfo()
            self.updateMoonInfo()

    def updateSunInfo(self):
        """Update sun position and event times for the observing site.
        
        Computes current sun altitude, rise/set times, and next
        rise/set events using the ephem library.
        """
        self.sun.compute(self.site)
        self.sun_alt = np.degrees(self.sun.alt)
        self.sun_dms = "%s" % self.sun.alt
        self.sunrise = self.sun.rise_time.datetime()
        self.nextsunrise = self.site.next_rising(self.sun).datetime()
        self.sunset = self.sun.set_time.datetime()
        self.nextsunset = self.site.next_setting(self.sun).datetime()

    def updateMoonInfo(self):
        """Update moon position and phase for the observing site.
        
        Computes current moon altitude and phase using the ephem library.
        """
        self.moon.compute(self.site)
        self.moon_alt = np.degrees(self.moon.alt)
        self.moon_dms = "%s" % self.moon.alt
        self.moonphase = self.moon.moon_phase
