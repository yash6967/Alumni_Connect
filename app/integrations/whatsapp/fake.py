from app.integrations.whatsapp.base import WhatsappSendResult


class FakeWhatsappProvider:
    async def send_text(self, to: str, text: str) -> WhatsappSendResult:
        return WhatsappSendResult(
            provider_message_id=f"fake-{to}-{len(text)}",
            status="accepted",
        )
