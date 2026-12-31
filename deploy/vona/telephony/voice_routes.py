"""Loopback lab. Exchange a short-lived launcher ticket, never put auth in URLs."""
import asyncio
import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket
from fastapi.responses import HTMLResponse

from api.db import db_client
from api.services.auth.depends import get_user_ws
from api.services.authz.context import require, require_ws
from api.services.authz.permissions import Perm
from api.services.pipecat import voice_live as live

router = APIRouter()
_permissions = (Perm.CREDENTIALS_MANAGE,Perm.WORKFLOWS_READ,Perm.CALLS_CREATE)
_tickets = {}


async def check(user):
    if user.selected_organization_id != live.ROUTE["org"]:
        raise HTTPException(403)
    wf=await db_client.get_workflow(live.ROUTE["workflow"],organization_id=user.selected_organization_id)
    if not wf or wf.name != live.CONFIG["name"]:
        raise HTTPException(404)


@router.post("/api/v1/voice-lab/command/{action}",include_in_schema=False)
async def command(action:str, request:Request, user=Depends(require(*_permissions))):
    await check(user)
    if request.headers.get("origin") or not request.headers.get("authorization","").startswith("Bearer "):
        raise HTTPException(403)
    if action=="launch":
        _tickets.clear()
        ticket=secrets.token_urlsafe(32)
        _tickets[ticket]=(live.CLOCK()+60,request.headers["authorization"][7:])
        return {"ticket":ticket}
    if action=="emergency-stop":
        return live.emergency_stop()
    if action=="discover":
        return await live.discover()
    if action=="report":
        return {"events":live.history()}
    if action=="forget":
        return live.set_key(None)
    if action in ("arm-sip","arm-direct"):
        return live.arm(action.split("-")[1])
    if action=="status":
        return live.status()
    raise HTTPException(404)


@router.get("/voice-lab",include_in_schema=False)
async def shell():
    return HTMLResponse(Path(__file__).with_name("voice_lab.html").read_text(encoding="utf8"),
        headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
                 "Permissions-Policy":"microphone=(), camera=()",
                 "Content-Security-Policy":"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self' ws://localhost:8000; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})


async def authorize(ws):
    if ws.headers.get("origin")!="http://localhost:8000":
        raise PermissionError()
    await ws.accept()
    token=await asyncio.wait_for(ws.receive_text(),6)
    entry=_tickets.pop(token,None)
    if not entry or entry[0]<live.CLOCK():
        raise PermissionError()
    user=await get_user_ws(ws,token=entry[1],api_key=None)
    await require_ws(*_permissions)(websocket=ws,user=user)
    await check(user)
    return user


def next_deadline(due,now,duration):
    # Absorb normal jitter but never burst to catch up after a long stall.
    return max(due, now-duration/2)+duration


async def direct(ws):
    lock=asyncio.Lock()
    session=runner=player=None
    tagged=False

    async def emit(kind,value=None):
        async with lock:
            if kind=="pcm":
                if tagged:
                    value=session.turn.to_bytes(4,"big")+value
                await asyncio.wait_for(ws.send_bytes(value),3)
            else:
                if kind=="flush" and session and tagged:
                    value=session.turn
                await asyncio.wait_for(ws.send_json({"kind":kind,"value":value}),3)

    async def play(name,target):
        pcm=live.SYNTHETIC[name][0]
        await emit("playing",name)
        if target:
            if target.connected is None or "ready_ms" not in target.stats:
                await emit("error","Wait for provider readiness")
                return
            # Pace from a monotonic deadline so per-frame work does not stretch the fixture.
            due=live.CLOCK()
            for part in (pcm,bytes(32000)):
                for i in range(0,len(part),640):
                    chunk=part[i:i+640]
                    try:
                        await target.input(chunk,part is pcm and live.active(chunk))
                    except asyncio.QueueFull:
                        target.stats["error"]="input_overflow"
                        if runner:
                            runner.cancel()
                        return
                    due=next_deadline(due,live.CLOCK(),len(chunk)/32000)
                    await asyncio.sleep(max(0,due-live.CLOCK()))
            await emit("input_end",name)
        else:
            await emit("preview",name)
            async with lock:
                await ws.send_bytes(pcm)
        await emit("idle")

    async def run(target):
        try:
            await target.run()
        except PermissionError:
            await emit("error","Session requires discovery and a fresh direct permit.")
        except Exception:
            await emit("error","Session stopped safely.")
        finally:
            await stop(player)
            await emit("ended",target.stats)

    async def stop(task):
        if task:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)

    try:
        await emit("init",dict(**live.status(),questions={k:v for k,v in live.FIXTURES.items() if k!="local"},
                               voices=live.CONFIG["voices"],workflow=live.ROUTE["workflow"]))
        while True:
            raw=await asyncio.wait_for(ws.receive_text(),600)
            if len(raw)>512:
                break
            msg=json.loads(raw)
            op=msg.get("op")
            if op=="key" and msg.get("free") is True:
                await emit("status",live.set_key(msg.pop("key","")))
                raw=""
            elif op=="start" and msg.get("voice") in live.CONFIG["voices"]:
                if runner and not runner.done():
                    continue
                profile=msg.get("profile","baseline")
                if profile not in live.PROFILES:
                    await emit("error","Unsupported instruction profile.")
                    continue
                await stop(player)
                tagged=msg.get("tagged") is True
                session=live.GeminiSession("direct",msg["voice"],emit,profile=profile)
                runner=asyncio.create_task(run(session))
            elif op=="stop":
                if session:
                    session.requested_stop=True
                await stop(player)
                await stop(runner)
                session=runner=player=None
                await emit("flush")
            elif op=="question" and msg.get("id") in live.SYNTHETIC and msg["id"]!="local":
                if player and not player.done():
                    await emit("error","Wait for the caller audio to finish.")
                    continue
                if runner and runner.done():
                    session=runner=None
                target=session
                player=asyncio.create_task(play(msg["id"],target))
            elif op=="status":
                await emit("status",live.status())
            else:
                break
    finally:
        await stop(player)
        await stop(runner)


@router.websocket("/voice-lab/stream")
async def stream(websocket:WebSocket):
    try:
        await authorize(websocket)
        await asyncio.wait_for(direct(websocket),1800)
    except Exception:
        # Never log an incoming message, URL token, submitted key or provider exception.
        pass
    finally:
        try:
            await websocket.close(code=1008)
        except RuntimeError:
            pass
