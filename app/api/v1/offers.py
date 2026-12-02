from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import User
from app.db.models.offers import DiscountOffer
from app.db.session import get_db_session
from app.schemas.offers import OfferCreate, OfferResponse

router = APIRouter(prefix="/admin", tags=["offers"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: User) -> None:
    if user.role not in {"institute_admin", "platform_admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")


@router.post("/offers", response_model=OfferResponse)
async def create_offer(
    command: OfferCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> DiscountOffer:
    require_admin(current_user)
    if command.ends_at <= command.starts_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid offer range"
        )
    offer = DiscountOffer(
        institute_id=current_user.institute_id,
        campaign_id=command.campaign_id,
        name=command.name,
        sponsor=command.sponsor,
        discount_type=command.discount_type,
        discount_value=command.discount_value,
        minimum_attendees=command.minimum_attendees,
        maximum_contribution=command.maximum_contribution,
        starts_at=command.starts_at,
        ends_at=command.ends_at,
        terms=command.terms,
        status="draft",
    )
    db.add(offer)
    await db.commit()
    return offer


@router.patch("/offers/{offer_id}/approve", response_model=OfferResponse)
async def approve_offer(
    offer_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> DiscountOffer:
    require_admin(current_user)
    offer = await db.get(DiscountOffer, offer_id)
    if offer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    offer.status = "approved"
    await db.commit()
    return offer


@router.get("/offers", response_model=list[OfferResponse])
async def list_offers(db: DbSession, current_user: CurrentUser) -> list[DiscountOffer]:
    require_admin(current_user)
    result = await db.execute(
        select(DiscountOffer).where(DiscountOffer.institute_id == current_user.institute_id)
    )
    return list(result.scalars().all())
