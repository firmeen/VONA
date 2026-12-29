"""Operator tests. All live sessions require an explicit action and a discovered key."""
import asyncio
import json
import time
import re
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


def answer_indicators(prompt, caption):
    # Report indicators only. Neither output transcripts nor caller audio are logged.
    text=re.sub(r"[\s,]", "", caption.lower())
    checks={
        "intro":r"เอไอ|ai|ปัญญาประดิษฐ์",
        "time":r"บ่ายสอง|14[:.]?00|14นาฬิกา|สิบสี่นาฬิกา",
        "rate":r"3600|สามพันหกร้อย",
        "change":r"5400|ห้าพันสี่ร้อย",
        "english":r"noon|twelve|12",
        "interrupt":r"จอดรถ|ที่จอด",
    }
    return dict(thai=bool(re.search("[ก-๙]",text)),
                english=bool(re.search("[a-z]{4}",text)),
                expected_phrase=bool(re.search(checks[prompt],text)))


async def direct(api,live,voice=None):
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
            selected=voice or init["value"]["voices"][0]
            assert selected in init["value"]["voices"]
            print("Requested preset",selected)
            await send("start",voice=selected)
            questions=iter(["time","rate","change","english","breakfast"])
            prompt="intro"
            caption=""
            active_turns=peak=0
            probe_at=None
            ready_for_question=True
            async def ask(name):
                nonlocal ready_for_question
                ready_for_question=False
                await send("question",id=name)
            received=turns=interruptions=clipped=energy=0
            start=time.monotonic()
            while time.monotonic()-start<72:
                frame=await asyncio.wait_for(ws.recv(),18)
                if isinstance(frame,bytes):
                    assert len(frame)%2==0 and frame
                    received+=len(frame)//2
                    samples=memoryview(frame).cast("h")
                    peak=max(peak,max(map(abs,samples)))
                    clipped+=sum(abs(x)>=32760 for x in samples)
                    energy+=sum(x*x for x in samples)
                    if prompt=="breakfast" and ready_for_question and peak>350:
                        probe_at=time.monotonic()
                        prompt="interrupt"
                        caption=""
                        peak=0
                        await ask(prompt)
                    continue
                event=json.loads(frame)
                if event["kind"] in ("error","ended"):
                    raise RuntimeError("Live session ended early")
                if event["kind"]=="caption":
                    caption=(caption+event["value"])[-2000:]
                if event["kind"]=="idle":
                    ready_for_question=True
                if event["kind"]=="flush":
                    interruptions+=1
                    if probe_at:
                        print("Synthetic command to flush event ms",round((time.monotonic()-probe_at)*1000,1))
                        probe_at=None
                    caption=""
                    peak=0
                if event["kind"]=="turn":
                    if not peak:
                        continue
                    turns+=1
                    active_turns+=int(peak>350)
                    if prompt!="breakfast":
                        print("Turn",prompt,"active PCM",peak>350,answer_indicators(prompt,caption))
                    peak=0
                    caption=""
                    if prompt=="interrupt":
                        if ready_for_question:
                            break
                        continue
                    if not ready_for_question:
                        while not ready_for_question:
                            msg=await asyncio.wait_for(ws.recv(),4)
                            if isinstance(msg,str):
                                result=json.loads(msg)
                                if result["kind"] in ("error","ended"):
                                    raise RuntimeError("Caller audio failed")
                                ready_for_question=result["kind"]=="idle"
                    prompt=next(questions,None)
                    if not prompt:
                        break
                    await ask(prompt)
            await send("stop")
            print("Native samples",received,"turn boundaries",turns,"interruptions",interruptions)
            if received:
                print("Near-full-scale samples",clipped,"RMS PCM16",round((energy/received)**.5,1))
            assert active_turns>=2 and received>2400
    async with websockets.connect("ws://localhost:8000/voice-lab/stream",
            origin="http://localhost:8000",proxy=None) as ws:
        await ws.send(ticket)
        await asyncio.wait_for(ws.wait_closed(),5)
        assert ws.close_code==1008
        print("PASSED ticket replay rejected")
