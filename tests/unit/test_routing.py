from app.domain.locations.venue_ranking import (
    AttendeeCandidate,
    VenueCandidate,
    rank_venues,
)
from app.integrations.routing.base import Coordinate
from app.integrations.routing.fake import FakeRoutingProvider, haversine_km


def test_haversine_returns_non_negative_distance() -> None:
    jaipur = Coordinate(26.9124, 75.7873)

    assert haversine_km(jaipur, jaipur) == 0


async def test_fake_matrix_returns_route_metadata() -> None:
    result = await FakeRoutingProvider().matrix(
        origins=[Coordinate(26.9124, 75.7873)],
        destinations=[Coordinate(26.9200, 75.7900)],
        travel_mode="drive",
    )

    assert result.provider == "fake"
    assert result.is_live_traffic is False
    assert len(result.duration_minutes) == 1


def test_person_is_reachable_only_within_person_limit() -> None:
    attendees = [
        AttendeeCandidate("a", 10, 0),
        AttendeeCandidate("b", 15, 1),
    ]
    venues = [VenueCandidate("v", "Central", "Central", 20, 0)]

    result = rank_venues(attendees, venues, [[12.0], [18.0]])

    assert result[0].reachable_attendee_count == 0
    assert result[0].median_duration_minutes == 15.0


def test_person_is_reachable_within_person_limit() -> None:
    attendees = [
        AttendeeCandidate("a", 10, 0),
        AttendeeCandidate("b", 15, 1),
    ]
    venues = [VenueCandidate("v", "Central", "Central", 20, 0)]

    result = rank_venues(attendees, venues, [[8.0], [12.0]])

    assert result[0].reachable_attendee_count == 2
