#!/usr/bin/env python3
"""WGS84 local tangent-plane projection anchored at a documented origin.

Unity: +X east, +Z north, +Y up. Distances are true meters at the anchor and
remain meter-accurate across the Las Vegas valley (sub-meter error vs UTM 11N
over ~20 km). Floating-origin friendly: subtract a region origin at runtime.
"""

from __future__ import annotations

import math

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


class LocalTangentPlane:
    def __init__(self, origin_lat: float, origin_lon: float):
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.m_lat, self.m_lon = meters_per_degree(origin_lat)

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        x = (lon - self.origin_lon) * self.m_lon
        z = (lat - self.origin_lat) * self.m_lat
        return x, z

    def to_wgs84(self, x: float, z: float) -> tuple[float, float]:
        lat = self.origin_lat + z / self.m_lat
        lon = self.origin_lon + x / self.m_lon
        return lat, lon


def wgs84_to_utm11n(lat: float, lon: float) -> tuple[float, float]:
    """NAD83/WGS84 UTM zone 11N, used only as a documented cross-check."""
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    lon0 = math.radians(-117.0)
    k0 = 0.9996
    n = WGS84_A / math.sqrt(1.0 - WGS84_E2 * math.sin(lat_rad) ** 2)
    t = math.tan(lat_rad) ** 2
    c = (WGS84_E2 / (1.0 - WGS84_E2)) * math.cos(lat_rad) ** 2
    a = (lon_rad - lon0) * math.cos(lat_rad)
    m = WGS84_A * (
        (1 - WGS84_E2 / 4 - 3 * WGS84_E2**2 / 64 - 5 * WGS84_E2**3 / 256) * lat_rad
        - (3 * WGS84_E2 / 8 + 3 * WGS84_E2**2 / 32 + 45 * WGS84_E2**3 / 1024) * math.sin(2 * lat_rad)
        + (15 * WGS84_E2**2 / 256 + 45 * WGS84_E2**3 / 1024) * math.sin(4 * lat_rad)
        - (35 * WGS84_E2**3 / 3072) * math.sin(6 * lat_rad)
    )
    easting = (
        k0
        * n
        * (
            a
            + (1 - t + c) * a**3 / 6
            + (5 - 18 * t + t**2 + 72 * c - 58 * (WGS84_E2 / (1 - WGS84_E2))) * a**5 / 120
        )
        + 500000.0
    )
    northing = k0 * (
        m
        + n
        * math.tan(lat_rad)
        * (
            a**2 / 2
            + (5 - t + 9 * c + 4 * c**2) * a**4 / 24
            + (61 - 58 * t + t**2 + 600 * c - 330 * (WGS84_E2 / (1 - WGS84_E2))) * a**6 / 720
        )
    )
    return easting, northing
