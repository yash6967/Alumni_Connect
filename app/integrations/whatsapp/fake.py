from dataclasses import dataclass


@dataclass(frozen=True)
class WhatsappSendResult:
    provider_message_id: str
    status: str


class FakeWhatsappProvider:
    async def send_text(self, to: str, text: str) -> WhatsappSendResult:
        return WhatsappSendResult(
            provider_message_id=f"fake-{to}-{len(text)}",
            status="accepted",
        )
