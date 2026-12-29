# Local architecture

The existing Windows Compose project is dograh-local. Only nginx publishes ports to 127.0.0.1. The UI uses the internal API name api:8000. PostgreSQL with pgvector persists relational and vector data, Redis supports queues, MinIO stores objects. The API image also starts the ARQ worker. The production-mode Next.js standalone server runs in its own container. Internal ports are not browser URLs.

The VONA API layer copies api/app.py and the Twilio provider over the matching community runtime, retaining the release entrypoint, Pipecat, dependencies and migrations. Extend its copy list explicitly for future API edits. The web image compiles ui/src with the community edition and lockfile. Never overlay enterprise modules without a separate entitlement.

## Provider compatibility

New selections prefer an active eligible Google connection in manual mode, with [Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) and Thai realtime language only when the catalog allows the values. Existing choices take precedence. The [Gemini Live 1](https://ai.google.dev/gemini-api/docs/models/gemini-live-1) model is not registered in the pinned release. Keep the registry default. Before adding it, check the SDK, streaming adapter and catalog in a separate branch and test interruption, tool calls and Thai audio. Model availability in a particular account has not been tested.

[Phase 3A](CONNECTIVITY.md) keeps app-network internal. The API and its ARQ worker also attach to an internal voice-link with an allowlisted TLS relay. Only the relay joins provider-wan. The gateway preserves end-to-end TLS for clients including aiohttp, HTTPX and websockets. No public telephony endpoint or inbound tunnel is installed.

## Local telephony

[Phase 3B.2](TELEPHONY.md) layers the scoped manager, signing configuration, redaction, pipeline entry and synthetic processor over the local 3A image. Only the API and Asterisk share ari-link. Asterisk shares sip-lab with the disposable client. Both bridges are internal. The registered VONA ARI transport handles media. The lab processor replaces inference only in the private ARI profile and refuses unrelated assignments. PostgreSQL stores lab runs in a separate workspace. See [security and rollback](TELEPHONY_SECURITY.md).

## Inbound-first voice testing

The [Thai Voice Lab](AI_INTEGRATION.md) separates offline calibration on 2000 from synthetic voice on 2001. The current profile enforces inbound-only provider dispatch. One local API process holds the lab credential in memory. This is a development profile. See [privacy boundaries](PRIVACY_READINESS.md) before considering any commercial caller audio.
