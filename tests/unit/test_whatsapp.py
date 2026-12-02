import hashlib
import hmac

from fastapi.testclient import TestClient

from app.api.v1 import webhooks_whatsapp
from app.api.v1.webhooks_whatsapp import (
    create_whatsapp_provider,
    extract_message,
    verify_signature,
)
from app.core.config import Settings
from app.integrations.whatsapp.cloud_api import WhatsappCloudApiProvider
from app.integrations.whatsapp.fake import FakeWhatsappProvider
from app.main import app


def test_verify_signature_accepts_valid_signature() -> None:
    body = b'{"entry":[]}'
    app_secret = "test-secret"
    digest = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()

    assert verify_signature(body, f"sha256={digest}", app_secret)
    assert not verify_signature(body, "sha256=invalid", app_secret)


def test_verify_signature_rejects_missing_secret() -> None:
    assert not verify_signature(b"{}", None, "")
    assert not verify_signature(b"{}", "sha256=anything", "")


def test_webhook_verification_uses_meta_query_names_and_plain_text(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        webhooks_whatsapp,
        "get_settings",
        lambda: Settings(whatsapp_verify_token="verify-token"),
    )

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "verify-token",
                "hub.challenge": "001234",
            },
        )

    assert response.status_code == 200
    assert response.text == "001234"
    assert response.headers["content-type"].startswith("text/plain")


def test_create_whatsapp_provider_selects_configured_provider() -> None:
    assert isinstance(create_whatsapp_provider("fake"), FakeWhatsappProvider)
    assert isinstance(create_whatsapp_provider("cloud"), WhatsappCloudApiProvider)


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
