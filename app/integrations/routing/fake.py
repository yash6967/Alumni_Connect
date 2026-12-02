from datetime import datetime
from math import asin, cos, radians, sin, sqrt

from app.integrations.routing.base import Coordinate, RouteMatrixResult


def haversine_km(origin: Coordinate, destination: Coordinate) -> float:
    lat1, lon1 = radians(origin.latitude), radians(origin.longitude)
    lat2, lon2 = radians(destination.latitude), radians(destination.longitude)
    d_lat, d_lon = lat2 - lat1, lon2 - lon1
    a = sin(d_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(d_lon / 2) ** 2
    return 6371.0 * 2 * asin(sqrt(a))


class FakeRoutingProvider:
    async def matrix(
        self,
        origins: list[Coordinate],
        destinations: list[Coordinate],
        travel_mode: str,
        departure_time: datetime | None = None,
    ) -> RouteMatrixResult:
        distance = [
            [haversine_km(origin, destination) for destination in destinations]
            for origin in origins
        ]
        speed_kph = {"drive": 30.0, "walk": 5.0, "cycle": 15.0, "transit": 20.0}
        speed = speed_kph.get(travel_mode, 30.0)
        duration = [[row_value / speed * 60.0 for row_value in row] for row in distance]
        return RouteMatrixResult(
            duration_minutes=duration,
            distance_km=distance,
            provider="fake",
            is_live_traffic=False,
        )
