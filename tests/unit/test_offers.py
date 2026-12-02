from app.domain.offers.services import calculate_estimated_benefit


def test_percentage_offer_respects_minimum_and_cap() -> None:
    benefit, state = calculate_estimated_benefit(
        discount_type="percentage",
        discount_value=10,
        attendee_count=10,
        minimum_attendees=10,
        eligible_expense=50_000,
        maximum_contribution=4_000,
    )

    assert benefit == 4_000
    assert state == "estimated"


def test_offer_is_not_earned_below_minimum_attendees() -> None:
    benefit, state = calculate_estimated_benefit(
        discount_type="percentage",
        discount_value=10,
        attendee_count=9,
        minimum_attendees=10,
        eligible_expense=50_000,
        maximum_contribution=None,
    )

    assert benefit == 0
    assert state == "pending_minimum_attendees"
