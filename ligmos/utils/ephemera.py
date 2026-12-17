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

This module provides astronomical calculations for observatory operations,
including sun and moon positions, rise/set times, and observing site
management. It wraps the PyEphem library for precise astronomical
computations.

Note:
    Requires the 'ephem' package (PyEphem) for astronomical calculations.
    Install with: pip install ephem

Classes:
    observingSite: Encapsulates observing site location and parameters
    solarsystemAngles: Computes sun and moon positions and events

Example:
    from ligmos.utils.ephemera import observingSite
    
    # Create observing site for Lowell Discovery Telescope
    site = observingSite('ldt')
    
    # Get sun position
    sun_alt = site.sunmoon.sun_alt
    sunrise = site.sunmoon.sunrise
    
    # Convert to pandas DataFrame
    df = site.toPandasDataFrame()
"""


import ephem
import numpy as np
import pandas as pd
from pytz import timezone


class observingSite():
    """Observing site location and astronomical parameters.
    
    Represents a specific observatory location with pre-configured
    geographic coordinates and elevation. Automatically calculates
    sun and moon positions, rise/set times, and other astronomical
    events for the site.
    
    Predefined sites:
        - 'ldt' or 'dlt': Lowell Discovery Telescope (34.7443N, 111.4223W)
        - 'mesa': Anderson Mesa (35.0969N, 111.5358W)
        - 'marshill': Mars Hill, Flagstaff (35.2030N, 111.6649W)
    
    Attributes:
        eObserver: ephem.Observer instance configured for the site
        sunmoon: solarsystemAngles instance with current sun/moon data
    
    Example:
        site = observingSite('ldt')
        print(f"Sun altitude: {site.sunmoon.sun_alt:.2f} degrees")
    """
    def __init__(self, sitename='ldt'):
        """Initialize observing site with predefined location.
        
        Creates an ephem.Observer for the specified site and calculates
        initial sun and moon positions.
        
        Args:
            sitename: Site identifier string. Valid options are:
                - 'ldt' or 'dlt': Lowell Discovery Telescope
                - 'mesa': Anderson Mesa
                - 'marshill': Mars Hill, Flagstaff
                Defaults to 'ldt'
        
        Raises:
            NotImplementedError: If sitename is not a recognized site
        
        Example:
            ldt_site = observingSite('ldt')  # Lowell Discovery Telescope
            mesa_site = observingSite('mesa')  # Anderson Mesa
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
        """Convert astronomical data to a pandas DataFrame.
        
        Packages current sun and moon observation data into a pandas
        DataFrame indexed by UTC timestamp. Useful for time-series
        analysis and archival storage.
        
        Returns:
            pandas.DataFrame: DataFrame with columns:
                - sunrise: Current sunrise time
                - nextsunrise: Next sunrise time
                - sunset: Current sunset time
                - nextsunset: Next sunset time
                - sun_dms: Sun position (degrees/minutes/seconds)
                - moon_dms: Moon position (degrees/minutes/seconds)
                - moonphase: Moon phase (0.0 to 1.0)
        
        Example:
            site = observingSite('ldt')
            df = site.toPandasDataFrame()
            print(df.columns)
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


class solarsystemAngles():
    """Solar system object position calculations.
    
    Computes astronomical positions, rise/set times, and other events
    for the sun and moon relative to a specific observing site. Uses
    the PyEphem library for precise astronomical calculations.
    
    Attributes:
        site: ephem.Observer instance for the observation location
        sun: ephem.Sun instance for calculations
        sun_alt: Sun altitude in degrees
        sun_dms: Sun position as degrees/minutes/seconds string
        sunrise: Most recent sunrise time (UTC)
        nextsunrise: Next sunrise time (UTC)
        sunset: Most recent sunset time (UTC)
        nextsunset: Next sunset time (UTC)
        moon: ephem.Moon instance for calculations
        moon_alt: Moon altitude in degrees
        moon_dms: Moon position as degrees/minutes/seconds string
        moonphase: Moon phase as fraction (0.0=new, 1.0=full)
    
    Example:
        import ephem
        site = ephem.Observer()
        site.lat = '34.7443'
        site.lon = '-111.4223'
        
        angles = solarsystemAngles(site)
        print(f"Moon phase: {angles.moonphase:.2f}")
    """
    def __init__(self, obssite, autocalc=True):
        """Initialize solar system calculations for an observing site.
        
        Sets up sun and moon objects and optionally computes initial
        positions and events.
        
        Args:
            obssite: ephem.Observer instance defining the observation
                location with latitude, longitude, and elevation
            autocalc: Whether to automatically calculate sun and moon
                positions on initialization. Defaults to True
        
        Example:
            observer = ephem.Observer()
            observer.lat = '34.7443'
            angles = solarsystemAngles(observer)  # Auto-calculates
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
        
        Recomputes the sun's current altitude, azimuth, rise time,
        set time, and next rise/set events based on the observer's
        current date/time and location.
        
        Updates:
            - sun_alt: Sun altitude in degrees
            - sun_dms: Sun position as DMS string
            - sunrise: Most recent sunrise time
            - nextsunrise: Next sunrise time
            - sunset: Most recent sunset time
            - nextsunset: Next sunset time
        
        Example:
            import datetime
            site = observingSite('ldt')
            # ephem expects a naive (no tzinfo) UTC datetime
            now = datetime.datetime.now(datetime.timezone.utc)
            site.eObserver.date = now.replace(tzinfo=None)
            site.sunmoon.updateSunInfo()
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
        
        Recomputes the moon's current altitude, azimuth, and phase
        based on the observer's current date/time and location.
        
        Updates:
            - moon_alt: Moon altitude in degrees
            - moon_dms: Moon position as DMS string
            - moonphase: Moon phase (0.0 = new, 1.0 = full)
        
        Example:
            site = observingSite('ldt')
            site.sunmoon.updateMoonInfo()
            print(f"Moon phase: {site.sunmoon.moonphase:.2f}")
        """
        self.moon.compute(self.site)
        self.moon_alt = np.degrees(self.moon.alt)
        self.moon_dms = "%s" % self.moon.alt
        self.moonphase = self.moon.moon_phase
