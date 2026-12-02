import hashlib
import hmac

from app.api.v1.webhooks_whatsapp import extract_message, verify_signature
from app.integrations.whatsapp.fake import FakeWhatsappProvider


def test_verify_signature_accepts_valid_signature() -> None:
    body = b'{"entry":[]}'
    app_secret = "test-secret"
    digest = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()

    assert verify_signature(body, f"sha256={digest}", app_secret)
    assert not verify_signature(body, "sha256=invalid", app_secret)


def test_verify_signature_is_disabled_for_fake_local_configuration() -> None:
    assert verify_signature(b"{}", None, "")


def test_extract_message_supports_meta_text_payload() -> None:
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "contacts": [{"wa_id": "919999999999"}],
                            "messages": [
                                {
                                    "id": "wamid.test",
                                    "from": "919999999999",
                                    "text": {"body": "My name is Yash"},
                                }
                            ],
                        }
                    }
                ]
            }
        ]
    }

    event_id, sender, text, phone = extract_message(payload)

    assert event_id == "wamid.test"
    assert sender == "919999999999"
    assert text == "My name is Yash"
    assert phone == "919999999999"


async def test_fake_whatsapp_provider_returns_accepted_result() -> None:
    provider = FakeWhatsappProvider()

    result = await provider.send_text("919999999999", "Welcome")

    assert result.status == "accepted"
    assert result.provider_message_id
