from app.db.models.campaigns import CampaignRegion, CampaignVolunteer, InstituteCampaign
from app.db.models.identity import (
    AlumniProfile,
    ConsentRecord,
    ConversationState,
    Institute,
    ProfileFact,
    User,
    WhatsappWebhookEvent,
)
from app.db.models.location import (
    AvailabilityWindow,
    CityRegion,
    UserLocation,
    UserTravelPreference,
)
from app.db.models.meetups import Interest, Meetup, MeetupParticipant, UserInterest
from app.db.models.offers import DiscountOffer
from app.db.models.recognition import (
    BadgeDefinition,
    ConnectionMission,
    ContributionEvent,
    UserBadge,
)
from app.db.models.venues import Venue

__all__ = [
    "AlumniProfile",
    "ConversationState",
    "ConsentRecord",
    "Institute",
    "ProfileFact",
    "User",
    "WhatsappWebhookEvent",
    "AvailabilityWindow",
    "CityRegion",
    "UserLocation",
    "UserTravelPreference",
    "Interest",
    "UserInterest",
    "Meetup",
    "MeetupParticipant",
    "Venue",
    "CampaignRegion",
    "CampaignVolunteer",
    "InstituteCampaign",
    "DiscountOffer",
    "BadgeDefinition",
    "ConnectionMission",
    "ContributionEvent",
    "UserBadge",
]
