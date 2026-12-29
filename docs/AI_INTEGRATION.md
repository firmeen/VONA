---
title: VONA Thai Voice Lab
description: Operate the inbound-only local voice lab, configure Gemini securely and restore Phase 3B.2.
---

# VONA Thai Voice Lab

## Prerequisites

Use the existing VONA Docker Desktop project, Python 3.13 with websockets, Windows PowerShell and the `feature/vona-phase-3b3` branch. Keep the original Compose root, local operator files and protected credentials together. Start in `D:\Project\VONA`. The [main dashboard](http://localhost:3010) and its original sign-in remain available.

## Open your private console

```powershell
Set-Location D:\Project\VONA
.\deploy\vona\Voice.ps1 health
.\deploy\vona\Voice.ps1 open
```

The launcher authenticates the existing private lab owner through the loopback API and opens `http://localhost:8000/voice-lab` with a single-use 60-second ticket. The page clears the fragment. No Gemini key or VONA password is in that URL. Opening the page directly shows a locked form. Use the launcher again if the browser fails to open or the session times out. Keep this launcher private. Its WebSocket session expires after 30 minutes or ten minutes without commands, and the key lasts until cleared or the API process stops.

The operator uses only the dedicated local organization 3, ARI configuration 2, workflow 5, definition 6 and extension 2001 in this installation. It cannot choose another workspace. The former calibration workflow 4 remains assigned to 2000. The personal dashboard session was not authenticated in the inspected browser. No personal workspace was inferred from email or prior screenshots. A separate lab prevents copying credentials between organizations. The original dashboard provider screen stores model credentials as JSON and its Google key validity check accepts without a Live handshake. Do not save the experimental key there.

1. Revoke any exposed API key in [AI Studio](https://aistudio.google.com/apikey). Create a replacement restricted to the Gemini API in the VONA project. Verify billing remains disabled.
2. In the lab choose Google Gemini Developer API using the only provider panel. Enter the replacement key in the masked field. Confirm the project and click **Save connection**. Decline password-manager storage. The API retains the key only in process memory. No discovery or inference is triggered by saving.
3. Wait for **Saved in memory · unverified**. During assisted setup, reply **Done. Continue.** before authenticated tests. Do not send the key.
4. Use `Voice.ps1 forget` to discard the in-memory reference when idle. Rotate the key at Google if exposure is suspected. Rebuilds and API restarts require re-entry.

## Test paths

Use `.\deploy\vona\Voice.ps1` followed by an action. The lab has no automatic cloud fallback. A permit opens a single session and expires unused after three minutes.

| Action | Operation |
| --- | --- |
| `status`, `report` | Current readiness and numeric usage events only. |
| `test-policy`, `test-direct` | Reject outbound requests with no real destination. Check authenticated direct PCM preview and replay rejection without Google. |
| `test-sip` | Dial 2001 internally with Windows synthetic speech. Return the local announcement and verify ARI cleanup and run counters. Do not run while a live permit is active. |
| `regression` | Recheck 2000, SIP authentication, echo, playback, networks and unauthenticated Phase 3A gateway probes. |
| `discover` | After confirmation only, list models from all pages using the replacement key. Missing capability or incomplete results keep Live locked. |
| `arm-direct` | After approval and successful discovery, click Refresh, select a preset and click Start live. Use Thai caller prompts, including a correction during an answer. End stops playback and closes the provider socket. Before Start, prompts preview local audio. |
| `test-live` | Automated direct session using the fixed question, calculation, correction and English set. Consumes one attempt. |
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

[Gemini Live 1](https://ai.google.dev/gemini-api/docs/models/gemini-live-1) is the first candidate for Thai, native input/output, fast default reasoning and turn-based barge-in. [Capabilities](https://ai.google.dev/gemini-api/docs/live-guide) list Thai. Aoede and Kore are existing VONA preset candidates, pending actual model acceptance and human Thai evaluation. Central accent, warmth, rhythm and empathy are prompt guidance. The API does not guarantee those characteristics. `gemini-4-live` is a separately reviewed alternative. No automatic switch. `gemini-3.5-flash-lite` is a text candidate in the same Developer API project, never invoked by this profile. Recheck [model retirement](https://ai.google.dev/gemini-api/docs/deprecations) before changing models.

Google lists [Thailand](https://ai.google.dev/gemini-api/docs/available-regions) and publishes [standard limits](https://ai.google.dev/gemini-api/docs/rate-limits) of 5 RPM, 65,000 TPM, 20 RPD and 5 concurrent Live 1 sessions on Free Tier. Actual project quotas can differ. Check [AI Studio limits](https://aistudio.google.com/rate-limit) and confirm eligibility before inference. Uncompressed audio-only Bidi sessions have a [15-minute provider limit](https://ai.google.dev/gemini-api/docs/live-session). This lab reserves one of five total attempts and 90 seconds before each connection, one at a time, at most 450 reserved seconds, even across API restarts. Each socket has a shorter internal deadline, no automatic retries and no paid provider. The project tier cannot be proved by models.list. Honor any lower dashboard quota.

## Failure handling and recovery

For HTTP 401 or 403 confirm the project, tier, restrictions and replacement key. On 429 or a permission failure suspend inference. Never enable billing as a workaround. Quota and permission errors in the protected usage ledger block additional permits. If no Live method appears, check all [model pages](https://ai.google.dev/api/models), SDK compatibility and current model status. Do not treat WSS upgrade or a model listing as successful speech. The console uses local preview when idle. Check browser output device, volume and playback permission. Close and relaunch for an expired ticket. An API cold start may take several minutes.

The live profile is `deploy/vona/phase3b3.yaml` copied to the existing operator manifest. The rollback copy is `D:\Project\Dograh-Local\telephony\images.before-3b3.yaml`. Keep the VONA source branch, original private environment, operator directory, database and storage backups protected. No new volume is required. Build on the retained 3B.2 image. On a matching 3B.2 installation run prepare once, build and start. To roll back, end all sessions and drain SIP channels. Run `Voice.ps1 forget`, `Voice.ps1 rollback` and `Telephony.ps1 health`. The API reverts, extension 2001 becomes unreachable and lab records remain. The prior profile does not contain the additional inbound-only guards. Keep it isolated and do not use it to dial externally. Do not delete the usage ledger or switch Git branches underneath running bind mounts.
