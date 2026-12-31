---
title: Thai speech rhythm review
description: Separate the offline playback findings from the listening trials that still require approval.
---

# Thai speech rhythm review

## 3B.4 follow-up

See [the isolated results](PHASE_3B4_VERIFICATION.md) and [listening form](THAI_VOICE_EVALUATION.md). Baseline and Rhythm remain unchanged. The optional focus profile adds only a correction instruction to Rhythm. Compare it separately to test whether emphasizing the changed value avoids unnecessary repetition without sacrificing accuracy. The old standalone container command below applies to 5e223fc9 only. Use the new offline runner at 3B.4.

VONA-P3B3-VERIFY-001 · 2026-12-31 · **PARTIAL · UNDER REVIEW**

## Evidence and limitations

At inspection the active Compose override matched `phase3b3.yaml`. The image was `localhost/vona-api:1.55.0-3b3` (ID prefix `7d0390f419ec`). Eleven SHA-256 comparisons matched `10ffacd1` for the lab modules, UI, hotel, fixtures, app entry, run pipeline, ARI manager and outbound guard. This does not establish provenance for every dependency. The candidate below was tested separately. No activation, discovery, inference or quota change took place. All eight services remained healthy. The dashboard, lab and API returned 200. The local ledger was at five of five attempts before and after testing. No saved credential or active permit was detected.

| Layer | Evidence | Change or next measurement |
| --- | --- | --- |
| Language | Baseline already discloses AI, limits length, discourages repetitive particles and specifies spoken times. A fixed greeting can still sound scripted. | Baseline is the default. Improved Rhythm adds just a server-defined Thai paragraph on phrase groups, numbers, waiting and correction. No business facts, voice, greeting or VAD changes. Listen before claiming a benefit. |
| Native audio | No approved recording of the original output was available. A caption cannot measure pitch, Thai tones, syllable rate, emphasis or warmth. | Keep gemini-4-live and Aoede fixed. Treat pace, emotion and prosody as prompt goals. No new rate, pitch or affective-dialog parameter. |
| Endpointing | Native activity handling uses START_OF_ACTIVITY_INTERRUPTS. The local PCM threshold marks signal and filters SIP input. It does not independently end a turn. Direct fixtures send a second of silence and keep the player occupied during that tail. It can delay a second prompt. | Preserve endpoint defaults. Record optional provider activity notifications separately. Never add a full second to an observed response or subtract it blindly. Check hesitation and false starts before VAD tuning. |
| Input and transport | A relative sleep per frame adds work to every interval. In a simulated 100-frame schedule with 2 ms of work per 20 ms, total time was 2200 ms. The new monotonic deadline yielded 2000 ms. | Catch-up is limited to half a frame. PCM is unchanged. Actual provider timing is unverified. |
| Direct playback | Reapplying a 25 ms lead for every chunk inserted 10 ms silence even with 15 ms of queued audio. A binary frame after End also scheduled one obsolete source. | Reserve lead on an empty or overdue timeline. Cancel scheduled sources and reject late frames after End. Both defects reproduced in the original JS. Candidate Node harness showed zero extra gap and zero late sources. No physical output timing was measured. |
| Interruption | Each active frame could rearm the packet timer while old audio was still arriving. The old handler accepted tail audio after interruption. | Flag overlapping output. On provider interruption, flush and discard remaining audio and captions up to turnComplete. If the boundary never arrives the timeout remains authoritative. No independent cancelling VAD. SIP already resets the resampler and issues FLUSH_MEDIA. Residual device audio remains unknown. |
| Performance | Startup, queue delay and provider turn delay are distinct. A local snapshot showed API 2.20% CPU and 904.5 MiB, PBX 8.81% and 12.17 MiB. | Measure under comparable load. No causal hardware attribution. |

[Google Live protocol](https://ai.google.dev/api/live) documents interrupted turns and activity notifications. [Capabilities](https://ai.google.dev/gemini-api/docs/live-api/capabilities) explains VAD controls and model limitations. [Asterisk media control](https://docs.asterisk.org/Configuration/Channel-Drivers/WebSocket/) describes flushing queued audio. Already transmitted RTP cannot be recalled.

## Current offline evidence

| Probe | Observations |
| --- | --- |
| SIP registration | 1001 and 1002 returned 200 in 86.0 and 21.3 ms. Invalid authentication returned 401. Two invalid destinations returned 404. |
| 1002, 6000 and 6001 | Local peer, PCMU and PCMA echoes and playback passed. |
| 2000 setup / first RTP / signal, ms | First 4448.5 / 3831.0 / 3748.5. Repeats 1251.6 / 1428.5 / 1307.2 and 460.8 / 705.6 / 587.1. All three returned 50 matched 880 Hz frames and zero sequence gaps. Services had been running for hours. The first observation is not a controlled cold start. |
| 2001 offline | Run 99. Setup 519.4 ms, first signal after setup 2424 ms including a deliberate 2000 ms lead. 72 approved input frames, zero rejected, 143 active packets back, zero sequence discontinuities or near-full-scale packets, no recording or transcript URL. Local announcement only. |
| Test container | One second of 500 Hz, 8→16 kHz and 24→8 kHz. Output 16000 and 8000 samples. First amplitude above 1000 at samples 117 and 58. Steady middle 80% measured 500 Hz in both. Startup crossings skewed the first whole-clip counter. No speech quality inference. |
| Security | Eight policy denials, anonymous lab denial, replay denial, unsigned media 4401, unauthenticated ARI 401, internal Docker networks, private TCP and DNS probes passed. No channel or bridge remained. |

### Timing definitions

Use monotonic milliseconds since each session's start. A local input window groups active chunks across gaps up to 300 ms for diagnostics only. Windows are not utterance or word labels. Track last send, queue wait and high water mark. Activity timestamps mark event receipt. Turn records cover first server content, first and last PCM receipt, first dispatch, optional generation completion, provider turn completion and interruption. The first generated field measures arrival at VONA, not Google compute time. The browser reports its own receive and scheduled start estimates, queue depth and local stop dispatch. Do not subtract browser and server clocks. An acoustic receiver is needed to identify last residual sound, first meaningful word and true response completion.

The [historical transport report](PHASE_3B3_VERIFICATION.md) covers four original sessions. The three apparent 7.7, 18.3 and 19.1 ms responses preceded flush by 138.7, 141.9 and 57.6 ms. They are consistent with overlap, without proof of which words were played. Keep them in the raw series. Exclude only events tagged overlap or within 500 ms before flush from the diagnostic filtered series. This rule can exclude valid audio too. Never interpret dispatch as a listener result.

| Series, ms | n | Min | Mean | P50 | P90 | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historical direct first PCM from start, five-session ledger | 3 | 1472 | 1790.57 | 1879.3 | 2020.4 | 2020.4 | 2020.4 | 2020.4 |
| Historical direct raw warm proxy | 15 | 7.7 | 1107.09 | 1331.1 | 1526.1 | 1733.4 | 1733.4 | 1733.4 |
| Historical direct filtered warm proxy | 12 | 1197.5 | 1380.11 | 1355.15 | 1526.1 | 1733.4 | 1733.4 | 1733.4 |
| Historical SIP warm proxy | 2 | 1147.1 | 1239.25 | 1239.25 | 1331.4 | 1331.4 | 1331.4 | 1331.4 |
| New isolated 20 ms timer overshoot, last run | 50 | 0.29 | 0.84 | 0.41 | 0.64 | 5.22 | 11.06 | 11.06 |

P50 is the median. P90–P99 use nearest rank. The small samples cannot establish tail performance. The timer test runs outside the live worker. The three current tone intervals have mean 1880.93 ms, median 1307.2 ms and all three upper quantiles equal to 3748.5 ms.

## Usage reconciliation

The first four sessions still sum to 62468 reported tokens. The fifth added 2510 tokens and 24.244 connected seconds but sent no caller audio. Do not rate it as a conversation. Across 19 events, 58396 prompt + 5516 output + 1066 thought = 64978 tokens. Identified modalities are 11938 input text, 6962 input audio and 1865 output audio. Residuals of 39496 input and 3651 output lack attribution. No identical usage rows within the individual historical sessions. This does not prove billing semantics.

The parser previously overwrote repeated modality entries. A synthetic 3+4 audio split retained 4 instead of 7. The candidate sums them and preserves unknown counts. Original provider payloads are unavailable, so historical costs cannot be repaired retrospectively. Equal numeric signatures in one turn are flagged, never silently deleted. Ambiguous totals, missing end records and failed sessions prevent a combined estimate. A fresh permit remains consumed on failure. Count generated audio separately from played audio, including cancelled output. Silent frames sent are not listener silence.

At the [published rates](https://ai.google.dev/gemini-api/docs/pricing#gemini-4-live) and THB 34/USD, pricing all residuals as text versus audio gives THB 3.5043 / 7.4568 for all five, or 1.4437 / 3.0721 per connected minute. The fifth session distorts the mix. Keep the original [four-session comparison](AI_COST_ANALYSIS.md). No invoice, complete active-minute duration or confirmed business completion is available.

## Reproduce without inference

Run from the VONA root in PowerShell. The last command uses the existing local image, no network, no writable host mounts and no actual ledger. It tests the candidate code, not the serving process.

```powershell
node deploy\vona\telephony\test_playback.cjs
python -B deploy\vona\telephony\test_voice_operator.py
docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /app/dograh_pcm_cache:rw,size=8m,mode=1777 --cpus 1 --memory 900m --tmpfs /tmp:rw,size=48m -v D:\Project\VONA\deploy\vona\telephony:/candidate:ro -v D:\Project\Dograh-Local\telephony\synthetic.json:/run/vona-lab/synthetic.json:ro -v D:\Project\Dograh-Local\telephony\voice.json:/run/vona-lab/voice.json:ro --entrypoint python localhost/vona-api:1.55.0-3b3 -B /candidate/test_candidate.py
```

The final candidate suite passed 12 API and 4 operator tests, plus the JS scheduler, simulated frame pacing, SIP dispatch and resampler checks. Importing the provider guard required offline URL placeholders and an ephemeral PCM cache. No deployed configuration was changed. Use `Voice.ps1 status`, `health`, `latency` and `cost` as described in the [operator guide](AI_INTEGRATION.md). Local SIP regression creates numerical test-run records. Run only when idle. Do not run the broader egress suite as part of an offline check.

## Activation and rollback

Do not activate without approval. With sessions drained and no armed permit, check the local image tag still matches the running image, preserve the old image with a unique local tag, build the overlay from reviewed sources, then start and health-check it. This can recreate the API and clear the volatile key. The source branch must stay in place. No schema change is needed. An image rollback retags the saved image to the API tag and starts the same profile. The ordinary rollback command would revert to Phase 3B.2 and remove the newer inbound guards. Do not use it for this review. Restore only the review diff by local Git revert after checking for later edits.

## Listening protocol

Offline previews play Windows caller fixtures. The 2001 offline route plays a local announcement. Neither is a Gemini comparison. There are no approved stored comparison recordings. No live allowance remains. Do not reset counters. A separately approved quota policy and at least two new authorized attempts would be required. Verify the model and project before a live test. Only after authorization use `open` for secure entry, `discover` for model listing and `listen` for a direct permit. Each deliberate Start live reserves up to 90 seconds, one at a time. Stop with End. Use no microphone or uploads.

1. Keep gemini-4-live, Aoede, the same device, volume, fixture order and player version fixed. Pick Baseline for one session and Improved Rhythm for the other. Only the latter appends a short Thai style paragraph. SIP stays on baseline. Counterbalance order across listeners when approved.
2. Listen for the AI disclosure. Select time, rate, change, English, breakfast, then interrupt with parking. Check 14:00, THB 3600, correction to 5400, noon and no resumption of obsolete content. Note rushed numbers, split units, repeated particles, inappropriate silence and changes in tone. Ask about availability only if time allows. No transaction may be confirmed.
3. Score each dimension privately from 1 unacceptable, 2 noticeably unnatural, 3 understandable but needs work, 4 natural enough for further trials, 5 highly natural and comfortable. Keep unobserved items blank and do not calculate a total for incomplete forms.
4. Record profile, preset, prompt ID, observation, score and independent checks for facts, privacy, authorization and transaction integrity. Any failed check vetoes acceptance. Never record private caller content. Provisional weighted mean equals sum of score × weight divided by 100. These weights supersede prior review weights only for this comparison.

| Dimension | Weight | Baseline | Improved Rhythm |
| --- | ---: | --- | --- |
| Naturalness and Thai accent | 25 | | |
| Rhythm and pausing | 25 | | |
| Conversational intelligence | 15 | | |
| Answer accuracy | 15 | | |
| Response timing | 10 | | |
| Interruption handling | 5 | | |
| Emotional expression | 5 | | |

Use [cases TH-116 to TH-157](THAI_VOICE_CASES.json) offline only. Groups A–F cover short turns, information, natural follow-ups, interruptions, emotion and fictional restaurant scenarios. The live allowlist remains separate and unchanged.
