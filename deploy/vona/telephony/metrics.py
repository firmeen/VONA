"""Allowlisted diagnostics only. Never forward raw service output."""
import json
import re
import statistics
import subprocess
import math
import sys
from pathlib import Path

logs = subprocess.run(["docker","logs","--tail","5000","dograh-local-api-1"],
                      stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
if logs.returncode:
    sys.exit("Cannot read VONA API logs")
pattern = re.compile(
    r"VONA_LAB (?:probe=[0-9a-f]{16} channel=vona-[\d.]+ stasis_age_ms=[\d.-]+|"
    r"run=\d+ (?:external_media_ms=\d+ created=(?:True|False)|"
    r"workflow=\d+ media_start channel=vona-[\d.]+|"
    r"first_signal_ms=\d+ frame_samples=\d+|media_end in=\d+ out=\d+ peak=\d+))"
    r"|Stasis(?:Start|End): channel=vona-[\d.]+")
events = pattern.findall(logs.stdout.decode(errors="replace"))
def report(key, values):
    data = sorted(values)
    if data:
        print(key,"n",len(data),"median",round(statistics.median(data),2),
              "p95",data[math.ceil(len(data)*.95)-1],"max",data[-1])


if len(sys.argv)==2:
    lines = Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines()
    calls = [json.loads(line) for line in lines if line.startswith('{"test": "2000"')]
    probes = {row["id"] for row in calls}
    if len(probes) != 20 or not any("PASSED 20 completed" in line for line in lines):
        sys.exit("Incomplete 20-call sample")
    for key in ("setup_ms","first_rtp_ms","signal_ms"):
        report(key,[row[key] for row in calls])
    for key in ("matched","rx","gaps"):
        print(key,sum(row[key] for row in calls))
    channels = {}
    for probe,channel,age in re.findall(r"probe=(\w+) channel=([\w.-]+) stasis_age_ms=([\d.-]+)", "\n".join(events)):
        if probe in probes:
            channels[channel] = float(age)
    report("stasis_age_ms",channels.values())
    for kind in ("StasisStart","StasisEnd"):
        print(kind, sum(kind+": channel="+channel in events for channel in channels))
    runs = {int(n) for n,channel in re.findall(r"run=(\d+) workflow=\d+ media_start channel=([\w.-]+)", "\n".join(events)) if channel in channels}
    for key in ("external_media_ms","first_signal_ms"):
        report(key,[int(b) for a,b in re.findall(r"run=(\d+) "+key+r"=(\d+)", "\n".join(events)) if int(a) in runs])
elif len(sys.argv)==3:
    low,high = map(int,sys.argv[1:])
    for key in ("external_media_ms","first_signal_ms"):
        values = sorted(int(b) for a,b in re.findall(
            r"VONA_LAB run=(\d+) "+key+r"=(\d+)", "\n".join(events)) if low<=int(a)<=high)
        if values:
            print(key,"n",len(values),"median",statistics.median(values),
                  "p95",values[math.ceil(len(values)*.95)-1])
else:
    for event in events[-36:]:
        print(event)
