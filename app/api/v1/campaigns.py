from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import AlumniProfile, User
from app.db.models.campaigns import CampaignRegion, InstituteCampaign
from app.db.session import get_db_session
from app.schemas.campaigns import CampaignCreate, CampaignResponse

router = APIRouter(prefix="/admin", tags=["campaigns"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: User) -> None:
    if user.role not in {"institute_admin", "platform_admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")


@router.post("/campaigns", response_model=CampaignResponse)
async def create_campaign(
    command: CampaignCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> InstituteCampaign:
    require_admin(current_user)
    if command.ends_at <= command.starts_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid campaign range"
        )
    campaign = InstituteCampaign(
        institute_id=current_user.institute_id,
        name=command.name,
        description=command.description,
        objective=command.objective,
        starts_at=command.starts_at,
        ends_at=command.ends_at,
        target_city=command.target_city,
        target_participant_count=command.target_participant_count,
        status="draft",
    )
    db.add(campaign)
    await db.flush()
    for region_id in command.region_ids:
        db.add(CampaignRegion(campaign_id=campaign.id, region_id=region_id))
    await db.commit()
    return campaign


@router.get("/campaigns", response_model=list[CampaignResponse])
async def list_campaigns(db: DbSession, current_user: CurrentUser) -> list[InstituteCampaign]:
    require_admin(current_user)
    result = await db.execute(
        select(InstituteCampaign)
        .where(InstituteCampaign.institute_id == current_user.institute_id)
        .order_by(InstituteCampaign.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/volunteers")
async def list_volunteers(db: DbSession, current_user: CurrentUser) -> list[dict[str, object]]:
    require_admin(current_user)
    result = await db.execute(
        select(User, AlumniProfile)
        .join(AlumniProfile, AlumniProfile.user_id == User.id)
        .where(
            AlumniProfile.volunteer_opt_in.is_(True),
            User.account_status == "active",
        )
    )
    return [
        {
            "user_id": str(user.id),
            "display_name": user.display_name,
            "verification_status": profile.verification_status,
        }
        for user, profile in result.all()
    ]
