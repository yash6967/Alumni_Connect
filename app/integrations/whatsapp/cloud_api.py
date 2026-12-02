import httpx

from app.core.config import get_settings
from app.integrations.whatsapp.base import WhatsappSendResult


class WhatsappCloudApiProvider:
    async def send_text(self, to: str, text: str) -> WhatsappSendResult:
        settings = get_settings()
        if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
            raise RuntimeError("WhatsApp Cloud API credentials are not configured")
        url = (
            f"https://graph.facebook.com/{settings.whatsapp_api_version}/"
            f"{settings.whatsapp_phone_number_id}/messages"
        )
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                headers={"Authorization": f"Bearer {settings.whatsapp_access_token}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": text},
                },
            )
            response.raise_for_status()
            payload = response.json()
        message_id = payload["messages"][0]["id"]
        return WhatsappSendResult(provider_message_id=message_id, status="accepted")
