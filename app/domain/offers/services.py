def calculate_estimated_benefit(
    *,
    discount_type: str,
    discount_value: int,
    attendee_count: int,
    minimum_attendees: int,
    eligible_expense: int,
    maximum_contribution: int | None,
) -> tuple[int, str]:
    if attendee_count < minimum_attendees:
        return 0, "pending_minimum_attendees"
    if discount_type == "percentage":
        benefit = eligible_expense * discount_value // 100
    elif discount_type == "fixed_amount":
        benefit = discount_value
    else:
        benefit = discount_value * attendee_count
    if maximum_contribution is not None:
        benefit = min(benefit, maximum_contribution)
    return benefit, "estimated"
