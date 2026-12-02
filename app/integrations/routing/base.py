from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class Coordinate:
    latitude: float
    longitude: float


@dataclass(frozen=True)
class RouteMatrixResult:
    duration_minutes: list[list[float]]
    distance_km: list[list[float]]
    provider: str
    is_live_traffic: bool


class RoutingProvider(Protocol):
    async def matrix(
        self,
        origins: list[Coordinate],
        destinations: list[Coordinate],
        travel_mode: str,
        departure_time: datetime | None = None,
    ) -> RouteMatrixResult: ...
