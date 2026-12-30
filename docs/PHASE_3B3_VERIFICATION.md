---
title: VONA Phase 3B.3 verification
description: Measured Gemini 4 Live sessions, private SIP transport, safety controls and remaining validation.
---

# VONA Phase 3B.3 verification

See the [31 December 2026 rhythm review](THAI_RHYTHM_REVIEW.md) for the five-session ledger, exhausted local permits and offline candidate results. The original four-session measurements below remain historical.

## Scope

The on-device run used Docker Desktop on the Celeron N5095, project `dograh-local`, API `localhost/vona-api:1.55.0-3b3` and Asterisk 22.9.0. The starting Git revision was `5c0a0baa`. See the [operator guide](AI_INTEGRATION.md), [privacy review](PRIVACY_READINESS.md) and [cost scenarios](AI_COST_ANALYSIS.md). The initial transport checkpoint preceded authenticated Google requests. Model discovery succeeded and four approved, sequential synthetic Live sessions completed. No PSTN route, microphone, paid provider or external business action was used.

## Acceptance evidence

| Check | Result | Evidence and scope |
| --- | --- | --- |
| Local deployment and authentication | PASSED | Eight healthy services. Dashboard root redirects, API health and authorized lab access work. PostgreSQL revision 7382d3120bcd, Redis, MinIO and worker checks passed. |
| Existing data | PARTIALLY VERIFIED | Three users and three organizations before and after. Four workflows became five with the lab addition. Same volumes. No byte-level comparison or restore drill. |
| Registration and calibration | PASSED | 1001 and 1002 registered in 12.6 and 21.9 ms. Wrong credentials rejected. PCMU and PCMA echo, playback and two concurrent local calls worked. 2000 remains on workflow 4. |
| Local workflow and media | PASSED | Organization 3, configuration 2, workflow 5, definition 6 on 2001. Three offline calls including PBX recovery and a separate API rebuild. Local audio and clean teardown verified below. |
| Inbound-only controls | PASSED | Eight blocked request checks returned 403. Worker guard covered by local test. No external dialplan route. No live destination was used. |
| Network controls | PASSED | Loopback publications only on 3010, 8000 and 9000. ARI denied anonymous access with 401 and unsigned media closed with 4401. Isolated PBX and SIP networks. Unapproved DNS, SNI and direct egress blocked. Seven approved TLS probes, Gemini and OpenAI WS upgrade 101, Deepgram denied unauthenticated access. |
| Credential entry and Free Tier safeguards | PARTIALLY VERIFIED | Password field and microphone denial inspected. Single-use ticket replay rejected. One session at a time and five 90-second reservations maximum. No key persisted by the lab. Operator confirmed Free Tier. The lab cannot independently audit project billing. |
| Direct interaction | PARTIALLY VERIFIED | Private synthetic prompt preview returned 37,920 samples at 16 kHz. Automated clients exercised the same stream endpoint. Browser speaker output and microphone use were not tested. |
| Local regressions and error guards | PASSED | Eight isolated voice tests after model selection including simulated provider events, pagination, limits and accounting. SIP, gateway and health checks rerun. This is a targeted suite. |
| Timing, usage and paid-equivalent estimator | PARTIALLY VERIFIED | Provider events and latency measured. Modality totals are incomplete. See cost scenarios. |
| Google authentication and model listing | PASSED | The backend used the operator's in-memory key. Two pages returned 75 unique models. The list included gemini-3.5-flash-lite with generateContent and gemini-4-live with bidiGenerateContent. gemini-live-1 had no advertised methods. |
| Realtime, native audio and cleanup | PASSED | Four successful gemini-4-live sessions, two Direct and two private SIP. All recorded end events without provider error. |
| Thai multi-turn, corrections and language switch | PARTIALLY VERIFIED | Two presets produced expected transcript indicators and signal in six checks each. See limitations below. |
| Interruption | PARTIALLY VERIFIED | Server interruption and flush observed. No measurement at the listener's ear. |
| SIP-to-AI | PASSED | Real Gemini audio on a local PBX. Runs 95 and 96 returned active RTP and left no channels or bridges. |
| Human naturalness, intelligibility, PSTN and microphone | NOT TESTED | Synthetic inputs only. |
| 800 ms typical response objective | FAILED | Both measured warm packet proxies exceeded target. Meaningful speech timing still requires listener annotation. |
| Rollback and privacy documentation | PASSED | Recovery and data handling documented. Rollback execution and legal certification are outside this result. |

## Gemini 4 Live evidence

Four sequential sessions used 121.390 connected seconds, 360 reserved seconds and 4/5 permits. No automatic retry or tool call. User-supplied audio, account keys and full captions were excluded from the report.

| Path | Voice | Connected s | Sent audio s | Active input s | Generated audio s | Ready ms | First generated ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | Aoede | 48.806 | 21.86 | 10.30 | 26.71 | 1469.4 | 2020.4 |
| SIP 95 | Aoede | 12.597 | 10.96 | 1.44 | 7.53 | 1885.1 | 2506.6 |
| Direct | Kore | 45.746 | 21.86 | 10.30 | 25.32 | 1516.6 | 1879.3 |
| SIP 96 | Aoede | 14.241 | 12.40 | 1.44 | 7.61 | 1732.4 | 2333.3 |

Ready and first generated share a session start. Generated PCM includes cancelled material. Input less active input is 43.60 seconds of inactive frames sent across the four sessions. Silence at the listener is unknown. The direct connection sends fixed prompts and trailing silence, while SIP streams continuously after readiness. Real time, audio duration and usage are different quantities.

Both voices returned active PCM, Thai caption indicators for AI disclosure, 14:00 check-in, THB 3,600 for two nights, the correction to THB 5,400, then English output with a noon indicator and a Thai parking reference after interruption. Phrase indicators can miss negation or other errors. They establish no accent, prosody or factual score. Direct samples received at 24 kHz were 641,043 and 607,683 respectively. Kore had zero samples at absolute amplitude 32,760 or above and RMS 5,527.5. Aoede was tested before that counter existed.

### Latency in milliseconds

| Interval | n | Min | Mean | P50 | P90 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct connect | 2 | 368.1 | 380.4 | 380.4 | 392.7 | 392.7 | 392.7 | 392.7 |
| Direct last active input to generated PCM | 12 | 1197.5 | 1380.11 | 1355.15 | 1526.1 | 1733.4 | 1733.4 | 1733.4 |
| SIP connect | 2 | 378.2 | 473.05 | 473.05 | 567.9 | 567.9 | 567.9 | 567.9 |
| SIP last active input to generated PCM | 2 | 1147.1 | 1239.25 | 1239.25 | 1331.4 | 1331.4 | 1331.4 | 1331.4 |
| Direct synthetic interrupt command to flush event | 2 | 373.2 | 489.05 | 489.05 | 604.9 | 604.9 | 604.9 | 604.9 |

Percentiles above P50 use nearest rank. Small samples make tail estimates unstable. The raw 15 direct packets include 7.7, 18.3 and 19.1 ms events immediately before interruption. The filtered result excludes packets within 500 ms before a provider flush as possible stale audio. Both series appear in the latency command. The filter is a diagnostic heuristic. Neither series measures first meaningful speech at the ear. Dispatching flush locally took 0.93 and 10.16 ms for direct sessions and 12.66 ms on SIP 95. Server dispatch does not establish playback cancellation within 250 ms.

| SIP run | Setup ms | RX packets | Active after prompt | First return after setup ms | Active TX to RX ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 95 | 1835.5 | 609 | 114 | 10933 | Not instrumented |
| 96 | 257.8 | 686 | 114 | 11152 | 1592.0 |

Each test includes an intentional eight-second lead for the introduction and a fixed synthetic question. The new timer on run 96 spans the last active 20 ms caller packet sent to the first active return detected after the fixture. Zero RTP sequence discontinuities and zero near-full-scale packets on this run. Both calls matched 72 active fixture frames, rejected zero, used definition 6, and ended without recording or transcript URLs. Run 95 observed an interruption during the test. Run 96 did not. No human assessed the SIP answer.

API/PBX resource snapshots during direct testing were 3.47% / 2.32% CPU and 841.8 / 6.438 MiB. The SIP test window showed 49.95% / 12.56% and 842.2 / 7.336 MiB. A later sample near teardown showed 89.90% / 3.21% and 850.8 / 6.863 MiB. Sampling was asynchronous and includes host activity. No peak, sustained capacity or leak conclusion follows.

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

After the model change the API reported gemini-4-live with no saved key, no permit and zero Live attempts. The eight outbound checks, unauthenticated access denial, local preview, ticket replay rejection and 2001 offline path passed again. A local stub exercised the multi-turn operator script and a simulated flush. These were offline checks before authenticated inference.

## Post-session regression

The API stayed running throughout live testing. Inbound-only guards rejected all eight requests with HTTP 403. Unauthenticated ARI returned 401, unsigned media returned 4401, isolation checks passed, and no new ports appeared. A subsequent 2000 test returned the 880 Hz calibration signal with 50 matches and no sequence gaps. Its 1185.6 ms tone interval illustrates variability. The new listen command was exercised with a mock launcher including six denial conditions. Live browser speaker playback remains for the operator.

## Next validation

Use `Voice.ps1 status`, `test-direct`, `test-sip`, `regression`, `latency` and `cost` as described in the guide. Run `discover` only after operator confirmation. Stop on missing eligibility, permission failure or quota exhaustion. Keep the remaining attempt for a supervised listening test. Record separate timings for provider output, scheduled playback and receiver audio. A listener must mark the first meaningful word. Keep cancellation timing separate from response recovery.

The [115 synthetic cases](THAI_VOICE_CASES.json) were checked for structure and distinct IDs. They are an evaluation set. Only reviewed fixtures can enter the live path. Require authorization, privacy, security and factual reliability independently of the weighted score. Rate naturalness and accent 30%, conversational intelligence 20%, answer accuracy 20%, response latency 15%, emotional expression 10% and cost 5%. Use Thai-speaking listeners for subjective scores. No quality score exists yet.

## Review boundaries

The runtime relies on one API process for volatile credentials and mutual exclusion. Do not scale workers or share the lab across tenants without a different concurrency and credential design. Free Tier testing excludes arbitrary audio. Before production, validate forced disconnects, residual playback at the receiver, per-turn semantic accuracy and reconciled provider costs. A real inbound call also needs a contracted number and trunk, authenticated private ingress or a hardened SIP edge, RTP routing, privacy review, monitoring and explicit approval.
