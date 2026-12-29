$ErrorActionPreference = 'Stop'
foreach ($cmd in 'core show version','pjsip show endpoints','ari show status','http show status','dialplan show lab-only','module show') {
    docker exec dograh-local-asterisk-1 asterisk -rx $cmd | Select-String '22\.9|100[12]|600[01]|2000|[Ww]eb[Ss]ocket|res_ari|Enabled|[Bb]ound|Stasis|stasis|[Cc]odec_(ulaw|alaw|resample)|chan_pjsip|res_pjsip.so|res_rtp|vona_media|app_echo|app_playback|bridge_simple|[Nn]o such'
}
