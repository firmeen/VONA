"""Probe ARI from the API network namespace. No password in argv or logs."""
import json
import subprocess
import sys
from pathlib import Path

protected = Path(__file__).resolve().parents[4]/"Dograh-Local"/"telephony"
route = json.loads((protected/"route.json").read_text())
key = (protected/"ari.key").read_text()
probe = """
import base64, json, urllib.request as req, urllib.error
client = req.build_opener(req.ProxyHandler({}))
def get(path, auth=True):
    headers = {}
    if auth:
        headers["Authorization"] = "Basic "+base64.b64encode(("vona_lab:"+key).encode()).decode()
    with client.open(req.Request("http://asterisk:8088/ari/"+path,headers=headers),timeout=8) as r:
        return json.load(r)
try:
    get("asterisk/info",False)
    raise RuntimeError("Missing ARI challenge")
except urllib.error.HTTPError as err:
    assert err.code in (401,403),err.code
    print("Unauthenticated ARI rejected",err.code)
info=get("asterisk/info")
print("Authenticated ARI",info["system"]["version"])
registered=any(a["name"]==app for a in get("applications"))
channels=get("channels")
bridges=get("bridges")
print("Generated Stasis app registered:",registered,"channels:",len(channels),"bridges:",len(bridges))
if not registered or (idle and (channels or bridges)):
    raise SystemExit(1)
"""
prefix = "key="+repr(key)+"\napp="+repr(route["app"])+"\nidle="+repr("--idle" in sys.argv)+"\n"
result = subprocess.run(["docker","exec","-i","dograh-local-api-1","python","-"],
                        input=(prefix+probe).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
print(result.stdout.decode(),end="")
if result.returncode:
    print("ARI check failed. Check private DNS, ARI credentials, manager subscription and channel cleanup.")
sys.exit(result.returncode)
