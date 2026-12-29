$ErrorActionPreference = 'Stop'
$local = (Resolve-Path "$PSScriptRoot\..\..\..\..\Dograh-Local").Path
$lab = Join-Path $local 'telephony'
if (!(Test-Path $lab)) {
    New-Item -ItemType Directory -Path $lab | Out-Null
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    & icacls $lab /inheritance:r /grant:r "*${sid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null
    if ($LASTEXITCODE) { throw 'Failed to protect lab directory' }
}
if ((Get-Acl $lab).Access | Where-Object { $_.IsInherited }) { throw 'Check telephony directory ACL' }
$backup = Join-Path $lab 'before'
if (!(Test-Path $backup)) { New-Item -ItemType Directory $backup | Out-Null }
foreach ($f in 'images.yaml','private.yaml','Dograh.ps1','nginx.conf') {
    if (!(Test-Path "$backup\$f")) { Copy-Item -LiteralPath "$local\$f" -Destination "$backup\$f" }
}
foreach ($f in 'Connectivity.ps1','Build.ps1','api.Dockerfile','phase3a.yaml') {
    if (!(Test-Path "$backup\$f")) { Copy-Item -LiteralPath "$PSScriptRoot\..\$f" -Destination "$backup\$f" }
}
Write-Host 'Protected local backup present.'
