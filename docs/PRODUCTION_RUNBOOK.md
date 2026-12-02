# Production Runbook

## Deployment

1. Use Python 3.12 in the production image.
2. Configure PostgreSQL/PostGIS and Redis.
3. Apply `alembic upgrade head`.
4. Start the API and background worker separately.
5. Confirm `/health/live` and `/health/ready`.

## WhatsApp

- `WHATSAPP_PROVIDER=fake` for local and synthetic tests.
- Configure Cloud API credentials and current Meta API version for staging.
- Keep `WHATSAPP_GROUPS_ENABLED=false` until OBA eligibility is confirmed.
- Never claim a WhatsApp group participant joined from invite dispatch alone.

## Data protection

- Back up PostgreSQL and test restores.
- Expire locations and availability with scheduled jobs.
- Do not log access tokens or raw coordinates.
- Apply consent and authorization checks to every discovery and admin view.

## Incidents

- Invalid webhook signatures: investigate and rotate `WHATSAPP_APP_SECRET` if necessary.
- Queue backlog: inspect Redis and worker logs.
- Routing outage: keep the API available and mark results unavailable/mock.
- Database outage: stop writes and restore from the latest verified backup.
