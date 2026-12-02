# Alumni Connect — WhatsApp Cloud API starter

Minimal FastAPI webhook:
- GET `/webhook`: Meta webhook verification handshake.
- POST `/webhook`: receives incoming messages.
- `Hi`, `Hello`, `Hey`, or `Start`: sends a 3-button interactive menu.
- Button clicks: sends placeholder replies.
- GET `/health`: health check.

## Prerequisites
- Python 3.10+
- Meta developer account and Meta app with WhatsApp enabled
- Start with Meta's test WhatsApp number: https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/
- Your own WhatsApp account as the test recipient

From Meta's WhatsApp API setup screen, collect the Phone Number ID, access token, and App Secret. Add your own number as an allowed test recipient if requested.

## Windows PowerShell setup
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
uvicorn app.main:app --reload --port 8000
```
Fill `.env` with your Meta credentials and the Graph API version currently shown in your Meta dashboard/documentation. Never commit `.env`.

Check `http://127.0.0.1:8000/health`.

## Expose local server using HTTPS
Install ngrok, then in another PowerShell window:
```powershell
ngrok http 8000
```
Copy the HTTPS forwarding URL. Callback URL:
`https://YOUR-NGROK-HOST/webhook`

Keep both Uvicorn and ngrok running.

## Configure Meta webhook
In your Meta app's WhatsApp webhook configuration:
- Callback URL: your ngrok HTTPS URL plus `/webhook`
- Verify token: exactly `WHATSAPP_VERIFY_TOKEN` from `.env`
- Complete verification
- Subscribe the WhatsApp Business Account to the `messages` webhook field

## Test
1. Use Meta's API setup screen to send a test message if needed.
2. From your allowed personal WhatsApp recipient, send `Hi` to the Meta test number.
3. You should receive the Get Started / Discover Alumni / Plan a Meetup buttons.
4. Tap one and check the placeholder reply.
5. Check the Uvicorn terminal for logs and errors.

## Troubleshooting
- Verification fails: check callback URL, verify token, `/webhook` path, ngrok and Uvicorn.
- No inbound events: subscribe to `messages` and inspect Meta webhook delivery logs.
- Send fails: verify token, Phone Number ID, Graph API version, allowed recipient and Meta error details.
- Temporary token expired: generate a new one in Meta dashboard.

## Production hardening before real users
- Set `META_APP_SECRET` so POST signatures are validated.
- Use a suitable long-lived system-user token and least-privilege permissions.
- Store secrets in a secret manager.
- Add event persistence, message-ID idempotency, a queue/worker, retries and monitoring.
- Acknowledge webhooks quickly; this starter processes inline for simplicity.
- Follow WhatsApp opt-in, template and customer-service-window policies.
- Collect and use location/profile data only with informed user consent.

## Next step
Replace the placeholder replies with onboarding, discovery and meetup services. Keep the WhatsApp adapter separate from the business logic as the project grows.
