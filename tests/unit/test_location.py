from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.schemas.location import AvailabilityCreate, LocationCreate, LocationResponse


def test_location_schema_never_accepts_naive_expiry() -> None:
    with pytest.raises(ValidationError):
        LocationCreate(
            latitude=26.9124,
            longitude=75.7873,
            city="Jaipur",
            source="selected_area",
            expires_at=datetime.now(),
        )


def test_location_response_excludes_coordinates() -> None:
    fields = LocationResponse.model_fields

    assert "latitude" not in fields
    assert "longitude" not in fields
    assert "point" not in fields


def test_availability_requires_timezone_and_valid_range() -> None:
    start = datetime.now(UTC)
    with pytest.raises(ValidationError):
        AvailabilityCreate(
            starts_at=start,
            ends_at=start - timedelta(hours=1),
        )
