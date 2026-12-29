---
title: Asterisk and ARI configuration
description: Understand the private dialplan, generated routing and audio formats.
---

# Asterisk and ARI configuration

## Build and configuration

The local Dockerfiles use a digest-pinned Alpine base with signed distribution packages for [Asterisk](https://pkgs.alpinelinux.org/package/v3.24/main/x86_64/asterisk), SIPp and Python. Direct package versions are pinned. Transitive APK versions depend on the signed repository snapshot. Preserve the images for offline recovery. The local API layer extends the Phase 3A image. The lab processor is copied only into that layer.

Review `deploy/vona/telephony/conf`. The paths and call cap are in `asterisk.conf`. The `modules.conf` allowlist, `ari.conf`, `http.conf`, `websocket_client.conf`, `pjsip.conf`, `rtp.conf` and `extensions.conf` define the running services. AMI, CDR and CEL are disabled. The logger emits warnings and errors. Configuration and generated includes are read-only. Contacts, cache and runtime state are ephemeral. Clients must re-register after restart.

| Dial | Handling |
| --- | --- |
| 1001 / 1002 | Authenticated internal endpoints. Single contact each. 12 s ring timeout and 45 s connected limit. |
| 6000 | Echo for up to 30 s. Hang up with BYE. |
| 6001 | Answer, play the generated mono WAV and hang up. |
| 2000 | 45 s absolute timeout and Stasis entry using the generated VONA application. |
| Other | No matching extension or trunk. Transfers and subscriptions disabled. |

The peer RTP inactivity timer is 9 s. To add an extension, first reserve an unused local ID, generate its own secret outside Git, add the corresponding auth include, endpoint, AOR and exact dialplan rule. Extend the disposable client only for approved lab targets. Check limits, network ACLs and both denial cases after restart. Never add a catch-all outbound route.

## VONA assignment

`Prepare.ps1` protects operator files. `provision.py` uses loopback-only signup/login, workflow definition, model connection, telephony configuration and number APIs. The lab has a dedicated keyless self-hosted Speaches profile to satisfy the existing provider selection requirement. No Speaches model or server is required for calibration. The generated Stasis name from the configuration drives both the dialplan and listener. The SIP lab does not use Twilio's number ownership API.

`ENABLE_ARI_MANAGER` activates the existing listener. The lab filters subscriptions by configuration, organization, ARI endpoint, Stasis app and WS client. StasisStart for a ringing channel resolves the active number, assigned workflow and quota before answering. The manager records channel mappings in Redis and requests an ExternalMedia channel. Its Stasis event completes the bridge. The signed VONA socket verifies ownership and run state. The lab processor also requires the expected PBX address, inbound direction, organization, workflow, configuration and extension. A mismatch fails closed. Do not reassign 2000 to an existing customer workflow.

## Signal path

| Boundary | Format |
| --- | --- |
| SIP client to PBX | RTP/AVP, PCMU payload 0 or PCMA 8, 8 kHz mono, nominal 20 ms or 160 bytes plus 12-byte RTP header. |
| PBX to VONA | [Asterisk media WebSocket](https://docs.asterisk.org/Configuration/Channel-Drivers/WebSocket/) via `vona_media` in per-call configuration mode. Binary raw μ-law with text control frames. No RTP header. |
| VONA transport | The registered ARI serializer decodes to signed PCM16 little-endian mono at 8 kHz. A 20 ms input contains 160 samples or 320 bytes. The reverse serializer emits μ-law. |
| Calibration | Ignore peaks below 400. Output an 880 Hz tone with peak amplitude 6100 for active input. Count samples and peak, discard audio and cancel the worker on disconnect. |

PCMU avoids A-law conversion on the VONA boundary. PCMA was measured in the PBX echo path. No 16 kHz model was invoked. If a future model requires 16 kHz, resample once at the model boundary, then downsample for the carrier. Never assume higher sample rates restore missing telephone bandwidth. Inspect buffering under speech load before tuning jitter settings.
