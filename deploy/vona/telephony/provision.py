"""Provision a separate, local-only account and ARI workflow. No direct SQL."""
import json
import os
import re
import secrets
import sys
from pathlib import Path
from urllib import request, error

src = Path(__file__).resolve().parent
lab = src.parents[3] / "Dograh-Local" / "telephony"
state = lab / "owner.json"
if not (lab / "before/images.yaml").exists():
    sys.exit("Use Prepare.ps1 to protect the operator directory first.")
if not state.exists():
    with state.open("x") as f:
        json.dump(dict(email="vona.lab."+secrets.token_hex(8)+"@example.com",
                       password=secrets.token_urlsafe(32), ari=secrets.token_hex(24),
                       sip={k: secrets.token_hex(24) for k in ("1001","1002")},
                       media=secrets.token_hex(32)), f)
data = json.loads(state.read_text())
def save():
    tmp = state.with_suffix(".new")
    tmp.write_text(json.dumps(data))
    os.replace(tmp, state)


class LocalOnly(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


http = request.build_opener(request.ProxyHandler({}), LocalOnly())
headers = {"Content-Type": "application/json"}
def api(route, body=None, expected=(), method=None):
    req = request.Request("http://127.0.0.1:8000/api/v1/" + route,
                          json.dumps(body).encode() if body is not None else None, headers, method=method)
    try:
        with http.open(req, timeout=60) as res:
            return json.load(res)
    except error.HTTPError as err:
        if err.code in expected:
            return None
        try:
            detail = json.load(err).get("detail")
            if isinstance(detail, list):
                print("Invalid fields", [v.get("loc") for v in detail])
        except Exception:
            pass
        sys.exit(f"VONA API {route} HTTP {err.code}. No configuration overwritten.")


if api("workflow/fetch", expected=(401,403)) is not None:
    sys.exit("Unauthenticated workflow listing accepted. Stop and check authentication.")
auth = {k:data[k] for k in ("email","password")}
if "org" not in data:
    session = api("auth/signup",dict(auth,name="VONA SIP Lab"),(409,))
else:
    session = None
session = session or api("auth/login", auth)
org = session["user"]["organization_id"]
if "org" in data and org != data["org"]:
    sys.exit("Lab workspace mismatch")
data["org"] = org
save()
headers["Authorization"] = "Bearer " + session["token"]
if "workflow" not in data:
    w = api("workflow/create/definition",json.loads((src/"thai.json").read_text(encoding="utf-8")))
    data["workflow"] = w["id"]
    save()
expected = {data["workflow"]}
if (lab/"voice.json").is_file():
    voice = json.loads((lab/"voice.json").read_text())
    if voice["org"] != org:
        sys.exit("Unexpected voice lab owner")
    expected.add(voice["workflow"])
if {w["id"] for w in api("workflow/fetch")} != expected:
    sys.exit("Unexpected workflow visibility in the dedicated lab. Check organization assignment.")
print("PASSED login, anonymous denial and dedicated workflow visibility")
print("Dedicated local workspace",org,"workflow",data["workflow"])
# The OSS run authorizer requires a complete provider selection even for
# transport tests. Use the built-in keyless, self-hosted provider in the
# dedicated lab only. The image supplies a local tone processor, no models.
models = "model-connections/"
default = api(models+"default")["model_configuration_uuid"]
if default and default != data.get("model"):
    sys.exit("Unexpected lab model preference. Existing settings untouched.")
if not default:
    name = "VONA local calibration (no inference)"
    path = models + "provider-connections"
    conn = next((v for v in api(path) if v["name"] == name),None)
    if not conn:
        conn = api(path,dict(name=name,provider="speaches"))
    if conn["provider"] != "speaches" or conn["configured_credentials"]:
        sys.exit("Lab requires a keyless self-hosted connection.")
    selection = {"provider_connection_uuid":conn["uuid"],"settings":{}}
    path = models + "model-configurations"
    model = next((v for v in api(path) if v["name"] == name),None)
    if not model:
        model = api(path,dict(name=name,configuration=dict(
            version=3,mode="pipeline",llm=selection,stt=selection,tts=selection)))
    data["model"]=model["uuid"]
    save()
    api(models+"default",dict(model_configuration_uuid=data["model"]),method="PUT")
print("Local self-hosted profile selected")
root = "organizations/telephony-configs"
if "config" not in data:
    name = "VONA local PBX 2000"
    existing = [v for v in api(root)["configurations"] if v["name"] == name]
    if existing:
        cfg = existing[0]
    else:
        cfg = api(root,dict(name=name,is_default_outbound=False,config=dict(
            provider="ari",ari_endpoint="http://asterisk:8088",app_name="vona_lab",
            app_password=data["ari"],ws_client_name="vona_media",dial_string_template="PJSIP/{number}")))
    data["config"] = cfg["id"]
    save()
cfg_path = root + "/" + str(data["config"])
cfg = api(cfg_path)
creds = cfg["credentials"]
app = creds.get("stasis_app_name","")
if cfg["provider"]!="ari" or not re.fullmatch("[a-zA-Z0-9_-]{5,80}",app):
    sys.exit("Expected generated Stasis app is unavailable.")
numbers = cfg_path + "/phone-numbers"
assigned = next((v for v in api(numbers)["phone_numbers"] if v["address"]=="2000"),None)
if not assigned:
    assigned = api(numbers,dict(address="2000",label="VONA SIP lab",inbound_workflow_id=data["workflow"]))
if assigned["inbound_workflow_id"] != data["workflow"] or not assigned["is_active"]:
    sys.exit("Extension 2000 has a different assignment or is disabled. Inspect it in VONA.")
route = {k:data[k] for k in ("org","config","workflow")}
route["app"] = app
dialplan = "exten => 2000,1,Set(TIMEOUT(absolute)=45)\n same => n,Set(VONA_PROBE=${PJSIP_HEADER(read,Call-ID)})\n same => n,Stasis("+app+")\n same => n,Hangup()\n"
if (lab/"route.json").exists():
    if json.loads((lab/"route.json").read_text()) != route:
        sys.exit("Lab route changed. Check ownership before reconfiguration.")
    if (lab/"route.conf").read_text() != dialplan:
        before = lab/"before/route.conf"
        old = "".join(s for s in dialplan.splitlines(True) if "VONA_PROBE" not in s)
        if not before.exists() or before.read_text() != old or (lab/"route.conf").read_text() != old:
            sys.exit("Unknown dialplan edit. Review lab route before starting.")
        (lab/"route.conf").write_text(dialplan)
    print("Existing lab route verified.")
    sys.exit(0)
(lab/"route.conf").write_text(dialplan)
(lab/"media.key").write_text(data["media"])
(lab/"sip.json").write_text(json.dumps(data["sip"]))
(lab/"ari.key").write_text(data["ari"])
(lab/"ari-user.conf").write_text("[vona_lab]\ntype=user\nread_only=no\npassword="+data["ari"]+"\n")
(lab/"sip-users.conf").write_text("".join(
    f"[{k}-auth]\ntype=auth\nauth_type=userpass\nusername={k}\npassword={pw}\n"
    for k,pw in data["sip"].items()))

print("Verified configuration",data["config"],"and generated Stasis route. Inactive:",bool(cfg.get("inactive")))

# A short calibration tone for Asterisk Playback, no recorded speech.
import math
import struct
import wave
with wave.open(str(lab/"test.wav"), "wb") as out:
    out.setparams((1, 2, 8000, 0, "NONE", "NONE"))
    out.writeframes(b"".join(struct.pack("<h",round(7200*math.sin(2*math.pi*640*i/8000)))
                             for i in range(12800)))
(lab/"route.json").write_text(json.dumps(route))
