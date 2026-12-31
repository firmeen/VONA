---
title: Phase 3B.4 offline verification
description: Identify the lab build, separate receiver measurements from simulation and reproduce the offline results.
---

# Phase 3B.4 verification

31 December 2026, Asia/Bangkok. **PARTIAL**. The 3B.3 review remains open. No API restart, inference, PBX call or billing change was authorized. Use the [controlled operator procedure](USAGE_CONTROL.md) for activation prerequisites.

## Provenance

- Windows N5095, 16 GB class, Docker Desktop Linux 29.7.2, Compose 5.3.1, Python 3.13.18. Build at approximately 14:52 +07 from `d041fe8d3280fdd18e4fe8ad5fe3ebe6ac3adeac`, matching OCI revision label. Local 3B.2 base `265fad2fb9a0`. API candidate `localhost/vona-api:3b4-d041fe8d` ID `sha256:0c71e1f4a4b42abda74cf87d1720c3396fcad6a5b134ad94f36079068c554116`. BuildKit metadata may change the image ID between builds. Verify the label and bytes, do not assume identical tags imply identical builds.
- Serving 3B.3 image `7d0390f419ec` remained in place. Earlier comparisons identified the tested modules with `10ffacd1`. Isolated comparison build `3b3-5e223fc9` ID `99a58565a423` used `5e223fc9`. It is distinct from the serving image.
- SHA-256 prefixes of overlay `33a15fbd75f9`, example policy `f011898e6dc5`. API Compose hash before, with disabled example and after removing overlay in config only was `5a5eb0088661` → `c279abf6b63d` → `5a5eb0088661`. The hash includes deployment paths. No actual restart/rollback.
- Seven packaged files were equal to the worktree bytes in the final suite. The test container had no network, one CPU, 900 MiB, a read-only root, synthetic inputs, temporary cache and no actual ledger. Operator tests stub credentials and browser launch. The simulated permit message consumes nothing.

## Reproduction and results

For the exact image, use a clean worktree at the above code SHA, run the build and offline actions in [Usage control](USAGE_CONTROL.md). A later documentation-only HEAD gets its own tag if rebuilt. Run these from the worktree root with Python, Node and Chrome installed.

```powershell
python -B deploy\vona\telephony\test_voice_operator.py
node deploy\vona\telephony\test_playback.cjs
python -B deploy\vona\telephony\test_render.py
python -B deploy\vona\telephony\evaluation.py --pair 0
```

| Observation | Result |
|---|---|
| Isolated 3B.3 | Backend 12/12, operator 4/4 and Node harness passed. |
| Isolated 3B.4 | 31/31 backend tests in 10.788 s, 5/5 operator tests, Node and Chrome harnesses passed. An intermediate router assertion expected the literal escape characters instead of a byte. Replaced the expected ID with integer-to-bytes and reran. |
| Control paths | 24 same-process attempts on 6 threads produced one reservation. Tested default deny, malformed settings, duplicate and incomplete ledger, pre-existing seconds, provider holds, emergency cancellation, 10 s budget with teardown headroom and no provider access. |
| Security | Eight outbound paths denied by extracted middleware body with mocked request. Provider guard, command header checks and microphone policy passed. No deployed endpoint or tenant penetration test. |
| Private SIP | Real Pipecat decode of existing time fixture, 72 matches, 35,680 local response samples. Rejected five modified frames. Mocked frame output and SIP flush. No PBX, loopback call, model or audio device used. |
| Player | Simulated late and reversed generations, repeated interruptions, post-End playback and disconnect passed. Headless Chrome OfflineAudioContext rendered at 24 kHz. Suspend at 1,920 samples, 0 gap samples before cancellation after initial lead, 0 old samples after, two stale frames rejected, 600 lead samples then 480 corrected samples. Scheduling only. |
| Content | 173 case IDs checked, 16 new offline scenarios with metadata. No model scoring. Use the [Thai form](THAI_VOICE_EVALUATION.md). |

## Measurement boundaries

One monotonic server clock records first and last active input per diagnostic window, last send completion, optional provider activity arrival, first audio message receipt, base64 decode time, PCM availability, dispatch and interrupt flush. Decode covers the conversion, while receipt to PCM also includes event parsing. Never add nested stages. A turn boundary after output is not the caller endpoint. Lost or late model boundaries can suppress valid output, so test with authorized real events. The tagged Direct client prepends no data to Google audio. The local server prefixes negotiated outgoing Direct PCM with a four-byte unsigned big-endian turn index. Old untagged CLI and offline preview frames are unchanged.

Browser click to active PCM and scheduled start are local proxies that include fixture playback and possible overlap. The server and browser have independent clocks. Receiver cutoff, endpointing inside Gemini, true first intelligible word and human opinion are UNKNOWN. No cold/warm inference experiment ran. See the [historical raw and filtered comparison](THAI_RHYTHM_REVIEW.md). No latency benefit can be attributed to the prompt yet.

A 20 ms sleep overshoot diagnostic in the final image produced n=50, min/mean/P50/P90/P95/P99/max 0.27/0.41/0.38/0.57/0.62/0.74/0.74 ms. No exclusions. P50 median, upper quantiles nearest rank, P99 is the maximum. The isolated 3B.3 sample was 0.27/0.93/0.36/2.32/4.09/9.02/9.02. An intermediate 3B.4 run reached 41.90 ms. These are scheduler observations under uncontrolled load. Neither series measures conversational response.

Raw final overshoot in ms in capture order

```text
0.506, 0.358, 0.328, 0.466, 0.302, 0.391, 0.375, 0.524, 0.411, 0.351, 0.275, 0.424, 0.435, 0.328, 0.383, 0.278, 0.519, 0.522, 0.318, 0.306, 0.316, 0.362, 0.367, 0.606, 0.465, 0.356, 0.568, 0.386, 0.346, 0.273, 0.358, 0.57, 0.337, 0.316, 0.67, 0.391, 0.39, 0.342, 0.319, 0.622, 0.742, 0.315, 0.281, 0.376, 0.369, 0.384, 0.49, 0.45, 0.426, 0.362
```

The 500 Hz steady segment remained 500 Hz after both 8→16 and 24→8 kHz conversions (16,000 and 8,000 samples). Mocked 100 × 20 ms scheduling with 2 ms work was 2,200 ms relative and 2,000 ms with deadlines in both candidates. No microphone, time stretching, live fixture additions, data model change or commercial booking action.
