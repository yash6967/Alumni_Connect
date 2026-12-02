from dataclasses import dataclass
from statistics import median


@dataclass(frozen=True)
class AttendeeCandidate:
    user_id: str
    max_travel_minutes: int
    location_index: int


@dataclass(frozen=True)
class VenueCandidate:
    venue_id: str
    name: str
    area_label: str
    capacity: int | None
    destination_index: int


@dataclass(frozen=True)
class RankedVenue:
    venue_id: str
    name: str
    area_label: str
    reachable_attendee_count: int
    eligible_attendee_count: int
    median_duration_minutes: float
    capacity_fit: str
    score: float


def rank_venues(
    attendees: list[AttendeeCandidate],
    venues: list[VenueCandidate],
    duration_matrix_minutes: list[list[float]],
) -> list[RankedVenue]:
    ranked: list[RankedVenue] = []
    eligible_count = len(attendees)
    for venue in venues:
        durations = [
            duration_matrix_minutes[attendee.location_index][venue.destination_index]
            for attendee in attendees
        ]
        reachable = sum(
            duration <= attendee.max_travel_minutes
            for attendee, duration in zip(attendees, durations, strict=True)
        )
        median_duration = median(durations) if durations else 0.0
        if venue.capacity is None:
            capacity_fit = "unknown"
        elif venue.capacity >= eligible_count:
            capacity_fit = "good"
        elif venue.capacity >= max(1, eligible_count * 0.8):
            capacity_fit = "limited"
        else:
            capacity_fit = "insufficient"
        coverage = reachable / eligible_count if eligible_count else 0.0
        time_score = (
            1.0
            if not durations
            else max(
                0.0,
                1.0 - median_duration / 60.0,
            )
        )
        score = round((0.85 * coverage) + (0.15 * time_score), 4)
        ranked.append(
            RankedVenue(
                venue_id=venue.venue_id,
                name=venue.name,
                area_label=venue.area_label,
                reachable_attendee_count=reachable,
                eligible_attendee_count=eligible_count,
                median_duration_minutes=round(median_duration, 1),
                capacity_fit=capacity_fit,
                score=score,
            )
        )
    return sorted(ranked, key=lambda option: option.score, reverse=True)
