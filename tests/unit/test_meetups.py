import pytest

from app.domain.meetups.services import ALLOWED_TRANSITIONS
from app.schemas.meetups import DiscoveryRequest, MeetupCreate


def test_meetup_state_table_is_explicit() -> None:
    assert "confirmed" in ALLOWED_TRANSITIONS["proposed"]
    assert "completed" not in ALLOWED_TRANSITIONS["draft"]
    assert "completed" in ALLOWED_TRANSITIONS["confirmed"]


def test_discovery_requires_matching_availability_bounds() -> None:
    with pytest.raises(ValueError):
        DiscoveryRequest.model_validate({"availability_start": "2026-12-05T18:00:00+05:30"})


def test_meetup_title_is_required() -> None:
    with pytest.raises(ValueError):
        MeetupCreate.model_validate({"title": ""})
