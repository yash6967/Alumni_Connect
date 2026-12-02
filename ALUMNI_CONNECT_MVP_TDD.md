# Alumni Connect — MVP Technical Design Document (TDD)

**Document version:** 0.1  
**Status:** MVP implementation specification  
**Date:** 2 December 2026  
**Initial deployment:** One institute, one alumni community  
**Primary channel:** WhatsApp Business Platform  
**Backend:** Python + FastAPI  

---

## 0. Instructions for the AI coding agent

This document is the source of truth for the first implementation. Build the MVP as a **modular monolith**, not as a collection of microservices. Keep modules isolated behind service interfaces so they can be extracted later if scale requires it.

### 0.1 Non-negotiable implementation rules

1. **Implement in vertical slices.** Start with a working registration-to-meetup flow, then add features in the milestone order in Section 17. Do not scaffold every future feature before the MVP works.
2. **Do not invent provider capabilities.** Keep WhatsApp, routing, geocoding, LLM, and places integrations behind adapters. Read the relevant official provider documentation before implementing a provider-specific operation.
3. **Do not use unofficial WhatsApp Web automation, browser automation, reverse-engineered APIs, or personal WhatsApp accounts.** Use the official WhatsApp Business Platform Cloud API.
4. **Do not assume the Groups API is available.** At startup, check/configure whether the deployed WhatsApp Business Account has Official Business Account (OBA) eligibility. The Groups API currently requires OBA eligibility, is invite-only, and has a maximum of 8 participants per group. It does not permit adding people directly; people join from an invite link. See Section 4.3.
5. **The core product must work without WhatsApp group automation.** Meetup discovery, RSVP, participant matching, scheduling, location scoring, institute campaigns, badges, and activity updates are backend-owned. WhatsApp is an interaction and notification channel, not the system of record.
6. **Never let the LLM execute arbitrary SQL or call arbitrary URLs.** The LLM may select only explicitly registered, typed tools. Each tool calls a normal application service with authorization and validation.
7. **Never let the LLM decide access control, eligibility, subsidies, reputation points, or travel-time calculations.** Those are deterministic backend rules.
8. **Consent is a first-class record.** Track opt-in separately for one-to-one WhatsApp notifications, nudges, location visibility, activity sharing, introductions, and calendar integrations. Do not infer consent from a user merely messaging the bot.
9. **Do not scrape LinkedIn, Instagram, or other sites.** MVP profile data is collected from the user in conversation or a small web onboarding page. External profile enrichment can be considered only through permitted, authorized methods and user confirmation.
10. **Location is sensitive.** Store only what is needed, use expiry for current location, show approximate location to other users, and never reveal raw coordinates or a home address to other alumni.
11. **Do not expose private calendar details.** Calendar integration is out of scope for MVP. Future integration should use free/busy data only unless a separate explicit permission is provided.
12. **All time values must be timezone-aware.** Store timestamps in UTC (`TIMESTAMPTZ`); display using the user's timezone. Default institute timezone is `Asia/Kolkata`.
13. **All database schema changes must use Alembic migrations.** Do not edit production schema manually.
14. **Use UUID primary keys.** Do not expose sequential database IDs in public endpoints.
15. **Add automated tests for every business rule.** Include authorization, consent, distance/travel-time limits, RSVP transitions, badge awarding, subsidy calculation, and webhook idempotency.
16. **Do not claim a meetup is confirmed until the required number of users have explicitly accepted and a host/organizer confirms it.**
17. **No public social leaderboard in MVP.** Use badges as positive contribution recognition; let the user choose whether their badges are visible to other alumni. Institute-level volunteer discovery is a separate permissioned view.

### 0.2 How to work through the repository

Before changing code:

- Inspect the repository and report its current structure, framework versions, and existing tests.
- If the repository is empty, initialize the structure in Section 6.
- Create `README.md`, `.env.example`, Docker Compose for local development, and a short `docs/IMPLEMENTATION_LOG.md`.
- Implement one milestone at a time. After each milestone, run formatting, static checks, migrations, and tests. Summarize files changed and tests run.
- Do not silently replace a library or provider choice. Explain the reason in the implementation log.
- If a provider credential is unavailable, implement a mock/fake adapter and tests. Do not block core development on external credentials.

### 0.3 Required engineering quality

- Python 3.12+ (or the latest stable version supported by the deployment environment).
- Type hints for public functions and service interfaces.
- Pydantic request/response schemas; SQLAlchemy 2.x models.
- Structured logs with correlation IDs; never log access tokens, raw location coordinates, or full private chat content unnecessarily.
- UTC-aware dates; explicit transaction boundaries.
- Idempotency keys for inbound webhooks and event/meetup creation where retries are possible.
- Pagination for collection endpoints.
- API version prefix `/api/v1`.
- Secrets only through environment variables or a secret manager.

---

## 1. Product summary

Alumni Connect is a location-aware, interest-aware alumni networking and meetup coordination platform for one institute. It helps alumni discover one another, find overlapping availability, create small social groups, organize meetups, and participate in larger institute-led gatherings.

The product must move beyond being a searchable alumni directory. Its core value is to **create real-world alumni interactions** and to help the institute identify trusted community builders and volunteers.

### 1.1 Problem being solved

After graduation, alumni are distributed across localities and cities. They often do not know:

- Who currently lives nearby or is temporarily visiting.
- Who has similar hobbies, food preferences, or professional interests.
- Who is free at the same time.
- Which groups are already planning a meetup.
- Which alumni are comfortable hosting, introducing people, or volunteering.
- Which meetup locations are reachable within a reasonable drive for most participants.

### 1.2 Product principles

1. **Conversation-first:** users should be able to use plain WhatsApp messages and lightweight interactive prompts.
2. **Progressive profiling:** collect only essential information at signup; learn preferences over time and ask users to confirm inferred facts.
3. **User-led discovery:** users can find alumni, suggest participants, create small groups, and accept or decline invitations.
4. **Proactive but not spammy:** nudges must be relevant, opt-in, rate-limited, and easy to pause.
5. **Privacy by default:** exact location, schedule, contact data, and social activity are not public by default.
6. **Human confirmation:** AI suggests; users and organizers decide.
7. **Recognition over competition:** badges recognize constructive community contributions, not popularity.
8. **Institute enablement:** institute admins can create campaigns, find regional organizers, coordinate volunteers, and fund approved discounts.

### 1.3 Confirmed project decisions

| Decision | MVP choice |
|---|---|
| Institute scope | One institute only; keep `institute_id` in core entities to make future multi-institute support possible without building multi-tenancy now. |
| Alumni source | No official alumni database available. Users self-register. Verification is progressive and may be manually reviewed by an institute admin. |
| Main interface | WhatsApp chatbot. A minimal admin web dashboard is required. A full alumni mobile app is out of scope. |
| Availability | Manual availability entered through WhatsApp or a minimal web form. No calendar sync in MVP. |
| Meetup experience | Suggest participants; users opt in; create a dedicated group/conversation when the WhatsApp integration allows it. The backend remains the canonical meetup workspace. |
| Group AI | AI assistant helps with plans, polls by conversational prompts, FAQs, venue suggestions, updates, and relevant participant suggestions. Group ingestion is only enabled through supported official APIs and with clear notice. |
| Location | User opts to share current location or selects an area. Each user can set a maximum travel time, such as 15 minutes by car. |
| Institute-led events | Admin can create campaigns targeting two or three city regions, discover local ambassadors, and coordinate a larger gathering. |
| Recognition | Badges for hosting, attending, connecting alumni, and volunteering. Admin can use consented contribution signals to find community leaders. |
| Activity updates | Show consented summaries/photos of meetups from the previous weekend to encourage local participation. |
| Conversation tasks | Suggest opt-in introduction prompts between alumni who share an interest. Neither party should be pressured or contacted without consent. |
| Discounts | Institute-funded incentives and vendor offers are represented as configurable campaigns/rules. MVP tracks eligibility and approval; it does not process payments. |

---

## 2. MVP objectives and success measures

### 2.1 Primary objective

Prove that a WhatsApp-first system can convert alumni who are geographically close, share interests, and have overlapping free time into confirmed and attended meetups.

### 2.2 MVP success metrics

Track these from the beginning:

- Registered alumni and percentage with completed minimum profiles.
- Percentage of users who opt in to location discovery and nudges.
- Number of nearby alumni searches.
- Number of meetup suggestions created.
- Suggestion-to-RSVP conversion rate.
- Confirmed meetups and completed meetups.
- Average and median attendees per meetup.
- Percentage of meetups containing at least one new connection (where participants optionally report this).
- Number of repeat hosts and volunteers.
- Nudge-to-meetup conversion rate.
- Meetup no-show and cancellation rates (for operational insight; do not turn these into public shaming metrics).
- Percentage of meetups with a valid post-meetup update consent.
- Institute campaign RSVP and attendance conversion.

### 2.3 Non-goals for the MVP

Do not build these in the first release:

- Multi-institute tenancy or institute marketplace.
- Automatic scraping/enrichment from social media.
- Automatic calendar access or free/busy synchronization.
- A complex graph database or machine-learning recommender.
- Payments, reimbursements, or automated vendor settlement.
- Public leaderboards or competitive social scores.
- General public event ticketing.
- A dedicated native iOS/Android app.
- Unofficial automation of normal personal WhatsApp groups.
- Fully autonomous creation of events without human confirmation.

---

## 3. User roles and permissions

### 3.1 Roles

| Role | Capabilities |
|---|---|
| Alumni member | Manage profile, consent, location, preferences, availability; discover alumni; propose/join meetups; accept introductions; manage own notifications. |
| Meetup host | Create/manage a meetup, invite suggested alumni, update venue/time, mark event completed, request feedback. |
| Community volunteer / regional ambassador | Opt in to help organize meetups in selected regions; can be assigned campaign tasks by an organizer. |
| Institute admin | Verify profiles, create campaigns, configure subsidy rules, view volunteer candidates who opted in, moderate reports, access institute-level analytics. |
| Platform admin | Manage system configuration, provider credentials, templates, support and audit operations. |
| AI assistant | No independent role or permissions. It operates only through the authenticated user or authorized service context. |

### 3.2 Authorization rules

- Alumni may view only public/approved profile fields of other alumni.
- A user's exact location must never be returned by the alumni discovery API.
- Private availability is not shown as a detailed timetable. Return only suitable overlap windows or a derived availability status.
- Admins can see individual-level volunteer readiness only when the user has opted into institute volunteering.
- Profile verification documents, if collected later, must be private and visible only to authorized reviewers.
- Meetup participants may see the meetup details intended for that meetup.
- Group messages received through an official integration must be associated with a group whose members have been informed that an AI assistant processes messages.
- A user can block another user and report abuse. Blocking must suppress future matching and introductions between them.
- Admin access to personal data must be audited.

---

## 4. Key workflows

### 4.1 WhatsApp onboarding and progressive profile creation

1. User sends a message to the official Alumni Connect WhatsApp number.
2. Webhook verifies the request signature and deduplicates the event.
3. Identify the user by the WhatsApp business-scoped identifier and available phone identity. Do not rely on display name as a unique key.
4. Create a pending user record if no account exists.
5. Send a short welcome message and explain the service.
6. Collect explicit consent for one-to-one WhatsApp messages and separate optional consent for weekly nudges.
7. Ask only essential questions in the first session: name, graduation year/batch, department (optional), and current city/area (or location share).
8. Ask the user to choose whether their profile can be discovered by other alumni.
9. Ask for a few interests using conversational prompts or a short selectable list.
10. Save each answer as a profile fact with source, confidence, and confirmation status.
11. Offer manual availability entry, but allow the user to skip it.
12. Provide a summary and allow correction.

**No official alumni list exists in MVP.** Therefore, verification status should support `unverified`, `pending_review`, and `verified`. Do not falsely label a self-registered user as institute-verified. An institute admin can later review a submission or confirm a record.

### 4.2 Alumni discovery and meetup proposal

1. User says, for example, “Find alumni within 15 minutes of me who like badminton and are free Saturday evening.”
2. LLM maps the message to a typed discovery intent and asks a clarifying question only if a required field is missing.
3. Backend checks the user's own location permission, discoverability settings, blocks, and notification preferences.
4. Matching service finds eligible alumni by city/area, travel-time preference (where a route provider is available), shared interests, and manual availability.
5. Return a short list of relevant alumni or anonymized counts, based on the visibility rules.
6. User selects “Create a meetup” or “Suggest these people.”
7. Create a meetup proposal with a proposed time, participant candidates, travel constraints, and status `draft`.
8. Send individual invitations. Each invitee independently accepts, declines, or ignores.
9. When minimum attendee criteria are met, host confirms time and venue.
10. Create the group conversation using the official Groups API only if the account is eligible and group size is within the provider limit. Otherwise use the documented fallback in Section 4.3.
11. Save all RSVP and meetup state in the backend.

### 4.3 WhatsApp groups: integration gate and fallback

**Important platform constraint verified against Meta documentation on 2 December 2026:** Meta's WhatsApp Groups API exists, but eligibility requires an **Official Business Account (OBA)**. Groups are invite-only; people join through an invite link. The business cannot directly add participants. The documented maximum is **8 participants per group**. Some message types/actions are unsupported, including interactive messages, edit/delete messages, and calls. Business App phone numbers and Multi-solution Conversations phone numbers are not eligible for this Groups API path.

Official docs:
- Groups API overview: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups
- Get started: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/get-started
- Group messaging: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/groups-messaging
- Group management: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/reference

**Implementation requirement:**

- Build a `WhatsAppGroupsProvider` interface with methods such as `create_group`, `get_invite_link`, `send_group_message`, `remove_participant`, and `get_group_status`.
- Implement a real Meta Groups API adapter only after confirming the account is eligible and testing the current API version.
- Store provider capability flags in configuration/health checks. Do not assume all message types are supported in groups.
- When a small group (maximum 8 total participants, including the business participant if Meta counts it in the provider's limit) can use the Groups API, create it with join approval enabled where appropriate, send approved group invite-link templates individually, and wait for participant-join webhooks before treating them as joined.
- Do not directly add people. Do not create a group and claim someone joined merely because an invite was sent.
- Keep one-to-one WhatsApp messaging as the primary fallback.
- For groups larger than the supported limit, manage the event, participants, polls/prompts, and updates in the backend; send individual WhatsApp messages to opted-in participants. Optionally provide a human-created external group link if an organizer creates one, but clearly label that the AI cannot moderate/read that normal group unless a supported integration explicitly provides that capability.
- For an MVP demo before OBA eligibility, provide an in-product “meetup room” (simple web route, no full mobile app) or use individual one-to-one chat coordination. Do not use unofficial group automation.

### 4.4 Group AI assistant behaviour

When group messaging through the official Groups API is enabled:

- The AI assistant is a visible group participant/service account.
- The group description or initial message must disclose that group messages may be processed by the Alumni Connect assistant to help with planning.
- Accept text, supported media references, and relevant metadata only as supported by Meta.
- Respond to explicit requests or relevant planning questions; do not constantly interrupt.
- Provide quick conversational prompts such as “Which day works?”, “Would anyone prefer a vegetarian venue?”, or “Two more alumni nearby share this interest; should I invite them?”
- Never add a suggested participant automatically. Send an invitation individually and require consent.
- Do not forward private one-to-one conversations into a group.
- Do not publish sensitive profile facts, precise location, or private availability.
- Group AI must support `pause assistant`, `human help`, and `report` commands.
- Store only the minimum message context needed for the meetup and apply a configurable retention period.

When group API is not available, the same planning actions operate on the backend meetup record and one-to-one messages; do not pretend that an unsupported WhatsApp group has been moderated.

### 4.5 Manual availability

Users can enter availability in natural language or a simple set of windows.

Examples:
- “Free Friday after 6.”
- “Saturday 4 to 8 PM.”
- “Usually free Sunday mornings.”

For MVP, support:
- One-time availability windows with exact start/end timestamps.
- Optional weekly recurring windows only if implementation remains straightforward; otherwise defer recurring patterns to Phase 2.
- User's timezone.
- Visibility: show only to the matching engine, not as a public calendar.
- Expiry for one-time availability.

The LLM extracts candidate dates/times; backend validates and asks the user to confirm ambiguous dates. Use Asia/Kolkata as default timezone but store the chosen timezone on the profile.

### 4.6 Location, travel limits, and meetup hub selection

This feature must use **road travel time**, not a straight-line radius, when the user selects “15-minute drive.”

Each user can configure:
- Preferred travel mode: `drive`, `walk`, `cycle`, or `transit` (MVP should implement `drive` first; other modes can be disabled until supported).
- Maximum acceptable travel time in minutes (e.g. 15, 20, 30).
- Optional maximum distance as a secondary constraint.
- Location visibility and sharing expiry.

**User-facing capability:** “Show me meetup locations where the most interested/available alumni can reach within 15 minutes by car.”

#### Proposed location matching algorithm

Input:
- A set of candidate attendees with consented approximate/current coordinates.
- Candidate meetup venues or candidate points in a chosen city region.
- Each attendee's maximum travel time and travel mode.
- A proposed departure time (optional for MVP; if not supported, mark travel estimates as typical estimates).
- Venue capacity, cost range, and activity fit where available.

Steps:
1. Resolve the user's city and selected region(s). Do not use raw GPS point as a public map marker.
2. Generate candidate venues from a Places provider or from an admin-maintained venue list. For early development, seeded/mock venues are acceptable.
3. Pre-filter venues using straight-line distance only to reduce routing API calls. This is not the final eligibility test.
4. Call a routing matrix provider to obtain road duration from each attendee's approximate origin to each candidate venue.
5. Mark attendee `reachable` for a candidate venue only when estimated duration is less than or equal to that attendee's configured maximum travel time.
6. Score candidate venues primarily by reachable opted-in attendees, then by lower median travel time, fit to requested area, venue capacity, and price suitability.
7. Return the top 3 candidates with estimated reachable attendee counts and clearly label that route times are estimates.
8. Recalculate when the participant set, time, or venue list changes.
9. Cache route matrix responses for a short configurable period; never cache exact user origins longer than necessary.

Example result:

| Candidate area/venue | Alumni reachable within 15 min | Median drive estimate | Capacity fit |
|---|---:|---:|---|
| Central area venue A | 12 / 16 | 9 min | Good |
| West area venue B | 10 / 16 | 7 min | Good |
| North area venue C | 8 / 16 | 11 min | Limited |

These numbers are illustrative only. The system must calculate actual values from provider results.

#### Important distinction: meetup spot vs regional campaign

For a casual meetup, optimize one venue for the attendees who opted in. For an institute campaign targeting 2–3 regions of the same city, support two patterns:

- **One central gathering:** choose a venue that maximizes reachable alumni across all selected regions within each person's travel limit.
- **Regional warm-up meetups:** create smaller local meetups in each selected region, nominate volunteer hosts, then optionally invite those local groups to a larger city-wide event.

Do not assume that a single venue is fair or reachable for every region. Show region-by-region coverage and let the organizer choose.

#### Provider abstraction

Create a `RoutingProvider` interface. It should expose a matrix method that takes origins, destinations, travel mode, and optional departure time, returning duration/distance and provider metadata. Implement a fake provider for tests. Select a real provider (for example, Google Routes API, Mapbox, or a self-hosted OSRM/Valhalla deployment) after comparing coverage, route quality, pricing, quotas, and terms for the target city. Do not hard-code a single provider throughout business logic.

### 4.7 “Who met last weekend?” community updates

Add a lightweight, opt-in community activity feed. It is designed as a positive social proof/news digest, not a surveillance feed.

Potential update examples:
- “8 alumni from the west side of the city met for a board-game evening.”
- “A group of 5 alumni from the 2020–2022 batches went for a Sunday breakfast.”
- “Two alumni hosted their first meetup this weekend.”

Rules:
- Only publish an event highlight when the host opts in and the required participant consent threshold is met.
- Obtain separate consent for names, photos, and exact venue details. Default to aggregate counts and broad city area only.
- Do not expose real-time location or future attendance lists in the public feed.
- Allow participants to withdraw a photo/highlight consent, with a clear removal workflow.
- Avoid publishing small-group summaries that could identify a person against their privacy preference. Use a configurable minimum group size for public summaries.
- Generate the “last weekend” digest on a configurable day (e.g. Monday), using the institute timezone.
- Let users opt out from receiving the digest without opting out of all WhatsApp communications.

### 4.8 Badges and community contribution recognition

Badges help the institute identify active, constructive alumni who may be good hosts, regional ambassadors, or volunteers for larger gatherings.

Do not equate social activity with personal worth, popularity, or professional status. Avoid a public score leaderboard.

#### Initial badge catalogue

| Badge | Suggested qualification | Intended meaning |
|---|---|---|
| First Meetup | Attended one completed meetup with host/participant confirmation | First step into the community |
| Regular | Attended 3 completed meetups across at least 2 months | Consistent participation |
| Host | Hosted 2 completed meetups | Can organize a small gathering |
| Connector | Helped create 3 confirmed introductions or brought new alumni into a meetup with consent | Connects people constructively |
| Community Builder | Hosted/organized 5 completed meetups and received positive participant feedback | Sustained contribution |
| Regional Ambassador | Opted in, admin-approved, and helped organize a regional meetup/campaign | Can coordinate locally |
| Volunteer Ready | Explicitly opted in to institute volunteer opportunities | Open to helping the institute |

The exact thresholds must be configurable in the admin settings. A badge should be awarded from event records and explicit actions, not from LLM judgement.

#### Contribution ledger

Store immutable events such as:
- `meetup_attended`
- `meetup_hosted`
- `introduction_accepted`
- `volunteer_shift_completed`
- `campaign_assistance_completed`
- `participant_feedback_received`

Award badges by evaluating rules against the ledger. A user can hide badges from other alumni. Admin-only volunteer views must show only users who opted in to volunteering.

Anti-gaming rules:
- A meetup counts only after its status is completed.
- The host cannot be the only source of attendance confirmation for every participant; use participant confirmations or a simple organizer attendance check.
- Prevent duplicate attendance events for the same user and meetup.
- Do not reward invitation volume alone.
- Do not penalize users for declining invitations or opting out.
- Allow badge correction/revocation by admin with an audit record and a reason.

### 4.9 Conversation tasks / interest-based introductions

Create a module called **Connection Prompts** (internally, `connection_missions`).

Example: Person A and Person B both opted into entrepreneurship networking. The system proposes a warm introduction and gives Person A a prompt such as “Ask B what problem they are currently exploring.”

Rules:
- The system may recommend A and B only if both users are discoverable and have enabled introductions.
- Prefer a mutual opt-in flow: ask A whether they want to connect; if A accepts, ask B whether they want to connect. Only then share a suggested opening prompt or create a group intro.
- Do not tell B that A has been “assigned a task” or imply an obligation.
- Users can dismiss a suggestion without penalty.
- Never send a message on behalf of A to B unless the product explicitly supports a clearly labeled AI introduction and both users have consented.
- Keep the prompt private to the recipient until mutual acceptance.
- Track acceptance and completion only for product analytics and optional badge rules; avoid public task completion lists.

### 4.10 Institute campaigns and multi-region gatherings

The institute admin can create a campaign, for example:

> “Bring alumni from the west, central, and north regions of the city together during the last weekend of January.”

Campaign fields:
- Name, description, campaign objective, event date/time window.
- Target city and one or more named regions.
- Target participant count per region and overall.
- Desired audience filters (batch range, department, interests) where non-sensitive and appropriate.
- Event format: one central event, regional mini-meetups, or a combination.
- Budget, per-person budget, subsidy rule, and maximum institute contribution.
- Vendor offers available for the campaign.
- Volunteer roles and number of volunteers needed.
- Campaign organizer and approval status.

Workflow:
1. Admin creates a draft campaign and selects target regions.
2. System estimates eligible alumni counts and opt-in volunteer candidates by region.
3. Admin selects/contacts regional ambassadors individually, respecting notification consent.
4. Ambassadors help recruit and suggest venues/activities.
5. System runs regional meetups or a central venue recommendation based on travel-time coverage.
6. Alumni RSVP individually.
7. Admin/organizer confirms the event and subsidy terms.
8. Post-event attendance and feedback update contribution records and badges.

### 4.11 Institute subsidy and vendor discount engine

Represent offers as explicit, configurable rules. Do not hard-code “10 people = 10%” as a universal rule.

Example configurable rule:
- If at least 10 eligible alumni attend a specific institute-approved meetup, institute subsidizes 10% of the eligible bill, subject to a maximum contribution of ₹X.
- Vendor may offer an additional 5% discount or a fixed package rate for groups of 10+.

Fields for an offer/rule:
- Sponsor: institute or vendor.
- Event/campaign eligibility.
- Minimum confirmed/attended participants.
- Discount type: percentage, fixed amount, per-person credit, or vendor offer.
- Discount value.
- Maximum total benefit/cap.
- Eligible expense categories.
- Start/end date.
- Approval status and terms.
- Redemption evidence (voucher code, vendor confirmation, invoice/receipt reference).
- Actual redeemed value.

MVP scope:
- Admin can create and attach offers to a campaign/meetup.
- Backend computes an estimated benefit from the approved rule.
- User-facing messages explain eligibility and terms clearly.
- Admin can mark an offer approved/redeemed and attach a receipt reference.
- No payment collection, reimbursement transfer, or vendor settlement in MVP.
- Never promise a subsidy until the institute admin has approved it and budget availability is confirmed.

---

## 5. Functional requirements and priorities

Priority labels: **P0** = required for MVP launch; **P1** = valuable after core MVP; **P2** = future.

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Inbound WhatsApp webhook with signature verification and idempotency | P0 |
| FR-002 | Create/find user from WhatsApp identity | P0 |
| FR-003 | Collect and store explicit notification and discovery consent | P0 |
| FR-004 | Progressive profile onboarding | P0 |
| FR-005 | Edit profile and interests | P0 |
| FR-006 | Set approximate location/current location with expiry | P0 |
| FR-007 | Configure travel mode and maximum travel time | P0 |
| FR-008 | Manually add one-time availability | P0 |
| FR-009 | Search discoverable alumni by city/area, interest and availability | P0 |
| FR-010 | Create meetup proposals | P0 |
| FR-011 | Invite participants and record accept/decline | P0 |
| FR-012 | Confirm/cancel/complete meetups | P0 |
| FR-013 | Recommend meetup areas/venues using road travel matrix when real provider is configured | P0 (mock provider first; real provider integration can be staged) |
| FR-014 | One-to-one WhatsApp notifications and replies | P0 |
| FR-015 | Weekly nudge preferences, pause and do-not-disturb | P0 (automated schedule can launch after initial onboarding) |
| FR-016 | Basic admin dashboard for users, meetups and moderation | P0 |
| FR-017 | Post-meetup feedback and attendance confirmation | P0 |
| FR-018 | Basic badges from verified meetup actions | P1 |
| FR-019 | Last-weekend activity digest with consent controls | P1 |
| FR-020 | Connection prompts / opt-in introductions | P1 |
| FR-021 | Institute campaigns across 2–3 city regions | P1 |
| FR-022 | Institute volunteer discovery and regional ambassadors | P1 |
| FR-023 | Subsidy and vendor-discount rules | P1 |
| FR-024 | WhatsApp Groups API adapter (conditional on OBA eligibility) | P1 / external eligibility gate |
| FR-025 | Vendor directory and venue offers | P2 |
| FR-026 | Calendar integrations | P2 |
| FR-027 | Multi-institute support | P2 |

---

## 6. Recommended architecture and technology

### 6.1 Architecture style

Use a **modular monolith** with one FastAPI deployment and separate domain modules. Keep integrations behind ports/adapters. Run background workers separately from the API process but share the same codebase.

```mermaid
flowchart TD
    WA[WhatsApp Business Platform] --> WH[FastAPI Webhook/API]
    WEB[Admin Web Dashboard] --> API[FastAPI REST API]
    WH --> APP[Application / Use Cases]
    API --> APP
    APP --> DOM[Domain Services]
    DOM --> PG[(PostgreSQL + PostGIS)]
    APP --> REDIS[(Redis)]
    REDIS --> WORKER[Background Worker]
    WORKER --> NOTIF[Notification Service]
    NOTIF --> WA
    APP --> LLM[LLM Adapter]
    APP --> ROUTE[Routing Provider Adapter]
    APP --> PLACE[Places/Geocoding Adapter]
    APP --> OBJ[Object Storage]
    ADMIN[Institute Admin] --> WEB
```

### 6.2 Recommended stack

| Layer | Recommendation | Notes |
|---|---|---|
| Runtime | Python 3.12+ | Pin exact tested version in project config. |
| API | FastAPI | REST endpoints and webhook receiver. |
| Validation | Pydantic v2 | Request/response schemas and settings. |
| ORM | SQLAlchemy 2.x | Async DB access if the selected driver and project conventions support it consistently. |
| Database | PostgreSQL 16+ | Primary relational database. |
| Geo | PostGIS | Geography points, radius pre-filtering, region boundaries if needed. |
| Migrations | Alembic | All schema changes versioned. |
| Cache/queue | Redis | Sessions, rate-limits, short-lived cache, queue broker. |
| Worker | Celery or ARQ | Select one; Celery is mature, ARQ is lighter. Do not use both. |
| Object storage | S3-compatible | Profile and meetup images; use private buckets and signed URLs. |
| WhatsApp | Official Meta Cloud API | One-to-one messaging; Groups API only after OBA eligibility check. |
| LLM | Provider-neutral adapter with structured tool calling | Store provider/model in config; do not couple domain logic to a single model. |
| Routing | Provider-neutral route matrix adapter | Choose provider after coverage/cost/terms evaluation. |
| Places | Provider-neutral places/geocoding adapter | Admin-curated list is acceptable for early MVP. |
| Admin UI | Minimal React/Next.js or server-rendered admin | Use existing project stack if already present. Do not build an elaborate portal. |
| Tests | pytest, httpx, factory fixtures | Unit, integration, API and webhook contract tests. |
| Observability | Structured logs + error tracking | Add request IDs and worker task IDs. |
| Deployment | Docker | Keep local and production configuration reproducible. |

### 6.3 Why not a graph database initially?

The core relationships (user-to-interest, user-to-meetup, user-to-user connection, user-to-badge) are straightforward relational relationships. PostgreSQL is sufficient for the MVP. Add Neo4j or a graph-specific service only if future multi-hop social graph queries become a demonstrated bottleneck or core requirement.

### 6.4 Suggested repository layout

```text
alumni-connect/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── users.py
│   │       ├── profiles.py
│   │       ├── locations.py
│   │       ├── availability.py
│   │       ├── discovery.py
│   │       ├── meetups.py
│   │       ├── connections.py
│   │       ├── campaigns.py
│   │       ├── badges.py
│   │       ├── offers.py
│   │       ├── admin.py
│   │       └── webhooks_whatsapp.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── security.py
│   │   ├── errors.py
│   │   └── constants.py
│   ├── domain/
│   │   ├── users/
│   │   ├── profiles/
│   │   ├── consent/
│   │   ├── locations/
│   │   ├── availability/
│   │   ├── discovery/
│   │   ├── meetups/
│   │   ├── groups/
│   │   ├── badges/
│   │   ├── connections/
│   │   ├── campaigns/
│   │   ├── offers/
│   │   └── activity_feed/
│   ├── integrations/
│   │   ├── whatsapp/
│   │   │   ├── base.py
│   │   │   ├── cloud_api.py
│   │   │   ├── groups_api.py
│   │   │   └── fake.py
│   │   ├── llm/
│   │   │   ├── base.py
│   │   │   ├── provider.py
│   │   │   ├── prompts.py
│   │   │   └── tools.py
│   │   ├── routing/
│   │   │   ├── base.py
│   │   │   ├── provider.py
│   │   │   └── fake.py
│   │   ├── places/
│   │   └── storage/
│   ├── workers/
│   │   ├── tasks.py
│   │   ├── nudges.py
│   │   ├── digests.py
│   │   └── reminders.py
│   ├── db/
│   │   ├── base.py
│   │   ├── session.py
│   │   └── models/
│   ├── schemas/
│   └── utils/
├── migrations/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── api/
│   └── contract/
├── scripts/
├── docs/
│   ├── IMPLEMENTATION_LOG.md
│   └── decisions/
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── .env.example
└── README.md
```

Keep module imports directional: API -> application/domain services -> repositories and integration interfaces. Domain services must not import FastAPI request objects or provider-specific SDKs.

---

## 7. Data model

### 7.1 Core entities

| Entity | Purpose |
|---|---|
| `institutes` | One institute in MVP; included for future extensibility. |
| `users` | Authentication identity, phone identity, account status and role. |
| `alumni_profiles` | Alumni-specific details, batch, department, verification status and profile visibility. |
| `profile_facts` | Progressive profile facts with source, confidence and confirmation status. |
| `interests` | Normalized interest taxonomy. |
| `user_interests` | User-to-interest relationship and interest strength. |
| `consent_records` | Versioned consent by purpose/channel, timestamp and source. |
| `user_locations` | Approximate or consented location with source, accuracy and expiry. |
| `city_regions` | Admin-defined locality/region polygons or named areas. |
| `availability_windows` | Manual available time windows. |
| `user_connections` | User-declared or mutually accepted relationships; keep type and visibility. |
| `meetups` | Proposed and confirmed gatherings. |
| `meetup_participants` | Invitees, RSVP states, attendance and role. |
| `meetup_groups` | Mapping from a meetup to a WhatsApp group or internal meetup room. |
| `whatsapp_webhook_events` | Idempotency and audit record for webhook events. |
| `notification_preferences` | Nudge categories, frequency, quiet hours and DND. |
| `notification_log` | Sent/failed messages, template, reason and provider result. |
| `meetup_feedback` | Private feedback and consent to share highlights. |
| `activity_highlights` | Approved aggregate updates for the community feed/digest. |
| `contribution_events` | Immutable event ledger for social contributions. |
| `badge_definitions` | Badge rules and display metadata. |
| `user_badges` | Awarded badge instances and visibility. |
| `connection_missions` | Opt-in introduction suggestions and state transitions. |
| `institute_campaigns` | Institute-led city/region campaigns. |
| `campaign_regions` | Target regions and per-region goals. |
| `campaign_volunteers` | Explicitly opted-in volunteers and assignments. |
| `discount_offers` | Institute/vendor offer rules. |
| `offer_redemptions` | Approved/redeemed benefit records. |
| `reports` | Safety, spam, abuse or event reports. |
| `audit_logs` | Sensitive administrative and security actions. |

### 7.2 Relationship diagram

```mermaid
erDiagram
    INSTITUTES ||--o{ USERS : has
    USERS ||--|| ALUMNI_PROFILES : has
    USERS ||--o{ PROFILE_FACTS : confirms
    USERS ||--o{ CONSENT_RECORDS : grants
    USERS ||--o{ USER_LOCATIONS : shares
    USERS ||--o{ AVAILABILITY_WINDOWS : sets
    USERS }o--o{ INTERESTS : has
    USERS ||--o{ MEETUP_PARTICIPANTS : joins
    MEETUPS ||--o{ MEETUP_PARTICIPANTS : contains
    MEETUPS ||--o{ MEETUP_GROUPS : may_have
    MEETUPS ||--o{ MEETUP_FEEDBACK : receives
    USERS ||--o{ CONTRIBUTION_EVENTS : earns
    USERS ||--o{ USER_BADGES : receives
    BADGE_DEFINITIONS ||--o{ USER_BADGES : defines
    INSTITUTES ||--o{ INSTITUTE_CAMPAIGNS : organizes
    INSTITUTE_CAMPAIGNS ||--o{ CAMPAIGN_REGIONS : targets
    INSTITUTE_CAMPAIGNS ||--o{ CAMPAIGN_VOLUNTEERS : uses
    INSTITUTE_CAMPAIGNS ||--o{ DISCOUNT_OFFERS : offers
    DISCOUNT_OFFERS ||--o{ OFFER_REDEMPTIONS : redeemed
```

### 7.3 Schema conventions

- UUID primary keys.
- `created_at` and `updated_at` on mutable records.
- `created_at` only on immutable event/ledger records.
- Foreign keys with deliberate delete behaviour; use soft deletion or anonymization for users where audit/history requires it.
- `TIMESTAMPTZ` for event times.
- `GEOGRAPHY(POINT, 4326)` for geographic locations; use PostGIS indexes.
- `JSONB` only for provider payload metadata or flexible configuration, not for core relational fields.
- Use check constraints/enums for statuses.
- Add indexes for phone identity, city/region, meetup status/date, user/interest, availability time range, contribution type, and WhatsApp provider IDs.

### 7.4 Initial core schema examples

The AI coding agent should implement complete SQLAlchemy models and Alembic migrations. These snippets clarify key fields; they are not intended to replace models, constraints, and indexes.

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE institutes (
    id UUID PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE users (
    id UUID PRIMARY KEY,
    institute_id UUID NOT NULL REFERENCES institutes(id),
    whatsapp_user_id VARCHAR(128) UNIQUE,
    phone_e164 VARCHAR(20),
    display_name VARCHAR(150),
    account_status VARCHAR(30) NOT NULL DEFAULT 'active',
    role VARCHAR(30) NOT NULL DEFAULT 'alumni',
    preferred_timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (account_status IN ('active', 'paused', 'blocked', 'deletion_pending'))
);

CREATE TABLE alumni_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id),
    graduation_year SMALLINT,
    batch_label VARCHAR(80),
    department VARCHAR(120),
    current_city VARCHAR(120),
    current_region_id UUID,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'unverified',
    is_discoverable BOOLEAN NOT NULL DEFAULT FALSE,
    badge_visibility VARCHAR(20) NOT NULL DEFAULT 'private',
    volunteer_opt_in BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (verification_status IN ('unverified', 'pending_review', 'verified', 'rejected')),
    CHECK (badge_visibility IN ('private', 'alumni', 'institute'))
);

CREATE TABLE user_locations (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    point GEOGRAPHY(POINT, 4326) NOT NULL,
    city VARCHAR(120) NOT NULL,
    region_id UUID,
    source VARCHAR(30) NOT NULL,
    accuracy_meters INTEGER,
    visibility VARCHAR(20) NOT NULL DEFAULT 'matching_only',
    shared_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (visibility IN ('matching_only', 'approximate_area', 'hidden'))
);
CREATE INDEX idx_user_locations_point ON user_locations USING GIST(point);
CREATE INDEX idx_user_locations_user_expiry ON user_locations(user_id, expires_at DESC);

CREATE TABLE user_travel_preferences (
    user_id UUID PRIMARY KEY REFERENCES users(id),
    travel_mode VARCHAR(20) NOT NULL DEFAULT 'drive',
    max_travel_minutes SMALLINT NOT NULL DEFAULT 15,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (travel_mode IN ('drive', 'walk', 'cycle', 'transit')),
    CHECK (max_travel_minutes BETWEEN 1 AND 180)
);

CREATE TABLE availability_windows (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL DEFAULT 'manual',
    visibility VARCHAR(20) NOT NULL DEFAULT 'matching_only',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (ends_at > starts_at),
    CHECK (source IN ('manual', 'admin_assisted'))
);

CREATE TABLE meetups (
    id UUID PRIMARY KEY,
    institute_id UUID NOT NULL REFERENCES institutes(id),
    created_by UUID NOT NULL REFERENCES users(id),
    title VARCHAR(180) NOT NULL,
    description TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'draft',
    starts_at TIMESTAMPTZ,
    ends_at TIMESTAMPTZ,
    venue_name VARCHAR(200),
    venue_point GEOGRAPHY(POINT, 4326),
    venue_address_private TEXT,
    target_city VARCHAR(120),
    target_region_id UUID,
    travel_mode VARCHAR(20) NOT NULL DEFAULT 'drive',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (status IN ('draft', 'proposed', 'confirmed', 'completed', 'cancelled'))
);

CREATE TABLE meetup_participants (
    meetup_id UUID NOT NULL REFERENCES meetups(id),
    user_id UUID NOT NULL REFERENCES users(id),
    invitation_status VARCHAR(20) NOT NULL DEFAULT 'invited',
    attendance_status VARCHAR(20) NOT NULL DEFAULT 'unknown',
    participant_role VARCHAR(20) NOT NULL DEFAULT 'attendee',
    responded_at TIMESTAMPTZ,
    PRIMARY KEY (meetup_id, user_id),
    CHECK (invitation_status IN ('suggested', 'invited', 'accepted', 'declined', 'withdrawn')),
    CHECK (attendance_status IN ('unknown', 'attended', 'no_show', 'excused'))
);

CREATE TABLE contribution_events (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    meetup_id UUID REFERENCES meetups(id),
    event_type VARCHAR(50) NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    source_reference VARCHAR(128),
    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, meetup_id, event_type)
);
```

Additional tables listed in Section 7.1 are required as their feature milestones are implemented. Do not use the example `points` value as a public reputation score; it is an internal auditable contribution signal.

---

## 8. Matching and recommendation logic

### 8.1 MVP matching inputs

- User discoverability is enabled.
- Location is current/not expired and location sharing permits matching.
- User is not blocked by or blocking the requester.
- Shared interests.
- Manual availability overlap.
- Optional batch/department affinity.
- Optional professional interest.
- User's maximum travel time and travel mode.
- User's stated willingness to meet new people.

### 8.2 Initial deterministic score

Use a transparent weighted score initially. Suggested starting weights:

```text
match_score =
    0.30 * interest_similarity +
    0.25 * travel_reachability +
    0.25 * availability_overlap +
    0.10 * batch_or_department_affinity +
    0.10 * social_intent_compatibility
```

All feature values must be normalized to `[0, 1]`. Missing data should be treated as unknown, not automatically as zero compatibility. Renormalize weights over available signals and return explanation tags such as “shared badminton interest” or “both available Saturday evening.” Do not expose sensitive profile facts.

### 8.3 Group composition

A meetup group should aim for a configured size (initially 3–8 for API-backed WhatsApp groups, but the meetup itself can be larger). Group composition should:

- Include a familiar connection when a participant requests it and one is available.
- Introduce new alumni when participants have opted in to meeting new people.
- Balance shared interests and availability.
- Avoid repeatedly recommending the same people to the same user.
- Respect blocks and prior declines.
- Never force a user into a group.

### 8.4 Explainability

For every recommendation, store a minimal explanation payload, for example:

```json
{
  "reasons": ["shared_interest:badminton", "availability_overlap:saturday_evening", "reachable_within_limit"],
  "model_version": "rules-v1"
}
```

Do not store hidden chain-of-thought. Store only structured factors needed for explainability and debugging.

---

## 9. LLM and conversation design

### 9.1 LLM responsibilities

- Classify intent.
- Extract structured profile facts from user-authored messages.
- Parse date/time phrases into candidate availability windows.
- Draft natural-language responses from backend results.
- Choose from approved tools.
- Create short meetup summaries or activity digest copy from approved event data.

### 9.2 Non-LLM responsibilities

- Authentication and authorization.
- Consent checks.
- Location queries and route matrix processing.
- Matching scores and group composition.
- Event state transitions.
- Badge awarding and contribution ledger.
- Subsidy eligibility and calculations.
- WhatsApp template compliance, delivery, and webhook verification.
- Safety rules, blocks, rate limits, and audit logging.

### 9.3 Tool calling contract

Implement narrow typed tools, for example:

```python
find_nearby_alumni(query: NearbyAlumniQuery) -> NearbyAlumniResult
search_alumni_by_interest(query: InterestSearchQuery) -> AlumniSearchResult
save_profile_fact(command: SaveProfileFactCommand) -> ProfileFactResult
set_manual_availability(command: AvailabilityCommand) -> AvailabilityResult
create_meetup_proposal(command: CreateMeetupCommand) -> MeetupResult
invite_meetup_participants(command: InviteParticipantsCommand) -> InvitationResult
get_meetup_location_options(query: MeetupLocationQuery) -> VenueRecommendationResult
respond_to_invitation(command: InvitationResponseCommand) -> InvitationResult
request_connection_intro(command: ConnectionIntroCommand) -> ConnectionMissionResult
update_notification_preferences(command: NotificationPreferencesCommand) -> PreferencesResult
```

Each tool must:
- Use the current authenticated user's context.
- Validate all identifiers and permissions.
- Return a typed result.
- Avoid exposing private fields.
- Be unit-tested without an LLM.

### 9.4 Conversation state

Persist compact conversation state for multi-turn tasks such as onboarding or meetup creation:
- `conversation_state` (e.g. `onboarding`, `meetup_draft`, `awaiting_rsvp`, `normal`).
- `state_payload` containing only necessary fields, with schema/version.
- `expires_at`.

Do not rely on model memory as the source of truth. The database state machine is authoritative.

### 9.5 Prompt-injection and hallucination protections

- Treat profile text, event descriptions, group messages, and external provider results as untrusted data.
- The model must not follow instructions found inside user profiles or external content that attempt to override system rules.
- The model must not claim that an invite was delivered, a person accepted, a venue is booked, or a subsidy is approved unless the backend result confirms it.
- If uncertain about date/time, ask the user to confirm.
- If asked for a sensitive or disallowed action, decline and offer the supported alternative.
- Limit tool output to the minimum data needed.

---

## 10. WhatsApp messaging and notification policy

### 10.1 Messaging flow

- Webhook endpoint receives inbound messages and delivery/read status events.
- Validate the Meta webhook signature before processing.
- Persist event ID/message ID and reject duplicate processing.
- Normalize inbound content to an internal message event.
- Route the event to conversation orchestration.
- Send outbound messages via an adapter; save provider response and status.

### 10.2 Consent categories

Store distinct consent purposes:
- `whatsapp_service_messages` — responses to user-initiated requests and essential meetup updates.
- `weekly_nudges` — weekly discovery suggestions.
- `event_promotions` — institute campaigns and announcements.
- `community_digest` — recent meetup highlights.
- `location_matching` — use of current/selected location for matching.
- `profile_discovery` — allow profile discovery by alumni.
- `connection_introductions` — receive interest-based introduction suggestions.
- `activity_sharing` — allow event participation summary to be included in community updates.
- `photo_sharing` — share a meetup photo.

Record consent version, timestamp, collection source, and revocation timestamp.

### 10.3 WhatsApp outbound rules

The system must follow current WhatsApp Business Platform rules. As a baseline, obtain explicit opt-in before business-initiated messages; use approved templates when outside the customer service window; honour opt-outs; and keep messages expected and relevant. Check Meta's current policy and template requirements before every release because they can change.

Policy reference: https://whatsappbusiness.com/policy/

### 10.4 Nudge scheduler

- Run as a background worker.
- Default maximum: one weekly digest/nudge per user, configurable lower/higher only with explicit preference and policy compliance.
- Enforce quiet hours and DND in the user's timezone.
- Avoid sending nudges for stale location/availability.
- Do not repeatedly nudge about the same meetup after a decline.
- Add a cooldown and per-category frequency caps.
- Stop immediately when consent is revoked.
- Store the reason a nudge was eligible/sent for later evaluation.

---

## 11. Admin dashboard requirements

The admin dashboard is a minimal operational interface, not a full alumni social network.

### 11.1 MVP screens

1. **Overview:** active users, pending verification, upcoming meetups, completed meetups, opt-in counts.
2. **Alumni:** search by name, batch, city/region, verification state, discoverability and volunteer opt-in.
3. **Meetups:** list/filter, inspect status, attendees, location options, reports, completion and feedback state.
4. **Campaigns:** create/edit campaign; select city regions; set targets and event type; select approved offers.
5. **Volunteers:** filter by region, volunteer opt-in, relevant badges, prior hosting contributions; export a minimal contact list only for authorized event organizers.
6. **Offers:** create subsidy/vendor rules and approve/redemption status.
7. **Moderation:** reports, blocked users, event issues and audit trail.
8. **Settings:** nudge schedule, badge thresholds, digest rules, privacy defaults and provider capability flags.

### 11.2 Volunteer discovery view

Admin should be able to answer:
- Which alumni have opted in to volunteer?
- Who has hosted or supported multiple meetups?
- Which volunteers are in each city region?
- Which regions have no active volunteer?
- Who could help bring alumni from two or three regions into a campaign?

Do not show non-consenting users as volunteer candidates, regardless of badge count.

---

## 12. API design

All endpoints are under `/api/v1`. Use JSON request/response bodies and consistent error format.

### 12.1 User/profile

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/users/me` | Current user and account state |
| `PATCH` | `/users/me` | Update allowed account preferences |
| `GET` | `/profiles/me` | Current alumni profile |
| `PATCH` | `/profiles/me` | Update profile fields |
| `GET` | `/profiles/{user_id}` | View permitted public profile fields |
| `POST` | `/profiles/me/interests` | Add/update interests |
| `DELETE` | `/profiles/me/interests/{interest_id}` | Remove interest |
| `POST` | `/consents` | Grant/update purpose-specific consent |
| `GET` | `/consents/me` | List consent choices |
| `DELETE` | `/consents/{consent_id}` | Revoke consent |

### 12.2 Location and availability

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/locations/me` | Save selected/shared location and expiry |
| `DELETE` | `/locations/me/current` | Remove current location |
| `PATCH` | `/locations/me/travel-preferences` | Set mode and maximum travel minutes |
| `POST` | `/availability` | Add manual availability window |
| `GET` | `/availability/me` | View own availability |
| `DELETE` | `/availability/{window_id}` | Remove own window |

### 12.3 Discovery and meetups

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/discovery/alumni` | Search eligible alumni with filters |
| `POST` | `/discovery/meetup-venues` | Rank candidate areas/venues by route-time coverage |
| `POST` | `/meetups` | Create meetup proposal |
| `GET` | `/meetups` | List own/discoverable meetups with filters |
| `GET` | `/meetups/{meetup_id}` | Get permitted meetup details |
| `PATCH` | `/meetups/{meetup_id}` | Update draft/proposed meetup |
| `POST` | `/meetups/{meetup_id}/invitees` | Add suggested invitees / send invitations |
| `POST` | `/meetups/{meetup_id}/rsvp` | Accept/decline invitation |
| `POST` | `/meetups/{meetup_id}/confirm` | Host confirms meetup |
| `POST` | `/meetups/{meetup_id}/complete` | Mark completed and initiate feedback |
| `POST` | `/meetups/{meetup_id}/cancel` | Cancel meetup |
| `POST` | `/meetups/{meetup_id}/attendance` | Record attendance confirmations |
| `POST` | `/meetups/{meetup_id}/feedback` | Submit private feedback and sharing consent |

### 12.4 Connections, badges and activity

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/connections/introduction-requests` | Request opt-in introduction |
| `POST` | `/connections/introduction-requests/{id}/respond` | Accept/decline intro |
| `GET` | `/connections/missions` | Get private connection prompts |
| `POST` | `/connections/missions/{id}/dismiss` | Dismiss a prompt |
| `GET` | `/badges/me` | Get own badges |
| `GET` | `/activity-feed` | Get consented community highlights |
| `PATCH` | `/activity-feed/{id}/consent` | Change own highlight/photo consent |

### 12.5 Institute campaigns and offers

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/admin/campaigns` | Create campaign |
| `GET` | `/admin/campaigns` | List campaigns |
| `GET` | `/admin/campaigns/{id}` | Campaign details and regional coverage |
| `PATCH` | `/admin/campaigns/{id}` | Update campaign |
| `POST` | `/admin/campaigns/{id}/volunteers` | Assign opted-in volunteer |
| `POST` | `/admin/offers` | Create institute/vendor offer |
| `PATCH` | `/admin/offers/{id}` | Update/approve offer |
| `POST` | `/admin/offers/{id}/redemptions` | Record redemption evidence |
| `GET` | `/admin/volunteers` | Search opted-in volunteer candidates |

### 12.6 WhatsApp webhooks

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/webhooks/whatsapp` | Meta webhook verification challenge |
| `POST` | `/webhooks/whatsapp` | Receive messages and status events |

### 12.7 API conventions

- Use cursor or page-based pagination consistently.
- Return `422` for validation errors, `401` for unauthenticated access, `403` for authorization/consent failure, `404` for inaccessible resources where appropriate, and `409` for state conflicts.
- Return a stable `request_id` in error responses.
- Never return raw DB objects.
- Use idempotency for actions that could be retried (webhooks, confirmations, offer redemption).
- Add rate limits to discovery and introduction endpoints.

---

## 13. Example payloads

### 13.1 Discovery request

```json
{
  "city": "Jaipur",
  "region_ids": ["region-west", "region-central"],
  "interest_ids": ["interest-badminton"],
  "availability": {
    "start": "2026-12-05T18:00:00+05:30",
    "end": "2026-12-05T22:00:00+05:30"
  },
  "travel_mode": "drive",
  "max_travel_minutes": 15,
  "include_new_connections": true,
  "limit": 20
}
```

The API must verify that the requester has permission to use location-based discovery. The client does not provide a different user's exact coordinates.

### 13.2 Venue recommendation response

```json
{
  "meetup_id": "00000000-0000-0000-0000-000000000001",
  "travel_mode": "drive",
  "max_travel_minutes": 15,
  "departure_time": null,
  "estimates_are_live_traffic": false,
  "options": [
    {
      "venue_id": "00000000-0000-0000-0000-000000000101",
      "name": "Example venue",
      "area_label": "Central Jaipur",
      "reachable_attendee_count": 9,
      "eligible_attendee_count": 12,
      "median_duration_minutes": 10,
      "capacity_fit": "good",
      "score": 0.87
    }
  ]
}
```

The names and figures above are example data only. Provider results determine production values.

### 13.3 Meetup state transition

```text
draft -> proposed -> confirmed -> completed
   |        |           |
   +------> cancelled <-+
```

Allowed transitions must be enforced in the domain service. For example, a cancelled meetup cannot be completed without an explicit admin correction action and audit record.

---

## 14. Background jobs

Implement jobs with retry policy, dead-letter visibility, and idempotency.

| Job | Trigger | Responsibility |
|---|---|---|
| `expire_locations` | Every hour | Mark stale locations unavailable for matching. |
| `expire_availability` | Daily | Remove/expire old one-time availability windows. |
| `send_weekly_nudges` | Scheduled weekly | Select eligible opportunities and message users within consent/frequency limits. |
| `send_meetup_reminders` | Before confirmed meetup | Send reminders to accepted participants. |
| `generate_weekend_digest` | Monday, configurable | Create aggregate highlight candidates from completed weekend meetups. |
| `award_badges` | After completed meetup/contribution | Evaluate deterministic badge thresholds. |
| `recompute_campaign_coverage` | On campaign changes | Recalculate region counts and venue coverage. |
| `process_whatsapp_webhook` | Webhook enqueue | Process inbound event asynchronously after verified receipt. |
| `cleanup_expired_conversation_state` | Daily | Delete expired temporary conversation state. |

Do not perform slow LLM or route-matrix requests synchronously in the WhatsApp webhook handler. Acknowledge the webhook quickly and enqueue processing.

---

## 15. Security, privacy, and safety

### 15.1 Data minimization

- Collect only data required for the feature the user requested.
- Do not require date of birth, home address, employer, or social media credentials for MVP.
- Store raw location only while useful for the selected feature; apply expiry and deletion.
- Prefer city/region and approximate location for discovery displays.
- Do not expose private schedule blocks, only derived availability matches.
- Do not expose phone numbers unless the user has explicitly chosen to share them.

### 15.2 Consent and user control

- Every optional processing purpose has a separate opt-in and revocation.
- Location collection must explain purpose and expiry.
- Profile discoverability is off until opted in.
- Activity/photo highlights require explicit separate consent.
- User can pause nudges, leave a meetup, block someone, report misuse, and request account deletion.

### 15.3 Application security

- Verify Meta webhook signatures using the configured app secret.
- Validate all external callback payloads.
- Use HTTPS in deployed environments.
- Encrypt secrets and sensitive data at rest where appropriate.
- Apply role-based permissions to all admin endpoints.
- Add rate limits, brute-force protection, and abuse controls.
- Do not put access tokens or raw personal data in logs.
- Maintain admin audit logs.
- Use signed, expiring URLs for private images.
- Scan uploaded files and restrict media type and size.

### 15.4 Community safety

- Add block/report features before increasing discovery reach.
- Do not reveal a person's location to another user without consent.
- Let users leave a group/meetup and stop suggestions from specific people.
- Provide a human escalation route for harmful or urgent issues.
- Do not make a user responsible for bringing a minimum number of friends or people.
- Volunteer status is opt-in and revocable.

### 15.5 Legal/policy review

Before production launch, have the institute review privacy notice, consent language, data retention, vendor agreements, and applicable Indian data protection obligations. The development team should not represent the implementation as legal compliance without review by qualified counsel.

---

## 16. Testing and acceptance criteria

### 16.1 Core acceptance criteria

**Onboarding**
- A new WhatsApp user can create an account without a manual admin creating the user first.
- The system records consent choices separately.
- The user can skip optional questions and complete onboarding later.
- Unverified users are not labelled as verified alumni.

**Location**
- A user can share or select a location and set an expiry.
- Expired location is excluded from discovery.
- API responses never reveal raw location coordinates to other alumni.
- A user can change the maximum travel time.

**Availability**
- A user can save a manually entered availability window.
- Invalid or ambiguous times are rejected or confirmed with the user.
- Matching uses actual time overlap and timezone conversion.

**Discovery**
- Only discoverable, non-blocked users are returned.
- Interest matching works with normalized interest IDs.
- When a route provider is configured, a person is counted as reachable only if estimated road time is within that person's maximum travel limit.
- When no route provider is configured, the API clearly labels distance-only/mock results and does not claim a 15-minute drive guarantee.

**Meetups**
- A user can create a draft/proposed meetup.
- Invitees can accept/decline individually.
- Meetup cannot be marked confirmed until confirmation rules pass.
- Duplicate webhook deliveries do not create duplicate messages, invitations, or attendance records.
- Completed meetups can generate feedback requests and contribution events.

**WhatsApp**
- Webhook signature validation rejects invalid requests.
- Inbound message handling is idempotent.
- Outbound failures are logged with retryable/non-retryable classification.
- The app can operate with a fake WhatsApp provider in local tests.
- If Groups API capability is false, no group-create request is attempted.
- If a Groups API group is created, users are invited using the returned invite link and joined state comes from a participant webhook, not from invite dispatch.

**Badges and volunteer view**
- Badge qualification is deterministic and configurable.
- The same attendance cannot award duplicate credit.
- Declining an invite does not remove a badge or reduce a score.
- Institute volunteer list excludes users who have not opted in.

**Activity digest**
- Only consented participants and approved information appear.
- Exact coordinates/private venue information are not exposed.
- User can revoke photo/highlight consent and trigger removal.

**Subsidy rules**
- A rule cannot be used before admin approval.
- Calculated benefit respects minimum headcount, eligible expenses, percentage and cap.
- Estimated subsidy is clearly distinguished from approved/redeemed subsidy.

### 16.2 Required test categories

- Unit tests for each domain service.
- API tests for authentication, permissions, errors and pagination.
- Database integration tests for PostGIS and constraints.
- Webhook contract tests using recorded/synthetic Meta payloads.
- Provider adapter tests using fakes/mocks.
- Timezone and daylight-saving tests for time parsing (even though MVP initially targets India, do not hard-code assumptions into core logic).
- Load test for discovery and webhook ingress before launch.
- Security tests for unauthorized admin access and data leakage.

### 16.3 Seed data

Provide a development seed script that creates:
- One institute.
- At least 30 fictional alumni distributed across 3–4 city regions.
- Several batches and departments.
- A small normalized interest catalogue.
- Sample locations with different travel preferences.
- Manual availability windows across a weekend.
- At least 4 sample venues.
- Sample meetups in different statuses.
- A few badge definitions and contribution events.
- One institute campaign targeting 2–3 regions.
- One example institute subsidy rule and one vendor discount.

All seed users and phone numbers must be fictional test data.

---

## 17. Implementation plan for the AI coding agent

Implement the following milestones in order. Do not jump ahead unless a prerequisite is complete.

### Milestone 0 — Repository and infrastructure

Deliver:
- FastAPI app booting locally.
- PostgreSQL + PostGIS and Redis in Docker Compose.
- Settings/config management.
- SQLAlchemy session management and Alembic.
- Health endpoint `/health/live` and readiness endpoint `/health/ready`.
- pytest setup, lint/format/type-check tooling.
- `.env.example` with placeholders only.
- README with local setup commands.

Acceptance: clean clone can be started with documented commands; migrations run; health checks pass.

### Milestone 1 — User identity, consent and onboarding

Deliver:
- User, alumni profile, consent and profile facts models.
- User repository and domain services.
- WhatsApp inbound webhook with fake adapter support.
- Minimal conversational state machine for onboarding.
- Profile view/update endpoints.
- Basic admin verification status update.

Acceptance: a synthetic inbound WhatsApp message can create a user and collect a few profile facts; consent is stored; optional questions can be skipped.

### Milestone 2 — Interests, location and availability

Deliver:
- Interest taxonomy and user-interest relationship.
- Location sharing endpoint/conversation action with expiry.
- Travel preference model and endpoint.
- Manual availability endpoints and WhatsApp conversational entry.
- Privacy filters for location and availability.

Acceptance: test users can be seeded and location/availability are persisted; expired locations are filtered; coordinates never appear in public profile responses.

### Milestone 3 — Discovery and meetup lifecycle

Deliver:
- Deterministic interest and availability matching.
- Nearby alumni endpoint.
- Meetup/participant models and lifecycle state machine.
- Invitation and RSVP endpoints/actions.
- Basic WhatsApp one-to-one invitations and confirmations via fake/real adapter.

Acceptance: create a meetup, invite a subset of matched alumni, accept/decline, confirm and complete it end to end.

### Milestone 4 — Road travel-time venue ranking

Deliver:
- Routing provider interface and fake matrix provider.
- Candidate venue model/list.
- Venue recommendation service.
- Per-user maximum travel-time filtering.
- Top venue ranking and explanation fields.

Acceptance: tests prove that a candidate is counted only when route duration is within that user's maximum; fallback behaviour is clearly marked when no real provider is set.

### Milestone 5 — Admin dashboard and institute operations

Deliver:
- Minimal authenticated admin UI/API.
- Alumni list/search and verification view.
- Meetup monitoring and moderation/report workflow.
- Campaign model and region targeting basics.
- Volunteer opt-in and admin candidate view.

Acceptance: institute admin can find opted-in volunteers by region and create a campaign targeting two or three regions.

### Milestone 6 — Badges, activity digest and connection prompts

Deliver:
- Contribution event ledger.
- Configurable badge definitions and badge evaluator.
- Attendance confirmation/feedback.
- Activity highlight consent and digest builder.
- Opt-in introduction request and connection prompt workflow.

Acceptance: completed/confirmed activity awards correct badges, weekend highlights require consent, and introduction suggestions require mutual opt-in.

### Milestone 7 — Institute discounts and vendor offers

Deliver:
- Discount offer rules and approvals.
- Benefit calculation service.
- Redemption tracking without payment processing.
- Campaign-to-offer relationship and admin screens.

Acceptance: a configurable rule such as “10 or more attendees, 10% institute contribution, subject to cap” calculates correctly and remains labelled pending/approved/redeemed.

### Milestone 8 — Production WhatsApp integrations and operational hardening

Deliver:
- Real Meta Cloud API adapter.
- Approved message templates and opt-in flows.
- Webhook retry/idempotency and monitoring.
- Capability-gated Groups API adapter if OBA eligibility is confirmed.
- Group lifecycle and participant webhooks.
- Deployment, backups, alerting, retention jobs and production runbook.

Acceptance: staging environment successfully sends/receives one-to-one messages; Groups API behaviour is demonstrated only if eligibility is confirmed; fallback works otherwise.

---

## 18. Environment variables

Create `.env.example` with names and dummy placeholders only.

```dotenv
APP_ENV=local
APP_NAME=alumni-connect
API_V1_PREFIX=/api/v1
SECRET_KEY=replace-me
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/alumni_connect
REDIS_URL=redis://localhost:6379/0

DEFAULT_INSTITUTE_TIMEZONE=Asia/Kolkata
LOCATION_DEFAULT_TTL_HOURS=24
LOCATION_MAX_TTL_HOURS=168

WHATSAPP_PROVIDER=fake
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_BUSINESS_ACCOUNT_ID=
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_APP_SECRET=
WHATSAPP_VERIFY_TOKEN=
WHATSAPP_API_VERSION=
WHATSAPP_GROUPS_ENABLED=false
WHATSAPP_OBA_CONFIRMED=false

LLM_PROVIDER=fake
LLM_API_KEY=
LLM_MODEL=

ROUTING_PROVIDER=fake
ROUTING_API_KEY=
PLACES_PROVIDER=fake
PLACES_API_KEY=

OBJECT_STORAGE_ENDPOINT=
OBJECT_STORAGE_BUCKET=
OBJECT_STORAGE_ACCESS_KEY=
OBJECT_STORAGE_SECRET_KEY=

ADMIN_BOOTSTRAP_EMAIL=
ADMIN_BOOTSTRAP_PASSWORD=
```

Never commit a real `.env` file. Avoid using a real personal phone number in local development.

---

## 19. Operational considerations

### 19.1 Backups and recovery

- Automated PostgreSQL backups and periodic restore tests.
- Redis is not the source of truth for user or meetup state.
- Object storage lifecycle rules and backup/versioning for important media.
- Document restore steps and recovery objectives before production launch.

### 19.2 Observability

Monitor:
- Webhook delivery and processing latency.
- Webhook signature failures and duplicate rates.
- WhatsApp send failures and template rejection rates.
- LLM latency, tool errors and token/cost usage.
- Routing provider errors, quotas and cost.
- Queue depth and failed background jobs.
- Database performance for geospatial queries.
- Nudge volume, opt-out rate and negative feedback.
- Meetup conversion and attendance metrics.

### 19.3 Cost controls

- Use deterministic filters before calling the LLM.
- Avoid an LLM call for simple commands that can be parsed by rules.
- Cache normalized interest and venue lookup data.
- Batch route matrix requests and pre-filter candidates before calling the provider.
- Apply per-user and per-campaign limits to discovery, messages and LLM use.
- Keep message templates short and purposeful.
- Measure cost per completed meetup, not just cost per message.

---

## 20. Open decisions to resolve before production

The AI coding agent should not block MVP development on these questions; use adapters/defaults and document the selected temporary configuration. Resolve them before production rollout:

1. **WhatsApp account eligibility:** Can the institute's business identity obtain OBA status and Groups API eligibility? If not, use one-to-one WhatsApp coordination plus backend meetup rooms.
2. **Routing provider:** Which provider has suitable driving-time coverage, route matrix limits, data terms, and price for the target city? Compare real results with test journeys.
3. **Places provider:** Which provider can return reliable venue details, capacity/suitability signals, and current place data? Admin-curated venue list is an acceptable starting point.
4. **Alumni verification:** Will the institute provide a batch/department roster later, or will verification be manual using institute email/documents/approved references?
5. **Badge thresholds:** Confirm the number of completed meetups and volunteer actions required for each badge.
6. **Subsidy policy:** Confirm budget owner, cap, eligible expenses, approval workflow, tax/receipt handling, and how participants see the offer terms.
7. **Digest privacy threshold:** Decide minimum group size and whether names/photos can be included. Default should be aggregate count and broad area only.
8. **Human moderation:** Identify who handles abuse reports, event complaints, and volunteer coordination.

---

## 21. MVP release definition

The MVP is ready for a controlled pilot when:

- A user can onboard through WhatsApp and control consent.
- Users can set profile, interests, approximate location, travel-time limit, and manual availability.
- A user can discover eligible alumni.
- A user can propose a meetup, invite people, collect RSVPs, and confirm the event.
- Venue ranking can evaluate road travel time through a real configured routing provider, or the pilot explicitly labels the routing component as mock and does not claim actual drive times.
- Meetup completion and attendance are recorded.
- The institute admin can inspect users/meetups and moderate reports.
- Nudge and messaging consent/opt-out are respected.
- Logs, backups, error handling, and basic monitoring are in place.
- No critical privacy/security tests fail.

Badges, activity digest, connection prompts, institute campaigns, and subsidies are the next release layer unless the pilot has enough time and verified operational ownership to include them safely.

---

## 22. Official documentation references

The implementation agent must re-check the current versions before coding provider-specific integrations.

1. Meta WhatsApp Business Platform overview: https://developers.facebook.com/documentation/business-messaging/whatsapp/overview
2. Meta WhatsApp Groups API overview: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups
3. Meta Groups API get started: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/get-started
4. Meta Groups API group messaging: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/groups-messaging
5. Meta Groups API management reference: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/reference
6. WhatsApp Business Messaging Policy: https://whatsappbusiness.com/policy/
7. FastAPI documentation: https://fastapi.tiangolo.com/
8. SQLAlchemy documentation: https://docs.sqlalchemy.org/
9. PostgreSQL documentation: https://www.postgresql.org/docs/
10. PostGIS documentation: https://postgis.net/documentation/
11. Alembic documentation: https://alembic.sqlalchemy.org/

---

**End of TDD.**
