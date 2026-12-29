[CmdletBinding()]
param([ValidateSet('check','enable','rollback')][string]$Action = 'check')
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$operator = Join-Path $base 'Dograh-Local'
$active = Join-Path $operator 'images.yaml'
$old = Join-Path $operator 'phase2-images.yaml'
$phase3 = Join-Path $PSScriptRoot 'phase3a.yaml'
$phase2 = Join-Path $PSScriptRoot 'images.yaml'

function Invoke-VonaCompose {
    & docker compose @args
    if ($LASTEXITCODE -ne 0) { throw 'Compose failed. Inspect service health before retrying.' }
}
function Wait-VonaApi {
    # The Celeron can take longer than the base healthcheck's start period.
    # Require a successful Docker probe even after a transient unhealthy state.
    $deadline = (Get-Date).AddMinutes(10)
    do {
        $row = (Invoke-VonaCompose ps -a --format json api | Out-String) | ConvertFrom-Json
        if (!$row -or $row.State -in @('dead','exited')) { throw 'API is not running.' }
        if ($row.State -eq 'running' -and $row.Health -eq 'healthy') { return }
        Start-Sleep -Seconds 8
    } while ((Get-Date) -lt $deadline)
    throw 'API did not pass health checks in ten minutes.'
}
function Start-VonaApi {
    Invoke-VonaCompose up -d --no-deps --no-build --pull never api
    Wait-VonaApi
}
function Confirm-Policy {
    $cfg = (Invoke-VonaCompose config --format json | Out-String) | ConvertFrom-Json
    if ($cfg.name -ne 'dograh-local' -or !$cfg.networks.'app-network'.internal -or
        !$cfg.networks.'voice-link'.internal -or $cfg.networks.'provider-wan'.internal -or
        $cfg.services.api.environment.MPS_API_URL -ne 'http://127.0.0.1:1') {
        throw 'Unexpected project, network or management URL.'
    }
    $nets = @{
        api=@('app-network','voice-link')
        egress=@('voice-link','provider-wan')
        loopback=@('windows','app-network')
        postgres=@('app-network')
        redis=@('app-network')
        minio=@('app-network')
        ui=@('app-network')
    }
    if ($cfg.services.asterisk) {
        if (!$cfg.networks.'ari-link'.internal -or !$cfg.networks.'sip-lab'.internal -or
            $cfg.services.api.environment.TELEPHONY_WS_TOKEN_ENFORCE -ne 'true') {
            throw 'Invalid local PBX isolation.'
        }
        $nets.api += 'ari-link'
        $nets.asterisk = @('ari-link','sip-lab')
    }
    if (Compare-Object @($nets.Keys) @($cfg.services.PSObject.Properties.Name)) {
        throw 'Unexpected Compose services'
    }
    foreach ($name in $nets.Keys) {
        $svc = $cfg.services.$name
        if (Compare-Object $nets[$name] @($svc.networks.PSObject.Properties.Name)) {
            throw "Unexpected network membership for $name"
        }
        foreach ($port in $svc.ports) {
            if ($name -ne 'loopback' -or $port.host_ip -ne '127.0.0.1' -or
                $port.published -notin @('3010','8000','9000')) { throw "Unexpected port for $name" }
        }
    }
    $expected = @(Get-Content "$PSScriptRoot\providers.txt" | ForEach-Object { "$($_):10.254.73.2" })
    $actual = @($cfg.services.api.extra_hosts | ForEach-Object { $_ -replace '=',':' })
    if (Compare-Object $expected $actual) { throw 'API host list and gateway policy differ.' }
    Write-Host 'VONA network policy and provider mappings match.'
}

Push-Location "$base\Dograh"
try {
    if ($Action -eq 'rollback') {
        if (!(Test-Path $old) -or (Get-FileHash $old).Hash -ne (Get-FileHash $phase2).Hash) {
            throw 'Cannot verify the Phase 2 backup.'
        }
        if ((Get-FileHash $active).Hash -ne (Get-FileHash $phase3).Hash) {
            throw 'Inspect changed operator files before rollback.'
        }
        Invoke-VonaCompose stop egress
        Copy-Item -LiteralPath $old -Destination $active
        Start-VonaApi
        return
    }
    if ($Action -eq 'enable') {
        if ((Get-FileHash $active).Hash -eq (Get-FileHash $phase2).Hash) {
            if (!(Test-Path $old)) { Copy-Item -LiteralPath $active -Destination $old }
            if ((Get-FileHash $old).Hash -ne (Get-FileHash $active).Hash) { throw 'Backup conflict.' }
            Copy-Item -LiteralPath $phase3 -Destination $active
        } elseif ((Get-FileHash $active).Hash -ne (Get-FileHash $phase3).Hash) {
            throw 'The active configuration has independent changes.'
        }
    }
    Confirm-Policy
    if ($Action -eq 'enable') {
        Invoke-VonaCompose up -d --no-deps --no-build --pull never --wait --wait-timeout 90 egress
        Start-VonaApi
    }
    if ($Action -eq 'check') { Wait-VonaApi }
    Get-Content -Raw "$PSScriptRoot\check_egress.py" | docker compose exec -T api python -u -
    if ($LASTEXITCODE -ne 0) { throw 'Provider connectivity or isolation probe failed.' }
} finally { Pop-Location }
