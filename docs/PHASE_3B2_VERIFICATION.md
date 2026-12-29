---
title: VONA Phase 3B.2 verification
description: Measured local SIP and VONA media results on Docker Desktop.
---

# VONA Phase 3B.2 verification

You can reproduce the run using the [lab guide](TELEPHONY.md) and [test protocol](TELEPHONY_TESTING.md). Measurements were taken on 29 December 2026 on the Windows N5095 Docker Desktop installation. The checkout was `feature/vona-rebranding` at `444a783d19361ee66b2d7d64b25bb40fb1c03c89` with local changes. The source worktree is `D:\Project\VONA`. The test predated the [local Git checkpoints](UPSTREAM_SYNC.md). No push was made.

## Scope and evidence

| Check | Status | Evidence |
| --- | --- | --- |
| Deployment | PASSED | Existing dograh-local project. Pinned PBX, client and layered 1.55.0-3b2 API built locally. Active operator manifest backed up and updated. |
| Asterisk | PASSED | 22.9.0 via CLI and ARI, healthy Docker probe. CLI confirmed 18 required modules running including PJSIP, ARI, Stasis, chan_websocket, res_websocket_client, res_http_websocket, RTP, μ-law, A-law and resampling. |
| Registration | PASSED | Final full suite 1001 in 30.8 ms, 1002 in 15.0 ms, SIP 200. Wrong SIP digest and unauthenticated OPTIONS each got SIP 401. Both clients unregistered. |
| Internal call and denials | PASSED | 1001 to 1002 setup 34.4 ms, both peers matched 50 frames. Unknown 9999 and synthetic off-plan 900000 got SIP 404. No trunk or external route exists. |
| Echo and playback | PASSED | 6000 PCMU and PCMA both returned 50 matched 440 Hz frames. 6001 returned 80 matched 640 Hz frames, 12,778 samples from 12,800, ending with a 138-byte payload and remote BYE. Difference 2.75 ms. |
| ARI / Stasis | PASSED | Missing credentials returned HTTP 401. Authenticated REST reported the generated app. Manager reconnected after PBX restart. 20 paired caller StasisStart and StasisEnd events in the final series. |
| Workflow activation | PASSED | Local authenticated provisioning created separate organization 3, ARI configuration 2, workflow 4 and definition 5. Two early runs failed authorization until a keyless self-hosted selection was registered in that workspace. No authorization bypass. |
| ExternalMedia and Pipecat | PASSED | Run 39 connected over signed WS, 17,280 decoded input and 17,280 queued output samples, peak 7,164. The caller received 8,320 samples including 50 verified response frames before hanging up. Queued samples differ from received samples and do not establish playout. |
| Repeated calls | PASSED | 20 final calls, 20 completed-run counter increments, 1,041 received RTP packets, 1,001 matching 880 Hz frames, zero observed sequence gaps. ARI returned zero channels and bridges. |
| Lost caller | PASSED | Run 37 skipped BYE. Media ended about 9.8 s after media start. No channels or bridges remained at follow-up. |
| Restart | PASSED | Restarted Asterisk, then repeated the SIP suite. Also stopped PBX and recreated API/PBX with final images. A premature probe saw connection refused during API startup. Health and isolation passed after readiness. Allow several minutes on this hardware. |
| Isolation | PASSED | Actual PBX namespace and SIP-only client denied unrelated service IPs, DNS and direct public IP. SIP side could not reach ARI or API. Private bridge settings and all host bindings checked. Unsigned media closed 4401. |
| Application | PASSED | Dashboard root, login, brand SVG, API and storage checks returned HTTP 200. Chrome showed VONA AI and signup form. Lab login succeeded. Anonymous workflow listing denied. Authenticated listing returned only the lab workflow. |
| Existing data services | PASSED | Same PostgreSQL, Redis and MinIO containers. Schema 7382d3120bcd, Redis PING, bucket check and worker heartbeat passed. Two users, two organizations and three workflows became three, three and four with the dedicated lab. Existing private records were not compared byte for byte. |
| Phase 3A | PASSED | All seven approved hosts completed TLS with expected unauthenticated 401 or 403. Gemini and OpenAI WSS upgraded 101. Deepgram rejected unauthenticated upgrade with 401. Direct IP, plain HTTP, unapproved DNS and SNI denied. Seven mocked Twilio tests passed offline. |
| Thai voice and AI | NOT TESTED | Prepared Thai definition and optional future provider path. No microphone, actual speech model, interruption or external inference test. |
| PSTN | NOT APPLICABLE | No carrier, paid number, external calls or public endpoints in the local scope. |
| Full machine reboot, rollback execution and backup restore | NOT TESTED | Controlled container recovery tested. Retained the running lab. No destructive recovery exercise. |

## Latency and load

Final sequential warm runs 40–59 measured inside the SIP client and server logs matched by Call-ID and channel. Units are milliseconds. Each metric has 20 observations. P95 is the 19th ordered value. Intervals overlap.

| Interval | Median | P95 | Max |
| --- | ---: | ---: | ---: |
| INVITE to final success | 331.15 | 2283.7 | 2484.5 |
| After setup to first RTP | 622.9 | 1257.8 | 2920.2 |
| First 440 Hz transmission to 880 Hz receipt | 493.8 | 1125.2 | 2797.1 |
| Stasis event age at manager handling | 6.15 | 47.3 | 140.1 |
| ExternalMedia creation request | 30 | 157 | 158 |
| Processor construction to first non-silent input | 112.5 | 332 | 1239 |

An earlier warm 20-call sample before final timing instrumentation and waveform improvements returned 191.65 ms median and 357.5 ms p95 for the tone. Workstation load was uncontrolled. Do not infer a cause from the difference. First call after the final rebuild took 1,027 ms setup and 1,673.5 ms from setup to first RTP. The earlier cold call took 6,513.2 ms to first RTP after setup. No human speech latency or carrier performance can be inferred.

Initial concurrency sweep, two batches per width with the first lab image. Docker CPU is per-core percentage. Resource observations are snapshots.

| Width | Successful calls | Setup range ms | API CPU and memory | PBX CPU and memory |
| --- | ---: | ---: | --- | --- |
| Idle after final sweep | 0 | — | 4.50%, 837.9 MiB | 1.11%, 6.86 MiB |
| 1 | 2 | 219.8–420.9 | NOT TESTED separately | NOT TESTED separately |
| 2 | 4 | 566.2–801.5 | 86.87%, 827.8 MiB | 9.55%, 11.59 MiB |
| 3 | 6 | 1000.1–1525.0 | 96.51%, 829.2 MiB | 13.43%, 12.2 MiB |

Keep routine tests at one call. Three local tone calls establish a small functional concurrency check only. The 800 ms meaningful voice goal remains unverified. Investigate startup, database access, scheduling and queue depth before enabling paid models.

## Final operator checks

After the measured sample, the standalone test-vona command produced run 60. A further PBX restart, echo suite and two batches at width two produced successful audio runs 61–64. The final abandoned call produced run 65 with 11,680 input and 11,360 output samples. Its cleanup check found zero channels and bridges. All eight VONA services were healthy. The backup matches Phase 3A, the active manifest matches Phase 3B.2 and the private override matches the backup.

The build, start, stop, restart, status, health, logs, CLI, endpoints, channels, test, test-echo, test-vona, test-abandon, sample, isolation and benchmark commands were exercised. Rollback remains unexecuted.

## Reproduction and files

Use [Telephony.ps1](../deploy/vona/Telephony.ps1), [phase3b2.yaml](../deploy/vona/phase3b2.yaml) and the [telephony directory](../deploy/vona/telephony). The protected operator directory holds `sample.jsonl` and `sample-final.txt`. Run `python deploy\vona\telephony\metrics.py ..\Dograh-Local\telephony\sample-final.txt` before log rotation or API replacement to match the final sample to live server timings. The client records alone retain SIP and RTP timings.

The API changes are in `constants.py`, `logging_config.py`, `services/telephony/ari_manager.py` and `services/pipecat/run_pipeline.py`. The external operator changes are `images.yaml`, `Dograh.ps1` and the protected lab directory. The original private override, gateway rules and provider list were retained. [Security and rollback](TELEPHONY_SECURITY.md) describes the backup layout.
