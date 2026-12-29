[CmdletBinding()]
param([ValidateSet('both','ui','api')][string]$Service = 'both')
$ErrorActionPreference = 'Stop'
Push-Location (Resolve-Path "$PSScriptRoot\..\..")
try {
    if ($Service -ne 'ui') {
        docker build --progress=plain -t localhost/vona-api:1.55.0-3a -f deploy/vona/api.Dockerfile .
        if ($LASTEXITCODE -ne 0) { throw 'API build failed' }
    }
    if ($Service -ne 'api') {
        docker build --progress=plain -t localhost/vona-ui:1.55.0 -f ui/Dockerfile .
        if ($LASTEXITCODE -ne 0) { throw 'UI build failed' }
    }
} finally {
    Pop-Location
}
