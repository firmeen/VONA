[CmdletBinding()]
param([ValidateSet('build','offline','prepare','start','rollback','open','listen','emergency-stop','status','report','forget','discover',
    'arm-direct','test-sip','live-sip','test-direct','test-policy','test-live','test-kore','latency','cost','health','regression')]
    [string]$Action='status')
$ErrorActionPreference='Stop'
$src="$PSScriptRoot\telephony"
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$ops=(Resolve-Path "$root\..\Dograh-Local").Path
$lab="$ops\telephony"
$base=(Resolve-Path "$root\..\Dograh").Path
$target="$PSScriptRoot\phase3b3.yaml"
$active="$ops\images.yaml"
$old="$lab\images.before-3b3.yaml"
function Assert-VoiceExit {
    if ($LASTEXITCODE) {throw 'Operation failed. Check Voice Lab readiness and the protected operator profile.'}
}
function Invoke-VoiceOperator {
    python -B "$src\voice_operator.py" @args
    Assert-VoiceExit
}
function Test-VoiceHash($a,$b) {
    return ((Test-Path $a) -and (Test-Path $b) -and (Get-FileHash $a).Hash -eq (Get-FileHash $b).Hash)
}
function Invoke-VoiceSip([bool]$cloud) {
    python -B "$src\ari_check.py" --idle
    Assert-VoiceExit
    $mode='thai-offline'
    if($cloud) {
        Invoke-VoiceOperator arm-sip
        $mode='thai-live'
    } else {
        $state = (python -B "$src\voice_operator.py" status | Out-String) | ConvertFrom-Json
        if ($LASTEXITCODE -or !$state -or $state.armed -or $state.busy) {throw 'Wait until the lab has no active permit.'}
    }
    docker compose -p dograh-local --env-file "$base\.env" -f "$base\docker-compose.yaml" -f "$ops\private.yaml" -f $active run -T --rm --no-deps --pull never siptest $mode
    Assert-VoiceExit
    Start-Sleep -Seconds 4
    python -B "$src\ari_check.py" --idle
    Assert-VoiceExit
    Get-Content -Raw "$src\verify_voice.py" | docker exec -i dograh-local-api-1 python - $mode
    Assert-VoiceExit
}
Push-Location $root
try {
    if ($Action -in 'build','offline') {
        $rev=git rev-parse HEAD
        Assert-VoiceExit
        if (git status --porcelain) {throw 'Build from a clean committed revision.'}
        if ($Action -eq 'offline') {
            $image="localhost/vona-api:3b4-$($rev.Substring(0,8))"
            docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /app/dograh_pcm_cache:rw,size=8m,mode=1777 --cpus 1 --memory 900m --tmpfs /tmp:rw,size=48m -v "${src}:/candidate:ro" -v "$lab\synthetic.json:/run/vona-lab/synthetic.json:ro" -v "$lab\voice.json:/run/vona-lab/voice.json:ro" -v "$PSScriptRoot\voice-policy.example.json:/policy-example.json:ro" --entrypoint python $image -B /candidate/test_candidate.py
            Assert-VoiceExit
            return
        }
        docker build --pull=false --network none --build-arg "VONA_REVISION=$rev" -t "localhost/vona-api:3b4-$($rev.Substring(0,8))" -f "$src\voice.Dockerfile" .
        Assert-VoiceExit
        return
    }
    if ($Action -eq 'prepare') {
        & "$src\Preflight.ps1"
        if (!(Test-Path "$lab\synthetic.json")) { & "$src\Fixtures.ps1" }
        Invoke-VoiceOperator prepare
        return
    }
    if ($Action -in 'start','rollback') {
        if (!(Test-VoiceHash $old "$PSScriptRoot\phase3b2.yaml") -or
            (!(Test-VoiceHash $active $old) -and !(Test-VoiceHash $active $target))) {
            throw 'Unknown override. Compare against the backed-up Phase 3B.2 manifest.'
        }
        $manifest=$target
        $tag='localhost/vona-api:1.55.0-3b3'
        if ($Action -eq 'rollback') {
            $manifest=$old
            $tag='localhost/vona-api:1.55.0-3b2'
        } else {
            foreach ($file in 'synthetic.json','voice.json','voice-route.conf','usage-3b3.jsonl') {
                if (!(Test-Path "$lab\$file" -PathType Leaf)) {throw 'Missing protected fixture. Run prepare on 3B.2.'}
            }
        }
        docker image inspect --format '{{.Id}}' $tag | Out-Null
        Assert-VoiceExit
        docker compose -p dograh-local --env-file "$base\.env" -f "$base\docker-compose.yaml" -f "$ops\private.yaml" -f $manifest config --quiet
        Assert-VoiceExit
        if (!(Test-VoiceHash $manifest $active)) {Copy-Item -LiteralPath $manifest -Destination $active}
        & "$PSScriptRoot\Telephony.ps1" start
        return
    }
    if (!(Test-VoiceHash $active $target)) {throw 'Voice Lab is inactive. Check operator profile.'}
    switch ($Action) {
        'latency' { python -B "$src\analysis_voice.py" latency; Assert-VoiceExit }
        'cost' { python -B "$src\analysis_voice.py" cost; Assert-VoiceExit }
        'health' { & "$PSScriptRoot\Telephony.ps1" health }
        'test-sip' {Invoke-VoiceSip $false}
        'live-sip' {Invoke-VoiceSip $true}
        'regression' {
            & "$PSScriptRoot\Telephony.ps1" test
            & "$PSScriptRoot\Telephony.ps1" isolation
            & "$PSScriptRoot\Connectivity.ps1" check
        }
        default {Invoke-VoiceOperator $Action}
    }
} finally {Pop-Location}
