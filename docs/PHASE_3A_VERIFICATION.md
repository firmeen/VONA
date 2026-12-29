# Phase 3A verification — 29 December 2026

Tested against the local dograh-local installation using the 1.55.0-3a VONA API image. All seven services were healthy at completion. The N5095 took about five minutes for API cold startup, including a transient unhealthy state. The final connectivity command returned exit code 0.

| Live probe | Observation |
| --- | --- |
| Twilio incoming API host | Verified TLS, HTTP 401 from the unauthenticated accounts endpoint |
| Google Generative Language | Verified TLS, HTTP 403, Gemini Live WSS upgrade 101 |
| OpenAI | Verified TLS, HTTP 401 from aiohttp and HTTPX, Realtime WSS upgrade 101 |
| Deepgram | Verified TLS, HTTP 401 including WSS handshake rejection |
| ElevenLabs, Cartesia, Anthropic | Verified TLS, HTTP 401 each |
| Denied from API | Direct IP, unapproved DNS name, unapproved TLS SNI, plain HTTP |
| Denied from UI, PostgreSQL, Redis, MinIO | Gateway and direct public IP blocked in each service network namespace |
| Application | localhost ports 3010, 8000 health and 9000 live returned 200. Login HTML title VONA AI, brand mark 200, OpenAPI title VONA API |
| Private dependencies | Authenticated SELECT 1, Redis PING, existing MinIO bucket access, ARQ heartbeat age 9 seconds |
| Preservation | Same storage container IDs and schema 7382d3120bcd. Counts remained 2 users, 2 organizations, 3 workflows and 1 workflow run |
| Mock checks | 7 passed in a network-disabled container, including credentials, unsupported voice, matching and absent number, malformed data and transport failures |

The probes used aiohttp 3.14.5, HTTPX 0.29.0 and websockets 17.4. The ARQ worker and API share the tested network namespace. No provider keys or telephone numbers were supplied to external probes. No paid inference, authenticated provider session, webhook change, telephone call, media stream or rollback was tested. No public endpoints were enabled. Data checks covered counts and storage identity, without comparing private contents.

See [Connectivity](CONNECTIVITY.md) for the policy, recovery steps and limitations.
