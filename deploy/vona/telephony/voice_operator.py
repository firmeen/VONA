"""Local operator. No Gemini key travels through this program."""
import base64
import json
import math
import os
from pathlib import Path
import struct
import sys
from urllib import error, request
import wave
import webbrowser

here = Path(__file__).resolve().parent
lab = here.parents[3] / "Dograh-Local/telephony"
route = json.loads((lab/"route.json").read_text())
owner = json.loads((lab/"owner.json").read_text())
for k in ("org", "config", "workflow"):
    if owner[k] != route[k]:
        sys.exit("Lab owner mismatch")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


client = request.build_opener(request.ProxyHandler({}), NoRedirect())
headers = {"Content-Type": "application/json"}


def api(path, body=None):
    url = "http://127.0.0.1:8000/api/v1/" + path
    req = request.Request(url, json.dumps(body).encode() if body is not None else None, headers)
    try:
        with client.open(req, timeout=55) as response:
            return json.load(response)
    except error.HTTPError as exc:
        sys.exit(f"VONA HTTP {exc.code}. Check local lab account, deployment and readiness.")
    except Exception:
        sys.exit("Local API unavailable. Check service health.")


def put(name, data):
    path = lab/name
    if path.exists() and path.read_bytes() != data:
        sys.exit("Unexpected local file change. Review " + name)
    if not path.exists():
        with path.open("xb") as out:
            out.write(data)


def fixture_bundle():
    # Precompute the exact telephone wire representation. No human input.
    def decode(c):
        i = 255-c
        return (-1 if i&128 else 1) * ((((i&15)*8+132)<<((i>>4)&7))-132)
    table = [decode(j) for j in range(256)]
    codes = bytes(min(range(256),key=lambda j:abs(table[j]-i)) for i in range(-32768,32768,8))
    fixtures = {}
    for name in json.loads((here/"fixtures.json").read_text(encoding="utf8")):
        with wave.open(str(lab/("voice-"+name+".wav")), "rb") as wav:
            if wav.getparams()[:3] != (1,2,16000):
                sys.exit("Expected mono PCM16 16 kHz fixture")
            pcm = wav.readframes(wav.getnframes())
        values = struct.iter_unpack("<hh",pcm[:len(pcm)//4*4])
        wire = bytes(codes[(32768+(x+y)//2)//8] for x,y in values)
        wire += b"\xff"*(-len(wire)%160)
        fixtures[name] = [base64.b64encode(x).decode() for x in (pcm,wire)]
    put("synthetic.json",json.dumps(fixtures).encode())


def prepare():
    if not (lab/"images.before-3b3.yaml").is_file():
        sys.exit("Backup required")
    spec = json.loads((here/"hotel.json").read_text(encoding="utf8"))
    state = lab/"voice.json"
    known = json.loads(state.read_text()) if state.exists() else {}
    numbers = "organizations/telephony-configs/"+str(route["config"])+"/phone-numbers"
    def assignment():
        return next((r for r in api(numbers)["phone_numbers"] if r["address"]=="2001"),None)
    assigned = assignment()
    if assigned and not known:
        sys.exit("Extension already in use. No changes.")
    fixture_bundle()
    if not known:
        if any(w["name"] == spec["name"] for w in api("workflow/fetch")):
            sys.exit("Existing named workflow needs manual review.")
        draft = json.loads((here/"thai.json").read_text(encoding="utf8"))
        draft["name"] = spec["name"]
        node = draft["workflow_definition"]["nodes"][0]["data"]
        node["greeting"] = spec["greeting"]
        node["prompt"] = "\n".join([spec["persona"],spec["boundary"],json.dumps(spec["facts"],ensure_ascii=False)])
        workflow = api("workflow/create/definition",draft)
        known = dict(workflow=workflow["id"],org=route["org"],config=route["config"])
        put("voice.json",json.dumps(known).encode())
    if known["org"] != route["org"] or known["config"] != route["config"] or known["workflow"]==route["workflow"]:
        sys.exit("Wrong route")
    if not any(w["id"]==known["workflow"] and w["name"]==spec["name"] for w in api("workflow/fetch")):
        sys.exit("Workflow ownership or identity mismatch")
    if not assigned:
        api(numbers,dict(address="2001",label="VONA Thai Voice Lab",inbound_workflow_id=known["workflow"]))
        assigned=assignment()
    if not assigned or not assigned["is_active"] or assigned["inbound_workflow_id"]!=known["workflow"]:
        sys.exit("2001 assignment mismatch")
    original = (lab/"route.conf").read_text()
    if original.count("2000,1,") != 1 or "Stasis("+route["app"]+")" not in original:
        sys.exit("Generated Stasis route mismatch")
    put("voice-route.conf",(original.rstrip()+"\n"+original.replace("2000,1,","2001,1,")).encode())
    with (lab/"usage-3b3.jsonl").open("ab"):
        pass
    print("PASSED lab",known["org"],"workflow",known["workflow"],"extension 2001. No provider requests.")


def main(action):
    session = api("auth/login",{k:owner[k] for k in ("email","password")})
    if session["user"]["organization_id"] != route["org"]:
        sys.exit("Organization mismatch")
    headers["Authorization"] = "Bearer "+session["token"]
    if action in ("test-live","test-kore","arm-direct","arm-sip","listen","discover"):
        state=api("voice-lab/command/status",{})
        if not state.get("policy",{}).get("live") or state["stopped"]:
            sys.exit("Requires enabled 3B.4 policy and remaining capacity.")
    if action in ("test-policy","test-direct","test-live","test-kore"):
        import asyncio
        from voice_checks import check_policy, direct
        if action=="test-policy":
            check_policy(client,headers)
        else:
            asyncio.run(direct(api,action in ("test-live","test-kore"),"Kore" if action=="test-kore" else None))
    elif action == "prepare":
        prepare()
    elif action in ("open","listen"):
        if action=="listen":
            if not state.get("saved") or not state.get("discovered"):
                sys.exit("Open the lab first, save a Free Tier key and run discover.")
            if state["busy"] or state["armed"] or state["stopped"] or state["attempts"]>=state["limit"]:
                sys.exit("No new permit available. Check Voice.ps1 status.")
            permit=api("voice-lab/command/arm-direct",{})
            if permit.get("armed")!="direct":
                sys.exit("Live access denied. Check Voice.ps1 status.")
            print("One synthetic session ready for 180 seconds. Select a voice and click Start live.")
        launch = api("voice-lab/command/launch",{})
        if not webbrowser.open("http://localhost:8000/voice-lab#"+launch["ticket"]):
            sys.exit("Cannot open default browser")
        print("Voice Lab opened. Link is single-use.")
    elif action in ("status","emergency-stop","discover","arm-sip","arm-direct","forget","report"):
        response=api("voice-lab/command/"+action,{})
        print(json.dumps(response,indent=2))
        if "error" in response:
            sys.exit(1)
    else:
        sys.exit("Unknown operator command")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as exc:
        sys.exit("Voice Lab operator failed: "+type(exc).__name__)
