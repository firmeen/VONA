import json, urllib.request
spec=json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:8000/api/v1/openapi.json", timeout=80))
for p,ops in spec["paths"].items():
    if any(s in p for s in ("telephony-config", "phone-number", "auth/signup", "auth/login","create-definition","publish","telephony_config","phone_number")):
        for m,o in ops.items():
            print(m,p,str(o.get("requestBody",{}))[:160])
for k,v in spec['components']['schemas'].items():
    if any(s in k.lower() for s in ('telephonyconfiguration','phonenumber','ariconfiguration','signup','createworkflow')):
        print(k,v.get("required"),list(v.get("properties",{})))
