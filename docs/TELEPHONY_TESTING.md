---
title: Local SIP and audio tests
description: Run deterministic calls, measure media and diagnose the first failing boundary.
---

# Local SIP and audio tests

## Prerequisites

Start the base services and lab, then wait for a healthy listener. From `D:\Project\VONA`, use [the management commands](TELEPHONY.md). Run only one test at a time to keep the per-workflow counter attributable. Let the machine idle before measuring. Do not connect a real trunk or change the lab model.

## Test sequence

1. Run `health` then `isolation`. Check for 401 without ARI credentials, the registered generated application, internal routes and unsigned media close code 4401. `Connectivity.ps1 check` additionally conducts outbound, unauthenticated provider probes.
2. Run `test-echo`. SIPp sends an unauthenticated OPTIONS request. The disposable Python harness tests invalid and valid REGISTER, two denied extensions, a two-peer call, echo in both G.711 formats and WAV playback. Unavailable idle endpoints are normal after unregister.
3. Run `test-vona` to send silent frames followed by 440 Hz to 2000. The client expects a different 880 Hz tone over RTP. `test` combines both suites. `test-abandon` drops the socket without BYE and waits 46 seconds before checking cleanup.
4. Read `logs`. Match the 16-character synthetic Call-ID to the PBX channel, Stasis events, workflow run and audio counters. Check the completed-run delta, sample counts, channel count and bridge count. `verify_run.py` uses a read-only transaction scoped to the configured organization, workflow, number and ARI configuration.
5. Run `restart`, `health` and `test`. For concurrency use `benchmark -Width 1`, then 2 and 3 only if CPU, memory, task counts and latency leave headroom. Each width uses two batches. Collect live resource snapshots separately with `docker stats`. Use `sample` for 20 sequential calls. Keep the first cold call separate.

## Interpret measurements

- `setup_ms` measures initial INVITE through the authenticated final response. `first_rtp_ms` starts after setup. `signal_ms` measures first transmitted tone to first matched returned frame. Playback starts its clock when the media loop begins. These clocks overlap.
- `stasis_age_ms` compares event timestamp to manager handling on the shared Docker clock. It includes scheduling and state lookup. `external_media_ms` covers the channel creation request. `first_signal_ms` starts when the processor is constructed. None measures end-of-speech to human-perceived words.
- The harness checks RTP source, payload type, payload size and frequency energy. It requires at least 30 matching frames and normally stops at 50. A short terminal playback frame is allowed within one frame of the expected length. Sequence gaps fail the test. Leading and trailing loss, reordering, perceived clipping and jitter require additional instrumentation.
- Keep results by build, temperature and concurrency. Sort each series, average the two middle values for 20 observations and take observation 19 for nearest-rank p95. Never extrapolate a PSTN service-level objective from a tone.

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| PBX down or module missing | Check image tag, signed package availability, protected mount paths, addresses, CPU and memory. Review the restricted CLI module list. |
| 401 repeats or SIP timeout | Verify endpoint identity, protected SIP files, private UDP binding, registration expiry and client network. Keep authentication enabled. |
| ARI 401 or no listener | Check password pairing privately, manager flag, API readiness, generated app and ARI network. Allow reconnect backoff after restart. |
| 404 or hangup at Stasis | Inspect exact dialplan, enabled extension, owned workflow definition and keyless lab selection. Never point 2000 at a customer agent. |
| Missing external channel or 4401 | Check `vona_media`, per-call configuration, signed routing values and shared key. Check PBX address and WebSocket subprotocol. |
| No tone, one-way audio or wrong speed | Compare input peak, sample counts, RTP peer, PCMU payload 0, 20 ms cadence and client frequency. Check CPU pressure and the 9 s inactivity timer. |
| Stale call or early hangup | Correlate StasisEnd and disconnect. Wait for the 45 s ceiling. Drain before PBX restart. Never flush Redis. |
| Provider unavailable | The fixture needs no inference. Check the Phase 3A gateway separately. Do not weaken the allowlist. |

## Deferred Thai evaluation

Use [the synthetic workflow](../deploy/vona/telephony/thai.json) as a starting point in a separately approved trial. Test สวัสดีครับ, คุณคือใคร, วันนี้เปิดกี่โมงครับ, ขอเปลี่ยนเวลานัดเป็นพรุ่งนี้ได้ไหม, เดี๋ยวก่อนครับ ผมเปลี่ยนใจ, ขอคุยกับเจ้าหน้าที่ได้ไหม and ขอบคุณครับ แค่นี้ครับ. Verify AI identification, concise language, correction, safe refusal, interruption and transfer limits. A successful calibration run does not execute that prompt.
