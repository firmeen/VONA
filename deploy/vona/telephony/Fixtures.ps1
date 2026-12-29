$ErrorActionPreference='Stop'
$lab=(Resolve-Path "$PSScriptRoot\..\..\..\..\Dograh-Local\telephony").Path
$items=Get-Content -Raw -Encoding UTF8 "$PSScriptRoot\fixtures.json" | ConvertFrom-Json
$voice=New-Object -ComObject SAPI.SpVoice
$english=$voice.Voice
$thai=New-Object -ComObject SAPI.SpObjectToken
$thai.SetId('HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_thTH_Pattara')
foreach($p in $items.PSObject.Properties) {
    if ($p.Name -notmatch '^[a-z]+$') {throw 'Bad fixture ID'}
    $path="$lab\voice-$($p.Name).wav"
    if ($p.Name -eq 'english') {$voice.Voice=$english} else {$voice.Voice=$thai}
    $stream=New-Object -ComObject SAPI.SpFileStream
    $stream.Format.Type=18
    $stream.Open($path,3,$false)
    try {
        $voice.AudioOutputStream=$stream
        [void]$voice.Speak([string]$p.Value,0)
    } finally { $stream.Close() }
    if ((Get-Item $path).Length -lt 6000) { throw 'Empty synthesized audio' }
    Write-Host "Synthetic $($p.Name)" (Get-Item $path).Length
}
