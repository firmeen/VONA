---
title: Telephony boundaries and rollback
description: Check local network exposure, protect secrets and restore the pre-lab profile.
---

# Telephony boundaries and rollback

## Trust boundary

Use this profile on a trusted Docker Desktop workstation only. The PBX runs as 100:101 with a read-only root filesystem, all capabilities dropped, no privilege escalation, bounded tmpfs, one CPU, 256 MiB and 200 PIDs. It restarts unless stopped. The short-lived SIP client runs as nobody with a 96 MiB limit. Neither service publishes any port.

| Internal network | Members | Service addresses |
| --- | --- | --- |
| sip-lab 10.254.75.0/29 | PBX and test client | 10.254.75.2 UDP 5060, RTP UDP 12000–12039 |
| ari-link 10.254.74.0/29 | PBX and API | 10.254.74.2 TCP 8088 ARI HTTP/events, 10.254.74.3 TCP 8000 media WS |
| app-network | DB, cache, storage, UI, API and loopback gateway | No PBX or SIP client |
| voice-link 10.254.73.0/29 | API and restricted TLS relay | HAProxy 10.254.73.2 TCP 443. Only the relay joins provider-wan. |

The Windows loopback proxy retains 127.0.0.1 ports 3010, 8000 and 9000. There is no public SIP, RTP, ARI or callback endpoint. Docker bridge membership allows TCP access to the API listener from Asterisk, including paths other than media. Application authentication still applies. Local HTTP, WS, SIP and RTP are unencrypted. Keep all untrusted workloads off both bridges. A Docker administrator can read mounted secrets. Use a separate authenticated carrier edge before any external trial.

ARI uses Basic authentication in headers. SIP uses digest authentication. The API issues signed media tokens and enforces them for all telephony sockets in this profile. A configured server secret takes precedence over the generated lab key. Future carriers must preserve the signed routing information. The upstream token check is not an atomic single-use redemption mechanism. Keep it private and address replay and concurrency before commercial launch. No private-destination validation has been broadened.

## Protect state

`D:\Project\Dograh-Local\telephony` contains the operator login, independent SIP and ARI secrets, signing key, routing files, generated WAV and `before` backups. Only the workstation operator and SYSTEM should have access. Keep backups encrypted and outside source control. Do not paste raw logs, tokens, SIP traces or Compose environment dumps into reports. Use `Telephony.ps1 logs`. Store the database, keys and operator directory as a matched set. Follow your original LOCAL_SETUP backup procedure for PostgreSQL, MinIO, Redis, private environment and encryption keys. Stop test traffic before the snapshot. Verify recovery on an isolated copy.

## Return to Phase 3A

1. Ensure the lab is idle with `Telephony.ps1 channels`. Save any new operator edits separately.
2. Run `.\deploy\vona\Telephony.ps1 rollback` from `D:\Project\VONA`. The helper checks the Phase 3A image and manifest backup, stops the PBX and recreates only the API. Expect temporary API downtime. It leaves the lab identity, workflow, runs, unused networks and stopped PBX intact.
3. Check `..\Dograh-Local\Dograh.ps1 health` and `.\deploy\vona\Connectivity.ps1 check`. Retain the compatible helpers. The prior copies are in `telephony\before` if manual review is needed.
4. To resume, run `Telephony.ps1 start` and `test`. Restore missing protected files from the matching backup first. Never reinitialize a live lab by removing its owner file.

The rollback guard refuses unknown manifests. Compare operator changes before resolving a mismatch. Do not prune, reset authentication or remove volumes.
