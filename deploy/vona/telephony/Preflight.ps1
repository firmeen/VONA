$ErrorActionPreference='Stop'
$ops=(Resolve-Path "$PSScriptRoot\..\..\..\..\Dograh-Local").Path
$lab="$ops\telephony"
$active="$ops\images.yaml"
$expected="$PSScriptRoot\..\phase3b2.yaml"
if ((Get-FileHash $expected).Hash -ne (Get-FileHash $active).Hash) { throw 'Start on the verified 3B.2 profile' }
if (!(Test-Path "$lab\images.before-3b3.yaml")) {Copy-Item -LiteralPath $active -Destination "$lab\images.before-3b3.yaml"}
if ((Get-FileHash "$lab\images.before-3b3.yaml").Hash -ne (Get-FileHash $active).Hash) {throw 'Backup mismatch'}
Write-Host 'Backup verified'
Get-CimInstance Win32_Processor | Format-List Name,NumberOfLogicalProcessors
Get-CimInstance Win32_OperatingSystem | Format-List TotalVisibleMemorySize,FreePhysicalMemory
docker exec dograh-local-asterisk-1 asterisk -rx 'dialplan show 2001@lab-only'
docker exec dograh-local-api-1 python -c "from importlib.metadata import version;print([(p,version(p)) for p in ['google-genai','numpy','websockets','aiohttp']])"
docker exec dograh-local-api-1 python -c "import os; print({k:os.getenv(k) for k in ['FASTAPI_WORKERS','ENABLE_ARI_MANAGER','ENABLE_CAMPAIGN_ORCHESTRATOR','ENABLE_TELEMETRY','TELEPHONY_WS_TOKEN_ENFORCE']})"
foreach($s in 'postgres','redis','minio','api','asterisk'){
    docker inspect --format '{{range .Mounts}}{{.Type}} {{.Name}} -> {{.Destination}} {{end}}' "dograh-local-$s-1"
}
