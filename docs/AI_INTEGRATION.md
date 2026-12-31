---
title: VONA Thai Voice Lab
description: Operate the inbound-only local voice lab, configure Gemini securely and restore Phase 3B.2.
---

# VONA Thai Voice Lab

## 3B.4 candidate

For candidate builds use [Usage control](USAGE_CONTROL.md) and [verification](PHASE_3B4_VERIFICATION.md) first. The guide below describes the legacy 3B.3 deployment. On 3B.4 build creates a distinct tag and offline verifies it. The legacy start and rollback commands do not activate the candidate. The 3B.4 operator requires an enabled policy before initiating discovery or granting a permit. All original attempts are exhausted. Do not use an earlier launcher to bypass a gate.

See the [31 December 2026 rhythm review](THAI_RHYTHM_REVIEW.md) for the five-session ledger, exhausted local permits and offline candidate results. The listening instructions require fresh approval and authorized capacity.

## Prerequisites

Use the existing VONA Docker Desktop project, Python 3.13 with websockets, Windows PowerShell and the `feature/vona-phase-3b3` branch. Keep the original Compose root, local operator files and protected credentials together. Start in `D:\Project\VONA`. The [main dashboard](http://localhost:3010) and its original sign-in remain available.

## Open your private console

```powershell
Set-Location D:\Project\VONA
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\deploy\vona\Voice.ps1 health
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\deploy\vona\Voice.ps1 open
```

On Windows with Restricted as the default execution policy, keep the process-only prefix above and replace the final action for each command. No persistent change is needed.

The launcher authenticates the existing private lab owner through the loopback API and opens `http://localhost:8000/voice-lab` with a single-use 60-second ticket. The page clears the fragment. No Gemini key or VONA password is in that URL. Opening the page directly shows a locked form. Use the launcher again if the browser fails to open or the session times out. Keep this launcher private. Its WebSocket session expires after 30 minutes or ten minutes without commands, and the key lasts until cleared or the API process stops.

The operator uses only the dedicated local organization 3, ARI configuration 2, workflow 5, definition 6 and extension 2001 in this installation. It cannot choose another workspace. The former calibration workflow 4 remains assigned to 2000. The personal dashboard session was not authenticated in the inspected browser. No personal workspace was inferred from email or prior screenshots. A separate lab prevents copying credentials between organizations. The original dashboard provider screen stores model credentials as JSON and its Google key validity check accepts without a Live handshake. Do not save the experimental key there.

1. Revoke any exposed API key in [AI Studio](https://aistudio.google.com/apikey). Create a replacement restricted to the Gemini API in the VONA project. Verify billing remains disabled.
2. In the lab choose Google Gemini Developer API using the only provider panel. Enter the replacement key in the masked field. Confirm the project and click **Save connection**. Decline password-manager storage. The API retains the key only in process memory. No discovery or inference is triggered by saving.
3. Wait for **Saved in memory · unverified**. During assisted setup, reply **Done. Continue.** before authenticated tests. Do not send the key.
4. Use `Voice.ps1 forget` to discard the in-memory reference when idle. Rotate the key at Google if exposure is suspected. Rebuilds and API restarts require re-entry.

## Listen to a synthetic conversation

With the verified in-memory credential still active and at least one remaining attempt, run this from the repository root.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\deploy\vona\Voice.ps1 listen
```

The explicit listen action grants a three-minute single-use direct permit and opens the private browser. No session starts until you select a voice and click **Start live**. Use headphones, wait for the greeting and click the Thai check-in, Deluxe two-night, correction to three nights and English check-out prompts in order. During a breakfast answer choose the parking interruption. To check honesty ask about Friday availability. Expect no promise of a vacant room. Click **End** before 87 seconds. Only synthetic prompts are available. If audio is silent, check browser output and operating system device settings. Do not retry after a quota or permission error. Check status first. A stale permit expires without using a session. No limit reset is provided.

## Test paths

Use `.\deploy\vona\Voice.ps1` followed by an action. The lab has no automatic cloud fallback. A permit opens a single session and expires unused after three minutes.

| Action | Operation |
| --- | --- |
| `status`, `report` | Readiness and sanitized per-session usage events. |
| `test-policy`, `test-direct` | Reject outbound requests with no real destination. Check authenticated direct PCM preview and replay rejection without Google. |
| `test-sip` | Dial 2001 internally with Windows synthetic speech. Return the local announcement and verify ARI cleanup and run counters. Do not run while a live permit is active. |
| `regression` | Recheck 2000, SIP authentication, echo, playback, networks and unauthenticated Phase 3A gateway probes. |
| `discover` | After confirmation only, list models from all pages using the replacement key. Missing capability or incomplete results keep Live locked. |
| `arm-direct` | After approval and successful discovery, click Refresh, select a preset and click Start live. Use Thai caller prompts, including a correction during an answer. End stops playback and closes the provider socket. Before Start, prompts preview local audio. |
| `test-live`, `test-kore` | Automated Aoede or Kore session using the fixed question, calculation, correction, English and attempted interruption set. Only signal levels, timings and phrase checks are reported. A match does not establish full factual correctness. Consumes one attempt. |
| `live-sip` | Authorize a single 2001 session with a fixed synthetic caller. Inspect report for provider activity. RTP energy alone cannot validate the answer. |
| `latency`, `cost` | Read calibration distributions or print adjustable assumptions. |
| `build`, `prepare`, `start`, `rollback` | Build the API layer, prepare a 3B.2 installation, activate the new profile, or restore the preceding profile. |

## Audio and intelligence

```mermaid
flowchart LR
    UI["Private browser lab"] -->|prompt ID| F["Local synthetic 16 kHz PCM"]
    F --> G["Single Gemini Live session"]
    G -->|24 kHz PCM| UI
    S["Synthetic SIP client"] <-->|"G.711 at 8 kHz"| A["Asterisk"]
    A <-->|"Signed media WS"| P["VONA ARI and Pipecat"]
    P <-->|"Allowed PCM only"| G
    P --> O["Offline announcement without permit"]
```

The server sends approved facts from `deploy/vona/telephony/hotel.json` and an explicit identity prompt to the model. The workflow is an organization-owned entry point. Editing the canvas does not change the approved payload. Edit the reviewed fixture and rebuild to change the voice default or instructions. Reconcile any future prompt update with the workflow separately. Its built-in keyless model selection is for local workflow authorization only.

The direct client can send an approved prompt ID. It cannot submit arbitrary text, microphone data or uploaded samples. The SIP test uses a precomputed 8 kHz μ-law derivative of a Windows Pattara prompt. Pipecat decodes mono PCM16, checks each active 20 ms frame against the approved fixture set, replaces quiet frames with silence and resamples once to 16 kHz. Gemini returns 24 kHz PCM16. Pipecat downsamples once to 8 kHz, then its serializer produces μ-law. No independent STT, TTS, web search, model fan-out or external action tool is enabled.

Gemini controls speech endpointing and interruption. On an interrupted event the direct player stops its scheduled sources. The SIP path broadcasts a Pipecat interruption, resets its output resampler and asks [Asterisk to flush pending media](https://docs.asterisk.org/Configuration/Channel-Drivers/WebSocket/). Native interruption detection, suppression of short acknowledgements and acoustic stop time require live measurements. Browser scheduling is distinct from sound at the listener. No claim of full duplex or 250 ms cancellation is warranted.

## Model and quota gates

The existing registry lists `gemini-4-live`, `gemini-3.8-live` and `gemini-3.1-flash-live-preview`. The installed Pipecat parser branches on a numeric major version. It cannot identify `gemini-live-1` by that rule. The isolated adapter uses Google's documented [v1beta BidiGenerateContent WebSocket](https://ai.google.dev/api/live) through the Phase 3A allowlist. No global registry or dependency upgrade. The API image contains google-genai 3.9.0, websockets 17.4, aiohttp 3.14.5 and pipecat-resampler 0.2.0. See [Pipecat's native service](https://docs.pipecat.ai/server/services/s2s/gemini-live) for the standard pathway.

[Gemini 4 Live](https://ai.google.dev/gemini-api/docs/models/gemini-4-live) is the lab selection. The authenticated VONA project returned 75 unique models over two pages. It advertised `bidiGenerateContent` for `gemini-4-live`. It listed `gemini-live-1` without generation methods despite [public Bidi support](https://ai.google.dev/gemini-api/docs/models/gemini-live-1). Require the explicit capability on the selected model before arming a session. No automatic switch or paid fallback. [Capabilities](https://ai.google.dev/gemini-api/docs/live-api/capabilities#supported-languages) list Thai. Both Aoede and Kore returned actual native audio in the synthetic lab. Human evaluation is pending. Accent, warmth, rhythm and empathy are prompt guidance. `gemini-3.5-flash-lite` is a text candidate in the same Developer API project, never invoked by this profile. Recheck [model retirement](https://ai.google.dev/gemini-api/docs/deprecations) before changing models.

Google lists [Thailand](https://ai.google.dev/gemini-api/docs/available-regions) and publishes [standard limits](https://ai.google.dev/gemini-api/docs/rate-limits) of 65,000 TPM for Gemini 4 Live on Free Tier. Its [specific rate table](https://ai.google.dev/gemini-api/docs/rate-limits#gemini-4-live) marks RPM and RPD as not set. Do not infer unlimited capacity or a project-specific concurrency entitlement. Actual project quotas can differ. Check [AI Studio limits](https://aistudio.google.com/rate-limit) and confirm eligibility before inference. Uncompressed audio-only Bidi sessions have a [15-minute provider limit](https://ai.google.dev/gemini-api/docs/live-session). This lab reserves one of five total attempts and 90 seconds before each connection, one at a time, at most 450 reserved seconds, even across API restarts. Each socket has a shorter internal deadline, no automatic retries and no paid provider. The project tier cannot be proved by models.list. Honor any lower dashboard quota.

## Failure handling and recovery

For HTTP 401 or 403 confirm the project, tier, restrictions and replacement key. On 429 or a permission failure suspend inference. Never enable billing as a workaround. Quota and permission errors in the protected usage ledger block additional permits. If no Live method appears, check all [model pages](https://ai.google.dev/api/models), SDK compatibility and current model status. Do not treat WSS upgrade or a model listing as successful speech. The console uses local preview when idle. Check browser output device, volume and playback permission. Close and relaunch for an expired ticket. An API cold start may take several minutes.

The live profile is `deploy/vona/phase3b3.yaml` copied to the existing operator manifest. The rollback copy is `D:\Project\Dograh-Local\telephony\images.before-3b3.yaml`. Keep the VONA source branch, original private environment, operator directory, database and storage backups protected. No new volume is required. Build on the retained 3B.2 image. On a matching 3B.2 installation run prepare once, build and start. To roll back, end all sessions and drain SIP channels. Run `Voice.ps1 forget`, `Voice.ps1 rollback` and `Telephony.ps1 health`. The API reverts, extension 2001 becomes unreachable and lab records remain. The prior profile does not contain the additional inbound-only guards. Keep it isolated and do not use it to dial externally. Do not delete the usage ledger or switch Git branches underneath running bind mounts.
