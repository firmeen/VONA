"""Operator tests. All live sessions require an explicit action and a discovered key."""
import asyncio
import json
import time
from urllib import request,error
import websockets


def check_policy(client,headers):
    for path in ("telephony/initiate-call","public/agent/test/unassigned","campaign/0/start",
                 "campaign/0/resume","campaign/0/redial","sms","messages","mcp"):
        req=request.Request("http://127.0.0.1:8000/api/v1/"+path,data=b"{}",headers=headers)
        try:
            with client.open(req,timeout=8):
                raise RuntimeError("Policy failed")
        except error.HTTPError as exc:
            print(path,exc.code)
            assert exc.code==403
    req=request.Request("http://127.0.0.1:8000/api/v1/voice-lab/command/status",data=b"{}")
    try:
        with client.open(req,timeout=8):
            raise RuntimeError("No lab authentication")
    except error.HTTPError as exc:
        assert exc.code in (401,403)
    print("PASSED inbound-only endpoints, anonymous lab denial")


async def direct(api,live):
    if live:
        state=api("voice-lab/command/arm-direct",{})
        if state.get("armed")!="direct":
            raise PermissionError("No live permit")
    ticket=api("voice-lab/command/launch",{})["ticket"]
    async with websockets.connect("ws://localhost:8000/voice-lab/stream",
            origin="http://localhost:8000",proxy=None,max_size=2**20) as ws:
        await ws.send(ticket)
        init=json.loads(await asyncio.wait_for(ws.recv(),10))
        assert init["kind"]=="init" and "time" in init["value"]["questions"]
        print("PASSED single-use ticket and organization check")
        async def send(op,**kwargs):
            await ws.send(json.dumps({"op":op,**kwargs}))
        if not live:
            await send("question",id="time")
            samples=0
            while True:
                frame=await asyncio.wait_for(ws.recv(),5)
                if isinstance(frame,bytes):
                    assert len(frame)%2==0 and max(map(abs,memoryview(frame).cast("h")))>500
                    samples+=len(frame)//2
                elif json.loads(frame)["kind"]=="idle":
                    break
            assert samples>=8000
            print("PASSED synthetic preview only. PCM16 16000 Hz samples",samples)
        else:
            await send("start",voice=init["value"]["voices"][0])
            questions=iter(["time","rate","change","english"])
            received=turns=interruptions=0
            start=time.monotonic()
            while time.monotonic()-start<72:
                frame=await asyncio.wait_for(ws.recv(),18)
                if isinstance(frame,bytes):
                    received+=len(frame)//2
                    continue
                event=json.loads(frame)
                if event["kind"] in ("error","ended"):
                    raise RuntimeError("Live session ended early")
                if event["kind"]=="flush":
                    interruptions+=1
                if event["kind"]=="turn":
                    turns+=1
                    q=next(questions,None)
                    if not q:
                        break
                    await send("question",id=q)
            await send("stop")
            print("Native samples",received,"turn boundaries",turns,"interruptions",interruptions)
            assert turns>=2 and received>2400
    async with websockets.connect("ws://localhost:8000/voice-lab/stream",
            origin="http://localhost:8000",proxy=None) as ws:
        await ws.send(ticket)
        await asyncio.wait_for(ws.wait_closed(),5)
        assert ws.close_code==1008
        print("PASSED ticket replay rejected")
