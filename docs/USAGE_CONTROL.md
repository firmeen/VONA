---
title: Local Voice Lab controls
description: Prepare, inspect and revert a single-process 3B.4 lab without replenishing the 3B.3 ledger.
---

# Local Voice Lab controls

You need the existing private Windows deployment, its protected operator account, the 3B.2 local image, the 3B.3 operator manifest and a clean 3B.4 worktree. Keep exactly one API process and one lab owner. The host administrator controls the policy. There is no network endpoint for increasing a budget. Keep the policy and usage file outside Git under the operator's Windows ACL. Do not share them with other tenants.

## Offline work

Run in PowerShell. These actions build a separate local image, check it against the source and use synthetic fixtures. They do not activate the image. The tests use a temporary ledger. The Docker runner requires the existing synthetic and route files, mounted read-only. Status contacts just the existing authenticated loopback API.

```powershell
Set-Location D:\Project\VONA-3b4
function Invoke-VonaVoice([string]$Action) {
    powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\deploy\vona\Voice.ps1 $Action
    if ($LASTEXITCODE) { throw "Voice action failed" }
}
Invoke-VonaVoice status
Invoke-VonaVoice build
Invoke-VonaVoice offline
```

## Policy

The overlay mounts the complete [example](../deploy/vona/voice-policy.example.json) read-only at `/run/vona-lab/policy.json`. It is read at process startup. No file means a disabled policy. An invalid file adds an explicit block. Extra, missing, duplicate and mistyped keys are rejected. Never store a credential here.

| Key | Default | Decision |
|---|---|---|
| live | false | Enables eligibility for discovery and an explicit single-use permit only after authorization. |
| max_attempts | 5 | 0–100 lifetime reservations across Direct and SIP combined. |
| session_s | 90 | Integer 10–90. Budget charged before dialing the provider. The connection deadline leaves 3 s for teardown. The existing SIP worker also has a 50 s guard. |
| max_reserved_s | 450 | 0–9000 cumulative. Each historic row contributes its original max_s. No refund for early exit. |
| concurrent | 1 | 0 closes admission, 1 permits a single active session. Values above one are unsafe with process-local credentials. |
| warning_pct | 80 | 1–100, warnings for attempts and seconds at or above threshold. |
| emergency_stop | false | True denies admission on startup. For immediate interruption use the authenticated command below. |
| suspend_on_error | true | Hold after transport/provider failures. Quota, billing and permission failures always block regardless of this setting. |
| acknowledged_holds | 0 | Must equal the recorded hold count. Only after incident review may an administrator acknowledge ordinary failures or emergency stops in a newly approved policy. Never change this to clear a provider restriction. |
| cost_ceiling_thb | null | Optional positive number up to 1000. Reject when historical cost is missing or the estimate reaches the ceiling. Recheck on incoming usage. There is no guaranteed prepaid stop. |

Capacity is the smaller of unused attempts and whole reservations that fit the remaining seconds. Admission additionally requires a valid ledger, no hold, authorized workspace, Free Tier confirmation, approved credential, compatible model discovery and a 180 s path-specific permit. The available provider quota and billing state stay unknown to VONA. A policy increase proves neither. No retry or paid fallback.

The process serializes check, permit consumption and fsynced reserve. Missing history below the five known attempts or 450 seconds, malformed or duplicated records and abandoned reservations block admission. Protect the append-only history from edits, deletion and stale restoration. This is not a tamper-proof store or multi-process lock. A crash between reserve and end requires manual audit. Do not supply a replacement blank ledger. Do not run two lab containers on the same file.

## Activation only after separate approval

First verify the exact code revision, no running sessions, no active permit, no saved key and no PBX channels. Stop if any check fails. Record the serving image ID and confirm the original tag still points to it. Recreating the API loses in-memory credentials. Obtain downtime approval and protect the existing usage file. Run the following in the same shell as above. Review the resolved service hashes, operator ACL and image ID before the final up command. Use an absolute operator policy path. Never overwrite an existing policy.

```powershell
$base = @('-p','dograh-local','--env-file','..\Dograh\.env','-f','..\Dograh\docker-compose.yaml','-f','..\Dograh-Local\private.yaml','-f','..\Dograh-Local\images.yaml')
$overlay = @('-f','.\deploy\vona\phase3b4.yaml')
$env:VONA_LAB_IMAGE = 'localhost/vona-api:3b4-d041fe8d'
$env:VONA_LAB_POLICY = 'D:/Project/Dograh-Local/telephony/voice-policy.json'
if (!(Test-Path -LiteralPath $env:VONA_LAB_POLICY)) {
    Copy-Item -LiteralPath .\deploy\vona\voice-policy.example.json -Destination $env:VONA_LAB_POLICY
}
if ((docker image inspect -f '{{.Id}}' $env:VONA_LAB_IMAGE) -ne 'sha256:0c71e1f4a4b42abda74cf87d1720c3396fcad6a5b134ad94f36079068c554116') { throw 'Review image ID' }
docker compose @base @overlay config --hash api
if ($LASTEXITCODE) { throw 'Review Compose' }
docker compose @base @overlay up -d --no-deps --pull never --force-recreate api
if ($LASTEXITCODE) { throw 'Check API' }
docker compose @base @overlay ps api
# After healthy
Invoke-VonaVoice status
```

The candidate uses the existing 3B.3 manifest plus a final override. Keep that override on every candidate API restart. Do not run legacy start, prepare or rollback, which target older images. Wait for healthy status. Verify `policy.live=false`, 5 reservations, 450 reserved seconds and the local-only bindings before enabling any new capacity.

## Proposed trial, not authorized by installation

After separate CEO approval, verify the dedicated project still has billing disabled and that the permitted synthetic inputs fit its actual quota. With the API drained, the trusted operator may edit only the external policy. For one A/B pair propose live true, max_attempts 7, max_reserved_s 630, session_s 90, concurrent 1, all other defaults. Revalidate and recreate only the API using the reviewed overlay. This grants at most two additional Direct attempts and 180 reserved seconds at the observed starting balance. No automatic SIP allowance or extra retry is intended. The budget is shared, so use only the approved path. Keep the example in Git disabled.

```powershell
Invoke-VonaVoice open
# After deliberate masked Free Tier entry and confirmation
Invoke-VonaVoice discover
Invoke-VonaVoice status
Invoke-VonaVoice listen
# Select approved profile and press Start live, then End
Invoke-VonaVoice status
Invoke-VonaVoice report
Invoke-VonaVoice latency
Invoke-VonaVoice cost
```

Use the credential field only after the authorized operator confirms Free Tier. Do not use dashboard Models storage. Discovery contacts Google. Listen grants one permit and opens the lab. Start live consumes one reservation. Follow the [Thai form](THAI_VOICE_EVALUATION.md) and click End. Inspect status and costs between sessions. Only if still approved repeat listen once with the other profile. No microphone, uploads, real names, customer data or real transactions. Stop on uncertainty, incorrect project, provider denial, quota warning, missing usage, unsafe answers, prolonged silence or stuck playback.

For an emergency use `Invoke-VonaVoice emergency-stop` from the authenticated operator shell on 3B.4. It disarms, requests cancellation and appends a hold. Verify shutdown in status. Use `Invoke-VonaVoice forget` once idle. Review before restarting. An in-flight request may already have consumed quota. Close and drain before any policy change. Do not reset reservations. No direct current authorization exists for any provider command.

## Restore the serving baseline

Drain sessions and confirm status and image identity first. Remove only the override from the command, keeping the original manifests and ledger. The original profile predates the controls. Verify that its five-attempt cap is exhausted and keep inference disabled. Never use the old 3B.2 rollback for this operation.

```powershell
docker compose @base config --hash api
if ($LASTEXITCODE) { throw 'Review baseline' }
docker compose @base up -d --no-deps --pull never --force-recreate api
docker compose @base ps api
# After healthy
Invoke-VonaVoice status
```

Only configuration restoration and image identification were rehearsed. Actual service replacement requires approval.
