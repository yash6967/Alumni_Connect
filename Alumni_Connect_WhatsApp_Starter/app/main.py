import hashlib, hmac, json, logging, os
from typing import Any
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, Response

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alumni-connect")
app = FastAPI(title="Alumni Connect WhatsApp Webhook", version="0.1.0")

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
APP_SECRET = os.getenv("META_APP_SECRET", "")
GRAPH_API_VERSION = os.getenv("WHATSAPP_GRAPH_API_VERSION", "vXX.0")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/webhook")
async def verify_webhook(
    mode: str | None = Query(None, alias="hub.mode"),
    verify_token: str | None = Query(None, alias="hub.verify_token"),
    challenge: str | None = Query(None, alias="hub.challenge"),
):
    if mode == "subscribe" and verify_token == VERIFY_TOKEN and challenge:
        return Response(content=challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Webhook verification failed")

def valid_signature(body: bytes, signature: str | None) -> bool:
    if not APP_SECRET:  # convenient for initial local testing; set before production
        return True
    if not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

async def send_whatsapp(to: str, payload: dict[str, Any]):
    if not ACCESS_TOKEN or not PHONE_NUMBER_ID or GRAPH_API_VERSION == "vXX.0":
        raise RuntimeError("Set WhatsApp credentials and Graph API version in .env")
    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(url, headers=headers, json={
            "messaging_product": "whatsapp", "recipient_type": "individual",
            "to": to, **payload
        })
    if response.is_error:
        logger.error("WhatsApp API error %s: %s", response.status_code, response.text)
        response.raise_for_status()
    logger.info("WhatsApp API accepted message: %s", response.text)

async def send_menu(to: str):
    await send_whatsapp(to, {
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": "Hey! 👋 Welcome to Alumni Connect!\\n\\nYour college community is just a message away.\\n\\nWhat would you like to do?"},
            "action": {"buttons": [
                {"type": "reply", "reply": {"id": "GET_STARTED", "title": "Get Started"}},
                {"type": "reply", "reply": {"id": "DISCOVER_ALUMNI", "title": "Discover Alumni"}},
                {"type": "reply", "reply": {"id": "PLAN_MEETUP", "title": "Plan a Meetup"}}
            ]}
        }
    })

async def send_text(to: str, text: str):
    await send_whatsapp(to, {"type": "text", "text": {"body": text}})

async def handle_message(message: dict[str, Any]):
    sender = message.get("from")
    if not sender:
        return
    if message.get("type") == "text":
        text = message.get("text", {}).get("body", "").strip().lower()
        if text in {"hi", "hello", "hey", "start"}:
            await send_menu(sender)
        else:
            await send_text(sender, "Thanks for messaging Alumni Connect! Send *Hi* to see the menu.")
    elif message.get("type") == "interactive":
        selected = message.get("interactive", {}).get("button_reply", {}).get("id")
        responses = {
            "GET_STARTED": "Great! 🚀 Profile onboarding is coming next.",
            "DISCOVER_ALUMNI": "Let's find your alumni community! 👥 Alumni discovery is coming next.",
            "PLAN_MEETUP": "Let's get people together! 📍 Meetup planning is coming next."
        }
        await send_text(sender, responses.get(selected, "Please send *Hi* to open the menu again."))

@app.post("/webhook")
async def receive_webhook(request: Request):
    raw = await request.body()
    if not valid_signature(raw, request.headers.get("x-hub-signature-256")):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for message in change.get("value", {}).get("messages", []):
                try:
                    await handle_message(message)
                except Exception:
                    logger.exception("Could not process WhatsApp message")
    return {"status": "received"}
