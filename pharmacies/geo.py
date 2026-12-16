"""
Geospatial helpers using the Haversine formula.

Why Haversine?
It computes great-circle distance in kilometers between two (lat, lng) points
in pure Python — zero external GIS libraries needed for local SQLite dev.
When moving to PostgreSQL + PostGIS in production, only this module needs
to be updated to use ST_DWithin / Distance queries.
"""

import math

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1, lng1, lat2, lng2):
    """Return distance in kilometers between two GPS coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(EARTH_RADIUS_KM * c, 2)


def attach_distances_and_filter(pharmacies, lat=None, lng=None, radius_km=None):
    """
    Attach a `.distance_km` attribute to each Pharmacy instance.
    If lat/lng are provided, filters by `radius_km` (when set) and sorts nearest first.
    """
    results = list(pharmacies)

    if lat is None or lng is None:
        for pharmacy in results:
            pharmacy.distance_km = None
        return results

    nearby = []
    for pharmacy in results:
        dist = haversine_km(lat, lng, pharmacy.latitude, pharmacy.longitude)
        pharmacy.distance_km = dist
        if radius_km is None or dist <= radius_km:
            nearby.append(pharmacy)

    # Sort closest pharmacies first, prioritizing on-garde pharmacies on ties
    nearby.sort(key=lambda p: (p.distance_km, not p.is_currently_on_garde))
    return nearby
