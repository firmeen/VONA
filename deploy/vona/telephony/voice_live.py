"""Synthetic-only VONA Live lab. No key, audio or transcript on disk."""
import asyncio
import base64
import array
import json
import os
import secrets
import threading
import time
from dataclasses import asdict
from pathlib import Path

import aiohttp
import websockets
import websockets.exceptions

from api.services.pipecat import voice_policy as governance

BASE = Path(__file__).parent
CONFIG = json.loads((BASE/"hotel.json").read_text(encoding="utf-8"))
FIXTURES = json.loads((BASE/"fixtures.json").read_text(encoding="utf-8"))
ROOT = Path("/run/vona-lab")
HOST = "generativelanguage.googleapis.com"
MODEL = CONFIG["model"]
CANDIDATES = ("gemini-live-1", "gemini-4-live", "gemini-3.5-flash-lite")
POLICY, POLICY_ERROR = governance.load()
_LOCK = threading.RLock()
_ACTIVE_ID = _TASK = None
_HALTED = False
FX = 34.0
CLOCK = time.monotonic
SYNTHETIC = {k: tuple(base64.b64decode(x) for x in v)
             for k,v in json.loads((ROOT/"synthetic.json").read_text()).items()}
ROUTE = json.loads((ROOT/"voice.json").read_text())
LEDGER = ROOT/"usage.jsonl"
_KEY = None
_DISCOVERED = False
_ARMED = None
_BUSY = False


def active(pcm):
    return max(map(abs,array.array("h",pcm)),default=0)>180


PROFILES = ("baseline", "rhythm", "focus")
RHYTHM = (
    "คุยเหมือนกำลังฟังคนปลายสายอยู่ ตอบใจความสำคัญก่อน ใช้ถ้อยคำสั้นที่พูดได้ในหนึ่งลมหายใจ "
    "เว้นจังหวะตามความหมาย ไม่เว้นระหว่างคำที่ต้องฟังติดกัน เช่น จำนวนกับหน่วย "
    "เวลาแจ้งราคาหรือเวลา ให้ช้าลงนิดเดียวตรงตัวเลข แล้วกลับมาพูดตามปกติ "
    "พูดคำรับเมื่อช่วยให้คนฟังรู้ว่าเข้าใจ ไม่ขึ้นต้นหรือลงท้ายทุกประโยคแบบเดิม "
    "ถ้าอีกฝ่ายพูดค้าง ให้รอฟัง ถ้าแก้ข้อมูล ให้ตอบจากข้อมูลใหม่โดยไม่ย้อนพูดคำตอบเก่า "
    "ถ้าไม่ชัดให้ถามสั้น ๆ ทีละเรื่อง ไม่เดาและไม่ทำเหมือนกำลังดำเนินการให้"
)


def setup(voice, profile="baseline"):
    if profile not in PROFILES:
        raise ValueError("profile")
    if voice not in CONFIG["voices"]:
        raise ValueError("voice")
    prompt = "\n".join([CONFIG["persona"],"คำทักทาย: "+CONFIG["greeting"],
                        CONFIG["boundary"], json.dumps(CONFIG["facts"],ensure_ascii=False)])
    if profile in ("rhythm", "focus"):
        prompt += "\n" + RHYTHM
    if profile == "focus":
        # One experimental variable vs Rhythm: make only the changed slot salient.
        prompt += (
            "\nเมื่อผู้โทรแก้ข้อมูลกลางประโยค ให้ฟังจนจบแล้วใช้ค่าล่าสุด "
            "ยืนยันเฉพาะส่วนที่เปลี่ยนถ้าจำเป็น ไม่ทวนทั้งเรื่องหรือรับปากว่าจัดการแล้ว "
            "ถ้าผู้โทรแก้วัน เวลา หรือจำนวน ให้อ่านค่านั้นพร้อมหน่วยตามภาษาที่ผู้โทรใช้ "
            "ถ้ายังบอกไม่ครบ ให้ถามสั้น ๆ เฉพาะจุดที่ขาด"
        )
    return {"setup":{"model":"models/"+MODEL,
        "systemInstruction":{"parts":[{"text":prompt}]},
        "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{
            "voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice}}}},
        "realtimeInputConfig":{"activityHandling":"START_OF_ACTIVITY_INTERRUPTS"},
        "outputAudioTranscription":{}}}


def usage(raw):
    """One provider usage event. Report unknown splits rather than guessing."""
    counts = {}
    for name, prefix in [("prompt","in"),("response","out"),("cache","cache"),
                         ("toolUsePrompt","tool")]:
        for item in raw.get(name+"TokensDetails") or []:
            kind = str(item.get("modality","")).lower()
            if kind not in ("text","audio","video","image","document"):
                kind = "unknown"
            key = prefix + "_" + kind
            counts[key] = counts.get(key,0) + int(item.get("tokenCount",0))
    for field in ("promptTokenCount","responseTokenCount","thoughtsTokenCount",
                  "cachedContentTokenCount","toolUsePromptTokenCount","totalTokenCount"):
        if field in raw:
            counts[field] = int(raw[field])
    cost = None
    for field, prefix in (("promptTokenCount","in"),("responseTokenCount","out"),
                          ("cachedContentTokenCount","cache"),("toolUsePromptTokenCount","tool")):
        if field in counts:
            counts[prefix+"_unclassified"] = counts[field] - sum(
                value for k,value in counts.items() if k.startswith(prefix+"_"))
    valid_total = ("totalTokenCount" not in counts or counts["totalTokenCount"] ==
                   sum(counts.get(k,0) for k in ("promptTokenCount","responseTokenCount","thoughtsTokenCount")))
    if (valid_total and all(n>=0 for n in counts.values())
            and not any(n for k,n in counts.items() if k.endswith(("_unknown","_image","_video","_document","_unclassified")) or k.startswith("tool_"))
            and counts.get("promptTokenCount", -1) == counts.get("in_audio",0)+counts.get("in_text",0)
            and counts.get("responseTokenCount",-1) == counts.get("out_audio",0)+counts.get("out_text",0)
            and counts.get("cachedContentTokenCount",0) == counts.get("cache_audio",0)+counts.get("cache_text",0)
            and not counts.get("toolUsePromptTokenCount",0)
            and not (MODEL == "gemini-4-live" and counts.get("cachedContentTokenCount",0))):
        usd = (counts.get("in_text",0)*.75 + counts.get("in_audio",0)*3
               + (counts.get("out_text",0)+counts.get("thoughtsTokenCount",0))*4.5
               + counts.get("out_audio",0)*12
               - .95*(counts.get("cache_text",0)*.75 + counts.get("cache_audio",0)*3))/1e6
        if usd >= 0:
            cost = round(usd*FX,6)
    return dict(tokens=counts,estimated_thb=cost)


def history():
    data = LEDGER.read_text(encoding="ascii")
    if data and not data.endswith("\n"):
        raise ValueError("incomplete record")
    return [json.loads(row, object_pairs_hook=governance.unique) for row in data.splitlines() if row.strip()]


def record(event):
    with LEDGER.open("a",encoding="ascii") as out:
        out.write(json.dumps(event,allow_nan=False)+"\n")
        out.flush()
        os.fsync(out.fileno())


def status():
    with _LOCK:
        try:
            rows = history()
            s = governance.snapshot(rows, POLICY, _ACTIVE_ID)
            # This deployment already spent its original five reservations.
            if LEDGER == ROOT/"usage.jsonl" and (s["attempts"] < 5 or s["reserved_s"] < 450):
                s["reasons"].append("missing_baseline_history")
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
            s = dict(attempts=None, reserved_s=None, remaining_s=None, capacity=0,
                     connected_s=None, estimated_thb=None, warnings=[], active=int(_BUSY),
                     reasons=["invalid_ledger"])
        if POLICY_ERROR:
            s["reasons"].append(POLICY_ERROR)
        if _HALTED:
            s["reasons"].append("emergency_stop")
        ready = not s["reasons"] and bool(_KEY) and _DISCOVERED
        return dict(**s, model=MODEL, saved=bool(_KEY), discovered=_DISCOVERED,
                    policy=asdict(POLICY), busy=_BUSY, stopped=bool(s["reasons"]),
                    limit=POLICY.max_attempts, provider_quota=None, billing=None,
                    armed=_ARMED[0] if ready and _ARMED and _ARMED[1]>CLOCK() else None)


def emergency_stop():
    global _HALTED, _ARMED
    with _LOCK:
        _ARMED = None
        if not _HALTED:
            _HALTED = True
            if _TASK:
                _TASK.cancel()
            record(dict(kind="emergency", at=int(time.time())))
        return status()


def set_key(key):
    global _KEY, _DISCOVERED, _ARMED
    if _BUSY or (key is not None and (not isinstance(key,str) or not 20<=len(key)<=180
                                    or not key.isascii() or not all(c.isalnum() or c in "._-" for c in key))):
        return {"error":"invalid_key_or_busy"}
    _KEY, _DISCOVERED, _ARMED = key, False, None
    return status()


def reason(code):
    return {400:"request_or_key",401:"authentication",403:"permission",404:"unsupported_model",
            429:"quota",1008:"permission",1013:"quota"}.get(code,"provider_unavailable")


async def discover():
    global _DISCOVERED, _ARMED
    if not _KEY or _BUSY or status()["stopped"]:
        return {"error":"missing_key_busy_or_blocked"}
    _DISCOVERED=False
    _ARMED=None
    key=_KEY
    pages=set()
    found={}
    token=""
    try:
        async with asyncio.timeout(42), aiohttp.ClientSession(trust_env=False) as http:
            while token not in pages and len(pages)<30:
                pages.add(token)
                params={"pageSize":"50"}
                if token:
                    params["pageToken"]=token
                async with http.get("https://"+HOST+"/v1beta/models",params=params,
                                    headers={"x-goog-api-key":key},allow_redirects=False) as r:
                    if r.status!=200:
                        return {"error":reason(r.status),"http":r.status}
                    data=await r.json()
                for item in data.get("models",[]):
                    found[item["name"].removeprefix("models/")]=item.get("supportedGenerationMethods",[])
                token=data.get("nextPageToken")
                if not token:
                    break
        if token or key != _KEY:
            return {"error":"incomplete_discovery"}
        _DISCOVERED=supports_live(found)
        return {**status(),"pages":len(pages),"models":len(found),
                "methods":{m:found.get(m) for m in CANDIDATES}}
    except Exception:
        return {"error":"discovery_unavailable"}


def supports_live(found):
    # Require explicit discovery evidence even if a model is listed in public docs.
    methods = found.get(MODEL)
    return MODEL in CANDIDATES[:2] and isinstance(methods, list) and "bidiGenerateContent" in methods


def arm(path):
    global _ARMED
    with _LOCK:
        s = status()
        if (path not in ("sip","direct") or not _DISCOVERED or not _KEY
                or s["busy"] or s["armed"] or s["stopped"]):
            return {"error":"not_ready_or_limit"}
        _ARMED = (path, CLOCK()+180)
        return status()


def reserve(path):
    global _ARMED, _BUSY, _ACTIVE_ID
    with _LOCK:
        s = status()
        if path not in ("direct", "sip") or s["armed"] != path or _BUSY or s["stopped"]:
            raise PermissionError()
        _ARMED = None
        attempt = secrets.token_hex(6)
        record(dict(kind="reserve", id=attempt, path=path, at=int(time.time()), max_s=POLICY.session_s))
        _ACTIVE_ID = attempt
        _BUSY = True
        return attempt


async def race(*coroutines):
    tasks=[asyncio.create_task(c) for c in coroutines]
    try:
        done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            t.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)


class GeminiSession:
    """One turn-taking WSS session, one reader and a bounded audio sender."""
    def __init__(self,path,voice,emit,run=None,profile='baseline'):
        self.prior_cost=0
        self.profile=profile
        self.requested_stop=False
        self.emit=emit
        self.voice=voice
        self.path=path
        self.frames=asyncio.Queue(24)
        self.turn=0
        self.draining=False
        self.usage_seen=set()
        self.stats=dict(kind="end",profile=profile,turns=[],input_windows=[],discarded_samples=0,model=MODEL,voice=voice,path=path,run=run,usage=[],responses=[],interruptions=[],
                        sent_samples=0,generated_samples=0,tool_calls=0,error=None)
        self.started=None
        self.connected=None
        self.last_input=None
        self.last_output=None
        self.waiting=False

    def elapsed(self):
        return round((CLOCK()-self.started)*1000,1)

    async def input(self,pcm,active):
        if len(pcm)%2 or len(pcm)>6400:
            raise ValueError("format")
        window=None
        if self.frames.full():
            raise asyncio.QueueFull
        if active:
            windows=self.stats["input_windows"]
            now=self.elapsed()
            if not windows or now-windows[-1]["last_ms"]>300:
                windows.append({"first_ms":now})
            window=windows[-1]
            window["last_ms"]=now
            self.stats["active_input_samples"]=self.stats.get("active_input_samples",0)+len(pcm)//2
            self.last_input=CLOCK()
            self.waiting=True
        self.frames.put_nowait((pcm, self.elapsed(), window))
        self.stats["queue_peak_frames"]=max(self.stats.get("queue_peak_frames",0),self.frames.qsize())

    async def sender(self,ws):
        while True:
            pcm,queued,window=await self.frames.get()
            self.stats["max_queue_wait_ms"]=max(self.stats.get("max_queue_wait_ms",0),round(self.elapsed()-queued,1))
            self.stats.setdefault("first_input_ms",self.elapsed())
            await asyncio.wait_for(ws.send(json.dumps({"realtimeInput":{"audio":{
                "data":base64.b64encode(pcm).decode(),"mimeType":"audio/pcm;rate=16000"}}})),3)
            self.stats["sent_samples"]+=len(pcm)//2
            self.stats["last_input_sent_ms"]=self.elapsed()
            if window is not None:
                window["last_sent_ms"]=self.elapsed()
                self.stats["last_active_sent_ms"]=window["last_sent_ms"]

    async def receive(self,ws):
        async for msg in ws:
            receipt = self.elapsed()
            event=json.loads(msg)
            if "error" in event:
                self.stats["error"]=reason(event["error"].get("code"))
                return
            if "goAway" in event:
                self.stats["error"]="provider_ending"
                return
            if "toolCall" in event:
                self.stats["tool_calls"]+=1
                self.stats["error"]="tools_prohibited"
                return
            activity=(event.get("voiceActivity") or {}).get("type")
            if activity in ("ACTIVITY_START","ACTIVITY_END"):
                # Arrival on the server clock, not a provider-side clock offset.
                self.stats.setdefault("activity_events",[]).append(
                    {"type":activity,"received_ms":self.elapsed()})
            if event.get("usageMetadata"):
                row=usage(event["usageMetadata"])
                signature=(self.turn,tuple(sorted(row["tokens"].items())))
                if signature in self.usage_seen:
                    row.update(possible_duplicate=True,estimated_thb=None)
                self.usage_seen.add(signature)
                row.update(turn_index=self.turn,at_ms=self.elapsed())
                self.stats["usage"].append(row)
                if POLICY.cost_ceiling_thb is not None:
                    spent = governance.event_cost(self.stats["usage"])
                    if spent is None or self.prior_cost + spent >= POLICY.cost_ceiling_thb:
                        self.stats["error"]="cost_guard"
                        await self.emit("flush", None)
                        return
            sc=event.get("serverContent") or {}
            if not sc:
                continue
            turns=self.stats["turns"]
            if len(turns)==self.turn:
                turns.append({"generation":self.turn, "first_event_ms":receipt})
            turn=turns[-1]
            if sc.get("interrupted"):
                start=CLOCK()
                detected=self.elapsed()
                self.draining=True
                await self.emit("flush",None)
                self.stats["interruptions"].append({"detected_ms":detected,"at_ms":self.elapsed(),
                    "generation":self.turn,"flush_dispatch_ms":round((CLOCK()-start)*1000,2)})
                turn["interrupted"]=True
                self.waiting=True
            # BidiGenerateContent ends an interrupted generation with turnComplete.
            # Never enqueue its tail or treat it as the answer to the correction.
            for part in (sc.get("modelTurn") or {}).get("parts",[]):
                blob=part.get("inlineData")
                if not blob:
                    continue
                if blob.get("mimeType","").replace(" ","").lower() not in ("audio/pcm;rate=24000","audio/pcm"):
                    raise ValueError("format")
                decode_start=CLOCK()
                audio=base64.b64decode(blob["data"],validate=True)
                if not audio or len(audio)%2 or len(audio)>480000:
                    raise ValueError("format")
                if self.draining:
                    self.stats["discarded_samples"]+=len(audio)//2
                    continue
                if "first_pcm_ms" not in turn:
                    turn.update(first_audio_received_ms=receipt,
                                decode_ms=round(1000*(CLOCK()-decode_start),3),
                                last_active_sent_ms=self.stats.get("last_active_sent_ms"),
                                last_input_ms=self.stats["input_windows"][-1]["last_ms"]
                                if self.stats["input_windows"] else None)
                self.stats.setdefault("first_generated_ms",self.elapsed())
                turn.setdefault("first_pcm_ms",self.elapsed())
                turn["last_pcm_ms"]=self.elapsed()
                turn["samples"]=turn.get("samples",0)+len(audio)//2
                if self.waiting and self.last_input:
                    self.stats["responses"].append(dict(at_ms=self.elapsed(),turn_index=self.turn,
                        overlap=self.last_output is not None and "dispatched_ms" in turn,
                        from_last_active_input_ms=round((CLOCK()-self.last_input)*1000,1)))
                    self.waiting=False
                self.stats["generated_samples"]+=len(audio)//2
                await self.emit("pcm",audio)
                turn.setdefault("dispatched_ms",self.elapsed())
                self.last_output=CLOCK()
                self.stats.setdefault("first_dispatched_ms",self.elapsed())
            if not self.draining and sc.get("outputTranscription",{}).get("text"):
                await self.emit("caption",sc["outputTranscription"]["text"][:500])
            if sc.get("generationComplete"):
                turn["generation_complete_ms"]=self.elapsed()
            if sc.get("turnComplete"):
                self.stats["last_turn_complete_ms"]=self.elapsed()
                turn["complete_ms"]=self.elapsed()
                self.turn+=1
                if not self.draining:
                    await self.emit("turn",None)
                self.draining=False
        self.stats["error"]="provider_closed"

    async def run(self):
        global _BUSY, _ACTIVE_ID, _TASK
        payload=setup(self.voice,self.profile)
        self.prior_cost=status()["estimated_thb"] if POLICY.cost_ceiling_thb is not None else None
        self.stats["id"]=reserve(self.path)
        _TASK=asyncio.current_task()
        self.started=CLOCK()
        try:
            async with asyncio.timeout(POLICY.session_s-3), websockets.connect(
                "wss://"+HOST+"/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent",
                additional_headers={"x-goog-api-key":_KEY},open_timeout=10,close_timeout=1,
                proxy=None,max_queue=8,max_size=2**20,compression=None) as ws:
                self.connected=CLOCK()
                self.stats["connect_ms"]=self.elapsed()
                await ws.send(json.dumps(payload))
                response=json.loads(await asyncio.wait_for(ws.recv(),10))
                if "setupComplete" not in response:
                    self.stats["error"]=reason(response.get("error",{}).get("code"))
                    return
                self.stats["ready_ms"]=self.elapsed()
                await self.emit("ready",None)
                await ws.send(json.dumps({"realtimeInput":{"text":"เริ่มด้วยคำทักทายที่กำหนดเพียงครั้งเดียว"}}))
                await race(self.sender(ws),self.receive(ws))
        except asyncio.CancelledError:
            if _HALTED:
                self.stats["error"]="emergency_stop"
            if _HALTED or (not self.requested_stop and not self.stats["error"]):
                self.stats["outcome"]="cancelled"
            raise
        except TimeoutError:
            self.stats["error"]="timeout"
        except websockets.exceptions.ConnectionClosed as exc:
            self.stats["error"]=reason(exc.rcvd.code if exc.rcvd else 0)
        except websockets.exceptions.InvalidStatus as exc:
            self.stats["error"]=reason(exc.response.status_code)
        except (ValueError,KeyError):
            self.stats["error"]="unexpected_format"
        except Exception:
            self.stats["error"]="transport_failure"
        finally:
            self.stats["pending_input_frames"]=self.frames.qsize()
            if not self.stats["generated_samples"] and not self.stats["error"] and "outcome" not in self.stats:
                self.stats["error"]="empty_audio"
            self.stats["connected_s"]=round(CLOCK()-self.connected,3) if self.connected else 0
            self.stats["duration_s"]=round(CLOCK()-self.started,3)
            self.stats["generated_audio_s"]=round(self.stats["generated_samples"]/24000,3)
            self.stats["input_queue_capacity"]=self.frames.maxsize
            self.stats["active_input_s"]=round(self.stats.get("active_input_samples",0)/16000,3)
            self.stats["input_audio_s"]=round(self.stats["sent_samples"]/16000,3)
            self.stats.setdefault("outcome", "failed" if self.stats["error"] else "success")
            cancelled = {t["generation"] for t in self.stats["turns"] if t.get("interrupted")}
            self.stats["cancelled_turns"] = sorted(cancelled)
            self.stats["interrupted_turn_dispatched_samples"] = sum(
                t.get("samples", 0) for t in self.stats["turns"] if t.get("interrupted"))
            self.stats["estimated_thb"] = (governance.event_cost(self.stats["usage"])
                                           if self.stats["outcome"]=="success" else None)
            with _LOCK:
                try:
                    record(self.stats)
                finally:
                    _ACTIVE_ID = _TASK = None
                    _BUSY = False
