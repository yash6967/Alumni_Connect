import hashlib
import hmac
import json
import re
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ConversationState, WhatsappWebhookEvent
from app.db.session import get_db_session
from app.domain.users.services import get_or_create_whatsapp_user
from app.integrations.whatsapp.base import WhatsappProvider
from app.integrations.whatsapp.cloud_api import WhatsappCloudApiProvider
from app.integrations.whatsapp.fake import FakeWhatsappProvider

router = APIRouter(prefix="/webhooks/whatsapp", tags=["whatsapp"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


def verify_signature(body: bytes, signature: str | None, app_secret: str) -> bool:
    if not app_secret:
        return False
    if not signature or not signature.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.removeprefix("sha256="))


def create_whatsapp_provider(provider_name: str) -> WhatsappProvider:
    if provider_name == "fake":
        return FakeWhatsappProvider()
    if provider_name == "cloud":
        return WhatsappCloudApiProvider()
    raise ValueError(f"Unsupported WhatsApp provider: {provider_name}")


def extract_message(payload: dict[str, Any]) -> tuple[str, str, str, str | None]:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                message_id = str(message.get("id", ""))
                sender = str(message.get("from", ""))
                text = message.get("text", {}).get("body")
                contacts = value.get("contacts") or []
                phone = contacts[0].get("wa_id") if contacts else None
                if message_id and sender:
                    return message_id, sender, str(text or ""), str(phone) if phone else None
    raise ValueError("No supported WhatsApp text message in payload")


@router.get("")
async def verification_challenge(
    hub_mode: Annotated[str | None, Query(alias="hub.mode")] = None,
    hub_verify_token: Annotated[str | None, Query(alias="hub.verify_token")] = None,
    hub_challenge: Annotated[str | None, Query(alias="hub.challenge")] = None,
) -> Response:
    settings = get_settings()
    if (
        hub_mode == "subscribe"
        and settings.whatsapp_verify_token
        and hub_challenge
        and hmac.compare_digest(hub_verify_token or "", settings.whatsapp_verify_token)
    ):
        return Response(content=hub_challenge, media_type="text/plain")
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

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Webhook payload must be an object"
        )

    try:
        event_id, sender, text, phone = extract_message(payload)
    except ValueError:
        return {"status": "ignored"}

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

    provider = create_whatsapp_provider(settings.whatsapp_provider)
    await provider.send_text(sender, "Welcome to Alumni Connect. Let's complete a short profile.")
    return {"status": "accepted", "provider_event_id": event_id}
