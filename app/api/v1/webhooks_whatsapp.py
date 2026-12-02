import hashlib
import hmac
import re
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ConversationState, WhatsappWebhookEvent
from app.db.session import get_db_session
from app.domain.users.services import get_or_create_whatsapp_user
from app.integrations.whatsapp.fake import FakeWhatsappProvider

router = APIRouter(prefix="/webhooks/whatsapp", tags=["whatsapp"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


def verify_signature(body: bytes, signature: str | None, app_secret: str) -> bool:
    if not app_secret:
        return True
    if not signature or not signature.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.removeprefix("sha256="))


def extract_message(payload: dict[str, Any]) -> tuple[str, str, str, str | None]:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                message_id = str(message.get("id", ""))
                sender = str(message.get("from", ""))
                text = message.get("text", {}).get("body")
                phone = value.get("contacts", [{}])[0].get("wa_id")
                if message_id and sender:
                    return message_id, sender, str(text or ""), str(phone)
    raise ValueError("No supported WhatsApp text message in payload")


@router.get("")
async def verification_challenge(
    hub_mode: str | None = None,
    hub_verify_token: str | None = None,
    hub_challenge: str | None = None,
) -> int:
    settings = get_settings()
    if (
        hub_mode == "subscribe"
        and settings.whatsapp_verify_token
        and hmac.compare_digest(hub_verify_token or "", settings.whatsapp_verify_token)
    ):
        return int(hub_challenge or "0")
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN, detail="Invalid verification request"
    )


@router.post("")
async def whatsapp_webhook(
    request: Request,
    db: DbSession,
    x_hub_signature_256: Annotated[str | None, Header(alias="X-Hub-Signature-256")] = None,
) -> dict[str, str]:
    body = await request.body()
    settings = get_settings()
    if not verify_signature(body, x_hub_signature_256, settings.whatsapp_app_secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature"
        )

    payload = await request.json()
    try:
        event_id, sender, text, phone = extract_message(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    existing = await db.execute(
        select(WhatsappWebhookEvent).where(WhatsappWebhookEvent.provider_event_id == event_id)
    )
    if existing.scalar_one_or_none() is not None:
        return {"status": "duplicate", "provider_event_id": event_id}

    event = WhatsappWebhookEvent(
        provider_event_id=event_id,
        payload_json=payload,
        processing_status="received",
    )
    db.add(event)
    await db.flush()

    user = await get_or_create_whatsapp_user(db, sender, phone)
    state_result = await db.execute(
        select(ConversationState).where(ConversationState.user_id == user.id)
    )
    state = state_result.scalar_one_or_none()
    if state is None:
        state = ConversationState(
            user_id=user.id,
            state="onboarding",
            state_payload={
                "step": "welcome",
                "collected_fields": [],
                "schema_version": 1,
            },
            schema_version=1,
        )
        db.add(state)

    name_match = re.search(r"\b(?:my name is|i am)\s+([a-z][a-z '-]{1,49})", text, re.I)
    if name_match:
        user.display_name = name_match.group(1).strip().title()

    event.processing_status = "processed"
    event.processed_at = datetime.now(UTC)
    await db.commit()

    fake = FakeWhatsappProvider()
    await fake.send_text(sender, "Welcome to Alumni Connect. Let's complete a short profile.")
    return {"status": "accepted", "provider_event_id": event_id}
