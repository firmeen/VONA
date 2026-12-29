---
title: VONA Phase 3B.3 verification
description: Local acceptance evidence before Google authentication and a checklist for the remaining trials.
---

# VONA Phase 3B.3 verification

## Scope

The on-device run used Docker Desktop on the Celeron N5095, project `dograh-local`, API `localhost/vona-api:1.55.0-3b3` and Asterisk 22.9.0. The starting Git revision was `5c0a0baa`. See the [operator guide](AI_INTEGRATION.md), [privacy review](PRIVACY_READINESS.md) and [cost scenarios](AI_COST_ANALYSIS.md). The initial transport checkpoint preceded authenticated Google requests. A subsequent read-only model discovery succeeded. No live session was attempted. No PSTN route, microphone, paid provider or external business action was used.

## Acceptance evidence

| Check | Result | Evidence and scope |
| --- | --- | --- |
| Local deployment and authentication | PASSED | Eight healthy services. Dashboard root redirects, API health and authorized lab access work. PostgreSQL revision 7382d3120bcd, Redis, MinIO and worker checks passed. |
| Existing data | PARTIALLY VERIFIED | Three users and three organizations before and after. Four workflows became five with the lab addition. Same volumes. No byte-level comparison or restore drill. |
| Registration and calibration | PASSED | 1001 and 1002 registered in 12.6 and 21.9 ms. Wrong credentials rejected. PCMU and PCMA echo, playback and two concurrent local calls worked. 2000 remains on workflow 4. |
| Local workflow and media | PASSED | Organization 3, configuration 2, workflow 5, definition 6 on 2001. Three offline calls including PBX recovery and a separate API rebuild. Local audio and clean teardown verified below. |
| Inbound-only controls | PASSED | Eight blocked request checks returned 403. Worker guard covered by local test. No external dialplan route. No live destination was used. |
| Network controls | PASSED | Loopback publications only on 3010, 8000 and 9000. ARI denied anonymous access with 401 and unsigned media closed with 4401. Isolated PBX and SIP networks. Unapproved DNS, SNI and direct egress blocked. Seven approved TLS probes, Gemini and OpenAI WS upgrade 101, Deepgram denied unauthenticated access. |
| Credential entry and Free Tier safeguards | PARTIALLY VERIFIED | Password field and microphone denial inspected. Single-use ticket replay rejected. One session at a time and five 90-second reservations maximum. No key persisted by the lab. Project tier and actual quota need operator confirmation. |
| Direct interaction | PARTIALLY VERIFIED | Private synthetic prompt preview returned 37,920 samples at 16 kHz. No browser microphone or conversational audio evaluation. |
| Local regressions and error guards | PASSED | Eight isolated voice tests after model selection including simulated provider events, pagination, limits and accounting. SIP, gateway and health checks rerun. This is a targeted suite. |
| Timing, usage and paid-equivalent estimator | PARTIALLY VERIFIED | Local distributions and example cost arithmetic reproduced. No live usage metadata, provider latency or billing reconciliation. |
| Google authentication and model listing | PASSED | The backend used the operator's in-memory key. Two pages returned 75 unique models. The list included gemini-3.5-flash-lite with generateContent and gemini-4-live with bidiGenerateContent. gemini-live-1 had no advertised methods. |
| Realtime compatibility | PARTIALLY VERIFIED | Selected gemini-4-live for its explicit capability and published Free Tier support. No session established by discovery. |
| Live setup | BLOCKED BY EXTERNAL DEPENDENCY | The API restart cleared the memory-only credential. Re-enter it in the lab and repeat discovery before a bounded synthetic session. |
| Native audio, Thai quality, corrections, multi-turn, interruption, SIP-to-AI and provider cleanup | NOT TESTED | Offline audio and simulated cancellation do not establish model output, naturalness or live cancellation time. |
| Rollback and privacy documentation | PASSED | Recovery and data handling documented. Rollback execution and legal certification are outside this result. |

## Transport measurements

The 20-call run on extension 2000 observed 20 Stasis starts and ends, 1,040 received packets, 1,000 matched tone packets and zero observed RTP sequence gaps. Each row is a separate interval in milliseconds. Do not add them.

| Interval | n | Min | Mean | P50 | P90 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SIP establishment | 20 | 148.6 | 451.55 | 392.9 | 986.1 | 989.5 | 1084.4 | 1084.4 |
| First RTP after setup | 20 | 223.4 | 566.63 | 408.7 | 1134.3 | 1173.6 | 1565.4 | 1565.4 |
| Calibration tone round trip | 20 | 103.1 | 445.22 | 284.25 | 1010.3 | 1047.5 | 1463.4 | 1463.4 |

Stasis event age P50/P95 was 4.4/18 ms, external media setup 24/63 ms and server first signal 68.5/222 ms. Earlier tone medians were 191.65 and 493.8 ms. Long outliers remain even with short ARI setup. Isolate scheduler pressure, media startup and cold worker effects with separate warm and cold samples before tuning. P99 here is the observed maximum. No meaningful-response objective can be scored from these observations.

| 2001 offline run | Setup ms | First active return after setup ms | Input samples | Output samples |
| --- | ---: | ---: | ---: | ---: |
| 67 after rebuild | 4386 | 2645 | 65920 | 35680 |
| 93 after PBX restart | 235.8 | 2372 | 53280 | 35680 |
| 94 after model selection and API rebuild | 694.0 | 2394 | 53280 | 35680 |

The test includes a deliberate 2,000 ms lead. All three runs matched 72 approved input frames and rejected zero. The last two each received 143 active RTP packets. The return was the offline announcement, with no provider session, recording or transcript URL. No channels or bridges remained.

During testing the API snapshot was 2.59% CPU and 871.3 MiB, Asterisk 11.66% and 5.578 MiB. After testing the API was 0.71% and 871.9 MiB, Asterisk 1.19% and 6.176 MiB. Snapshots cannot establish peak use, leak freedom or sustained capacity.

After the model change the API reported gemini-4-live with no saved key, no permit and zero Live attempts. The eight outbound checks, unauthenticated access denial, local preview, ticket replay rejection and 2001 offline path passed again. A local stub exercised the multi-turn operator script and a simulated flush. No model output has been scored.

## Next validation

Use `Voice.ps1 status`, `test-direct`, `test-sip`, `regression`, `latency` and `cost` as described in the guide. Run `discover` only after operator confirmation. Stop on missing eligibility, permission failure or quota exhaustion. Compare one direct session with one synthetic SIP session before more attempts. Record separate timings for provider output, scheduled playback and receiver audio. A listener must mark the first meaningful word. Keep cancellation timing separate from response recovery.

The [115 synthetic cases](THAI_VOICE_CASES.json) were checked for structure and distinct IDs. They are an evaluation set. Only reviewed fixtures can enter the live path. Require authorization, privacy, security and factual reliability independently of the weighted score. Rate naturalness and accent 30%, conversational intelligence 20%, answer accuracy 20%, response latency 15%, emotional expression 10% and cost 5%. Use Thai-speaking listeners for subjective scores. No quality score exists yet.

## Review boundaries

The runtime relies on one API process for volatile credentials and mutual exclusion. Do not scale workers or share the lab across tenants without a different concurrency and credential design. Free Tier testing excludes arbitrary audio. Validate disconnect, stale playback, turn boundaries and cost metadata on real provider frames before using the agent. A real inbound call also needs a contracted number and trunk, authenticated private ingress or a hardened SIP edge, RTP routing, privacy review, monitoring and explicit approval.
