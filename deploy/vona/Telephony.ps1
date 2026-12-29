[CmdletBinding()]
param(
    [ValidateSet('build','start','stop','restart','status','health','logs','cli','endpoints','channels',
        'test','test-echo','test-vona','test-abandon','benchmark','sample','isolation','rollback')]
    [string]$Action = 'status',
    [ValidateSet('core show version','core show channels count','module show','pjsip show endpoints',
        'http show status','ari show status','rtp show settings','dialplan show lab-only')]
    [string]$Command = 'core show version',
    [ValidateRange(1,3)][int]$Width = 1
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$base = (Resolve-Path "$root\..\Dograh").Path
$ops = (Resolve-Path "$root\..\Dograh-Local").Path
$lab = "$ops\telephony"
$src = "$PSScriptRoot\telephony"
$target = "$PSScriptRoot\phase3b2.yaml"
$active = "$ops\images.yaml"
$voice = "$PSScriptRoot\phase3b3.yaml"
$old = "$lab\before\images.yaml"
$manifest = $active
$pbx = 'dograh-local-asterisk-1'
$api = 'dograh-local-api-1'

function Invoke-LabCompose {
    & docker compose -p dograh-local --env-file "$base\.env" -f "$base\docker-compose.yaml" -f "$ops\private.yaml" -f $manifest @args
    if ($LASTEXITCODE) { throw 'Compose failed. Check Docker Desktop, image tags and private overrides.' }
}
function Invoke-LabPython {
    & python @args
    if ($LASTEXITCODE) { throw 'Lab validation failed. See docs/TELEPHONY_TESTING.md.' }
}
function Invoke-PbxCommand([string]$Query) {
    docker exec $pbx asterisk -rx $Query
    if ($LASTEXITCODE) { throw 'Asterisk CLI unavailable. Check PBX status.' }
}
function Test-SameConfig($left, $right) {
    return ((Test-Path $left) -and (Test-Path $right) -and
        (Get-FileHash $left).Hash -eq (Get-FileHash $right).Hash)
}
function Assert-LabPolicy {
    $cfg = (Invoke-LabCompose --profile sip-test config --format json | Out-String) | ConvertFrom-Json
    if ($cfg.name -ne 'dograh-local' -or !$cfg.networks.'app-network'.internal -or
        !$cfg.networks.'voice-link'.internal -or !$cfg.networks.'sip-lab'.internal -or
        !$cfg.networks.'ari-link'.internal -or $cfg.services.api.environment.TELEPHONY_WS_TOKEN_ENFORCE -ne 'true' -or
        $cfg.services.api.environment.ENABLE_ARI_MANAGER -ne 'true') { throw 'Unsafe network or token settings.' }
    $nets = @{asterisk=@('sip-lab','ari-link'); siptest=@('sip-lab'); api=@('ari-link','voice-link','app-network')}
    foreach ($name in $nets.Keys) {
        $s = $cfg.services.$name
        if ($s.ports -or $s.privileged -or $s.network_mode -or
            (Compare-Object $nets[$name] @($s.networks.PSObject.Properties.Name))) {
            throw "Unexpected exposure or network for $name"
        }
    }
}
function Wait-LabService($container) {
    $end = (Get-Date).AddMinutes(10)
    do {
        $health = docker inspect --format '{{.State.Health.Status}}' $container
        if ($LASTEXITCODE) { throw "Missing container $container" }
        if ($health -eq 'healthy') { return }
        Start-Sleep -Seconds 5
    } while ((Get-Date) -lt $end)
    throw "$container did not become healthy within ten minutes"
}
function Wait-LabListener {
    $end = (Get-Date).AddMinutes(3)
    do {
        $result = python "$src\ari_check.py"
        if (!$LASTEXITCODE) { $result; return }
        Start-Sleep -Seconds 5
    } while ((Get-Date) -lt $end)
    $result
    throw 'ARI listener unavailable. Verify API health, app registration and local credentials.'
}
function Confirm-LabHealth {
    Wait-LabService $pbx
    Wait-LabService $api
    $modules = Invoke-PbxCommand 'module show'
    foreach ($mod in 'chan_pjsip','res_pjsip','res_ari','res_ari_channels','res_ari_events','res_ari_bridges',
        'app_stasis','res_stasis','chan_websocket','res_websocket_client','codec_ulaw','codec_alaw',
        'codec_resample','res_rtp_asterisk','res_http_websocket','app_echo','app_playback','app_dial') {
        if (!($modules -match "^$mod\.so\s+.*Running")) { throw "Missing running module $mod" }
    }
    Write-Host 'PASSED Asterisk and API healthy, 18 required modules running'
    Wait-LabListener
}
function Get-LabRunCount {
    $result = Get-Content -Raw "$src\verify_run.py" | docker exec -i $api python -
    if ($LASTEXITCODE -or "$result" -notmatch '^\d+$') { throw 'Check lab workflow assignment and database access.' }
    return [int]$result
}
function Invoke-SipTest([string]$Mode) {
    if ($Mode -ne 'echo') {
        Invoke-LabPython "$src\ari_check.py" --idle
        $before = Get-LabRunCount
    }
    Invoke-LabCompose run -T --rm --no-deps --pull never siptest $Mode
    if ($Mode -eq 'abandon') { Start-Sleep -Seconds 46 } else { Start-Sleep -Seconds 3 }
    if ($Mode -ne 'echo') {
        Invoke-LabPython "$src\ari_check.py" --idle
        $expected = 1
        if ($Mode -eq 'sample') { $expected = 20 }
        if ($Mode -match '^bench([123])$') { $expected = 2 * [int]$Matches[1] }
        $actual = (Get-LabRunCount) - $before
        if ($actual -ne $expected) { throw "Expected $expected new lab media runs, saw $actual. Check logs." }
        Write-Host "PASSED $actual completed VONA audio run(s)"
    }
    Write-Host "PASSED local SIP $Mode"
}
Push-Location $root
try {
    if ($Action -eq 'build') {
        & "$src\Prepare.ps1"
        & "$PSScriptRoot\Build.ps1" api
        docker build --pull=false -t localhost/vona-api:1.55.0-3b2 -f "$src\api.Dockerfile" .
        if ($LASTEXITCODE) { throw 'API lab image build failed' }
        docker build -t localhost/vona-asterisk:22.9.0 -f "$src\pbx.Dockerfile" $src
        if ($LASTEXITCODE) { throw 'PBX image build failed' }
        docker build -t localhost/vona-siptest:3.7.7 -f "$src\client.Dockerfile" $src
        if ($LASTEXITCODE) { throw 'SIP client image build failed' }
        return
    }
    if (Test-SameConfig $active $voice) {
        if ($Action -eq 'rollback') { throw 'Run Voice.ps1 rollback first.' }
        $target = $voice
    }
    if ($Action -eq 'start') {
        & "$src\Prepare.ps1"
        if (!(Test-SameConfig $old "$PSScriptRoot\phase3a.yaml") -or
            (!(Test-SameConfig $active $old) -and !(Test-SameConfig $active $target))) {
            throw 'Unrecognized operator manifest. Review local edits before activation.'
        }
        $manifest = $target
        Assert-LabPolicy
        $tag = if ($target -eq $voice) { 'localhost/vona-api:1.55.0-3b3' } else { 'localhost/vona-api:1.55.0-3b2' }
        foreach ($image in $tag,'localhost/vona-asterisk:22.9.0','localhost/vona-siptest:3.7.7') {
            docker image inspect --format '{{.Id}}' $image | Out-Null
            if ($LASTEXITCODE) { throw 'Run Telephony.ps1 build first.' }
        }
        if (!(Test-Path "$lab\route.json")) {
            if (Test-SameConfig $active $target) { throw 'Restore the lab backup before starting.' }
            Invoke-LabPython "$src\provision.py"
        }
        foreach ($file in 'owner.json','route.json','route.conf','ari-user.conf','ari.key','sip-users.conf','sip.json','media.key','test.wav') {
            if (!(Test-Path -LiteralPath "$lab\$file" -PathType Leaf)) { throw "Restore missing lab file $file" }
        }
        if (!(Test-SameConfig $active $target)) { Copy-Item -LiteralPath $target -Destination $active }
        $manifest = $active
        Invoke-LabCompose up -d --no-deps --no-build --pull never asterisk api
        Confirm-LabHealth
        return
    }
    if ($Action -eq 'status') { Invoke-LabCompose ps -a; return }
    if ($Action -eq 'rollback' -and (Test-SameConfig $active $old)) {
        Invoke-LabCompose up -d --no-deps --no-build --pull never api
        Wait-LabService $api
        return
    }
    if (!(Test-SameConfig $active $target)) { throw 'Phase 3B.2 is inactive or modified. Check images.yaml.' }
    switch ($Action) {
        'stop' { Invoke-LabCompose stop asterisk }
        'restart' { Invoke-LabCompose restart asterisk; Confirm-LabHealth }
        'health' { Confirm-LabHealth }
        'logs' { Invoke-LabPython "$src\metrics.py" }
        'cli' { Invoke-PbxCommand $Command }
        'endpoints' { Invoke-PbxCommand 'pjsip show endpoints' }
        'channels' { Invoke-PbxCommand 'core show channels count' }
        'test' { Invoke-SipTest test }
        'test-echo' { Invoke-SipTest echo }
        'test-vona' { Invoke-SipTest vona }
        'test-abandon' { Invoke-SipTest abandon }
        'sample' { Invoke-SipTest sample }
        'benchmark' { Invoke-SipTest "bench$Width" }
        'isolation' {
            Confirm-LabHealth
            Invoke-LabPython "$src\isolation.py"
            Get-Content -Raw "$src\media_auth.py" | docker exec -i $api python -
            if ($LASTEXITCODE) { throw 'Media rejection check failed' }
        }
        'rollback' {
            if (!(Test-SameConfig $old "$PSScriptRoot\phase3a.yaml")) { throw 'Unverified Phase 3A backup.' }
            docker image inspect --format '{{.Id}}' localhost/vona-api:1.55.0-3a | Out-Null
            if ($LASTEXITCODE) { throw 'Rebuild Phase 3A first.' }
            Invoke-LabCompose stop asterisk
            Copy-Item -LiteralPath $old -Destination $active
            Invoke-LabCompose up -d --no-deps --no-build --pull never api
            Wait-LabService $api
            Write-Host 'Phase 3A restored. Lab records and private files retained.'
        }
    }
} finally {
    Pop-Location
}
