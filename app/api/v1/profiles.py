from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import AlumniProfile, ConsentRecord, User
from app.db.session import get_db_session
from app.domain.users.services import record_consent, save_profile_fact, update_profile
from app.schemas.identity import (
    ConsentRequest,
    ConsentResponse,
    ProfileFactRequest,
    ProfileResponse,
    ProfileUpdate,
)

router = APIRouter(tags=["profiles"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("/profiles/me", response_model=ProfileResponse)
async def get_profile(db: DbSession, current_user: CurrentUser) -> AlumniProfile:
    profile = await db.get(AlumniProfile, current_user.id)
    if profile is None:
        profile = AlumniProfile(user_id=current_user.id)
        db.add(profile)
        await db.flush()
    return profile


@router.patch("/profiles/me", response_model=ProfileResponse)
async def patch_profile(
    db: DbSession,
    current_user: CurrentUser,
    command: ProfileUpdate,
) -> AlumniProfile:
    profile = await update_profile(db, current_user, command)
    await db.commit()
    return profile


@router.post("/profiles/me/facts", status_code=201)
async def create_profile_fact(
    db: DbSession,
    current_user: CurrentUser,
    command: ProfileFactRequest,
) -> dict[str, str]:
    fact = await save_profile_fact(db, current_user, command)
    await db.commit()
    return {"id": str(fact.id), "confirmation_status": fact.confirmation_status}


@router.post("/consents", response_model=ConsentResponse)
async def create_consent(
    db: DbSession,
    current_user: CurrentUser,
    command: ConsentRequest,
) -> ConsentRecord:
    consent = await record_consent(db, current_user, command)
    await db.commit()
    return consent


@router.get("/consents/me", response_model=list[ConsentResponse])
async def get_consents(db: DbSession, current_user: CurrentUser) -> list[ConsentRecord]:
    result = await db.execute(
        select(ConsentRecord)
        .where(ConsentRecord.user_id == current_user.id)
        .order_by(ConsentRecord.created_at.desc())
    )
    return list(result.scalars().all())


@router.delete("/consents/{consent_id}")
async def revoke_consent(
    consent_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, str]:
    consent = await db.get(ConsentRecord, consent_id)
    if consent is None or consent.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent not found")
    consent.granted = False
    consent.revoked_at = datetime.now(UTC)
    await db.commit()
    return {"id": str(consent.id), "granted": "false"}
