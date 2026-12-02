from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class WhatsappSendResult:
    provider_message_id: str
    status: str


class WhatsappProvider(Protocol):
    async def send_text(self, to: str, text: str) -> WhatsappSendResult: ...
