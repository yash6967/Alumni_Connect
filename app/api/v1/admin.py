from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import AlumniProfile, User
from app.db.session import get_db_session
from app.schemas.identity import VerificationUpdate

router = APIRouter(prefix="/admin", tags=["admin"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.patch("/profiles/{user_id}/verification")
async def update_verification(
    user_id: str,
    command: VerificationUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, str]:
    if current_user.role not in {"institute_admin", "platform_admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Institute admin role required",
        )
    profile = await db.get(AlumniProfile, UUID(user_id))
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    profile.verification_status = command.verification_status
    await db.commit()
    return {
        "user_id": user_id,
        "verification_status": command.verification_status,
    }
