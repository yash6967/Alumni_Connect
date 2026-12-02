# Alumni Connect

WhatsApp-first alumni networking and meetup coordination platform.

## Implementation status

The repository now contains a modular FastAPI MVP implementation through the
M0-M8 milestones described in `ALUMNI_CONNECT_MVP_TDD.md`.

Implemented areas:

- FastAPI application with `/health/live` and `/health/ready`
- PostgreSQL/PostGIS and Redis Docker Compose configuration
- SQLAlchemy 2.x models and Alembic migrations through revision `20261202_0008`
- Institute, user, alumni profile, consent, profile fact, and conversation state
- WhatsApp webhook signature/idempotency scaffolding and fake WhatsApp provider
- Progressively editable profiles and institute admin verification
- Interest taxonomy and user-interest relationships
- Approximate locations with expiry, travel preferences, and availability windows
- Alumni discovery with discoverability, interest, and privacy filters
- Meetup drafts, invitations, RSVPs, confirmation, completion, and cancellation
- Candidate venue storage and provider-neutral routing interface
- Fake routing matrix, travel-limit reachability, and top-venue ranking
- Admin campaign and volunteer APIs
- Campaign regions and opted-in volunteer discovery
- Deterministic badge and contribution scaffolding
- Mutual opt-in connection missions
- Institute/vendor discount offer models and benefit calculation
- WhatsApp Cloud API adapter and capability-gated Groups API scaffold
- Notification delivery audit records
- Development seed script and production runbook

## API areas

The API is available under `/api/v1`.

- Profiles and consents:
  - `GET/PATCH /api/v1/profiles/me`
  - `POST /api/v1/profiles/me/facts`
  - `GET/POST/DELETE /api/v1/consents`
- Location and availability:
  - `POST/DELETE /api/v1/locations/me/current`
  - `PATCH /api/v1/locations/me/travel-preferences`
  - `POST/GET/DELETE /api/v1/availability`
- Discovery and meetups:
  - `POST /api/v1/discovery/alumni`
  - `POST /api/v1/discovery/meetup-venues`
  - `POST/GET /api/v1/meetups`
  - `POST /api/v1/meetups/{meetup_id}/invitees`
  - `POST /api/v1/meetups/{meetup_id}/rsvp`
  - `POST /api/v1/meetups/{meetup_id}/confirm`
  - `POST /api/v1/meetups/{meetup_id}/complete`
  - `POST /api/v1/meetups/{meetup_id}/cancel`
- Admin, campaigns, offers, badges, and introductions:
  - `/api/v1/admin/campaigns`
  - `/api/v1/admin/volunteers`
  - `/api/v1/admin/offers`
  - `/api/v1/badges/me`
  - `/api/v1/connections/introduction-requests`
- WhatsApp:
  - `GET/POST /api/v1/webhooks/whatsapp`

Interactive API documentation is available at `/docs` when the application
is running.

## Prerequisites

- Python 3.12+ recommended for Docker and production
- Python 3.11+ is sufficient for the current local implementation
- Docker with Docker Compose
- PostgreSQL and Redis are provided as containers

## Local setup

```powershell
Copy-Item .env.example .env
python -m pip install virtualenv
python -m virtualenv .venv
.\\.venv\\Scripts\\python.exe -m pip install --upgrade pip
.\\.venv\\Scripts\\python.exe -m pip install -e .
.\\.venv\\Scripts\\python.exe -m pip install 'httpx>=0.28,<1' 'pytest>=8.3,<9' 'pytest-asyncio>=0.24,<1' 'ruff>=0.9,<1' 'mypy>=1.14,<2'
& .\\.venv\\Scripts\\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload
```

With Docker Desktop:

```powershell
docker compose up --build
```

Health endpoints:

- `GET /health/live`
- `GET /health/ready`

Run checks:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\ruff.exe check app tests scripts migrations
& .\.venv\Scripts\ruff.exe format --check app tests scripts migrations
& .\.venv\Scripts\mypy.exe app scripts
& .\.venv\Scripts\alembic.exe heads
& .\.venv\Scripts\alembic.exe upgrade head --sql
```

## Current verification

The implemented test suite currently contains 21 passing tests covering health,
WhatsApp signatures and synthetic payloads, fake WhatsApp delivery, location
privacy/schema, availability validation, meetup state rules, routing, offer
calculation, and Groups API capability gating.

Ruff, formatting, and Mypy checks pass. Alembic resolves to migration
`20261202_0008`.

Docker is not available in every development environment. If PostgreSQL and
PostGIS are not running, `/health/ready` returns `503` even though
`/health/live` and application startup work correctly.

## Provider and operational notes

- WhatsApp defaults to the fake provider for local development.
- To receive Meta webhooks, configure `WHATSAPP_VERIFY_TOKEN` and
  `WHATSAPP_APP_SECRET`, then use
  `https://<your-public-host>/api/v1/webhooks/whatsapp` as the callback URL.
  The GET verification challenge is returned as plain text and POST requests
  are rejected unless their `X-Hub-Signature-256` matches the configured app
  secret.
- Set `WHATSAPP_PROVIDER=cloud`, `WHATSAPP_ACCESS_TOKEN`,
  `WHATSAPP_PHONE_NUMBER_ID`, and `WHATSAPP_API_VERSION` to send replies through
  the WhatsApp Cloud API. Keep `WHATSAPP_PROVIDER=fake` for local development.
- WhatsApp Groups API creation is blocked unless both the feature flag and
  confirmed OBA eligibility are enabled.
- Routing defaults to the fake provider; no real route estimates are implied.
- Raw location coordinates are not included in discovery or location responses.
- The production deployment and incident procedures are documented in
  `docs/PRODUCTION_RUNBOOK.md`.
