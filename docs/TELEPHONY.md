---
title: VONA local telephony
description: Place private SIP calls through Asterisk and trace the media path into VONA.
---

# VONA local telephony

You need the initialized Windows VONA checkout, Docker Desktop in Linux mode, Compose with `!override`, PowerShell, and Python 3.13 on PATH. Keep the sibling Dograh and Dograh-Local directories in place. The lab runs in the existing `dograh-local` project.

## Make your first internal call

```powershell
Set-Location D:\Project\VONA
.\deploy\vona\Telephony.ps1 health
.\deploy\vona\Telephony.ps1 test-vona
.\deploy\vona\Telephony.ps1 logs
```

The disposable SIP client dials 2000 and analyzes the returned audio in Docker. Expect a generated SIP ID, 880 Hz detections, zero sequence gaps and no remaining ARI channels or bridges. Your speakers and microphone are unused. The main workspace will not show the lab agent because it belongs to its own local account.

```mermaid
flowchart LR
    C["Disposable SIP client"] <-->|"SIP and RTP on sip-lab"| P["Asterisk 22"]
    A["VONA API and ARI manager"] -->|"Private ARI HTTP and events"| P
    P <-->|"ExternalMedia WS on ari-link"| A
    A --> W["Owned workflow run"]
    W --> T["Pipecat calibration processor"]
    A --> D["PostgreSQL, Redis, MinIO"]
    A --> G["Phase 3A TLS gateway"]
    L["Windows loopback"] --> N["nginx"]
    N --> U["VONA UI"]
    N --> A
```

The local calibration branch does not invoke the gateway. All provider choices for the existing application stay in place.

## Manage the lab

Use `.\deploy\vona\Telephony.ps1` followed by one action. Run one management operation at a time. The manager assumes the existing VONA data services and gateway are running.

| Action | Effect |
| --- | --- |
| `build` | Check protected backups and build the API base, lab API, PBX and client. Requires registry and Alpine package access on a cold build. |
| `start` | Verify the override and image tags. On first setup provision the lab against a running Phase 3A API. Apply only PBX and API. Allow up to ten minutes for cold startup. |
| `stop` / `restart` | Stop or restart just the PBX. Drain local calls first. API listener retries while stopped. |
| `status` / `health` | Show the Compose project or check API, PBX, CLI modules, ARI authentication and generated Stasis registration. |
| `cli -Command 'core show version'` | Restricted read-only CLI. Other accepted queries are listed in Telephony.ps1. |
| `endpoints` / `channels` / `logs` | Show endpoints, channel counts or allowlisted event metrics. |
| `test` / `test-echo` / `test-vona` | Run the full suite, PBX-only suite or the VONA call. |
| `test-abandon` / `isolation` | Simulate a lost client and wait past the deadline, or verify runtime segmentation and unsigned media rejection. |
| `benchmark -Width 1` / `sample` | Run two batches at the requested width (1–3) or 20 sequential calls. Each 2000 call creates a lab run. |
| `rollback` | Stop PBX, restore the verified Phase 3A manifest and return the API to its prior image. Keep volumes, accounts and files. |

See [PBX setup](ASTERISK.md), [testing](TELEPHONY_TESTING.md), [security and recovery](TELEPHONY_SECURITY.md), [carrier preparation](SIP_INTEGRATION.md) and [measured results](PHASE_3B2_VERIFICATION.md).
