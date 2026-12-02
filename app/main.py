from fastapi import FastAPI

from app.api.v1.admin import router as admin_router
from app.api.v1.campaigns import router as campaign_router
from app.api.v1.connections import router as connection_router
from app.api.v1.health import router as health_router
from app.api.v1.location import router as location_router
from app.api.v1.meetups import router as meetup_router
from app.api.v1.offers import router as offer_router
from app.api.v1.profiles import router as profile_router
from app.api.v1.venues import router as venue_router
from app.api.v1.webhooks_whatsapp import router as whatsapp_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Alumni Connect",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(profile_router, prefix="/api/v1")
app.include_router(location_router, prefix="/api/v1")
app.include_router(meetup_router, prefix="/api/v1")
app.include_router(venue_router, prefix="/api/v1")
app.include_router(campaign_router, prefix="/api/v1")
app.include_router(connection_router, prefix="/api/v1")
app.include_router(offer_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(whatsapp_router, prefix="/api/v1")
