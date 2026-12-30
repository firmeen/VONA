"""Synthetic-only VONA Live lab. No key, audio or transcript on disk."""
import asyncio
import base64
import array
import json
import os
import secrets
import time
from pathlib import Path

import aiohttp
import websockets
import websockets.exceptions

BASE = Path(__file__).parent
CONFIG = json.loads((BASE/"hotel.json").read_text(encoding="utf-8"))
FIXTURES = json.loads((BASE/"fixtures.json").read_text(encoding="utf-8"))
ROOT = Path("/run/vona-lab")
HOST = "generativelanguage.googleapis.com"
MODEL = CONFIG["model"]
CANDIDATES = ("gemini-live-1", "gemini-4-live", "gemini-3.5-flash-lite")
CAP = 5
TIMEOUT = 90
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


PROFILES = ("baseline", "rhythm")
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
    if profile == "rhythm":
        prompt += "\n" + RHYTHM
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
    return [json.loads(row) for row in LEDGER.read_text().splitlines() if row.strip()]


def record(event):
    with LEDGER.open("a",encoding="ascii") as out:
        out.write(json.dumps(event,allow_nan=False)+"\n")
        out.flush()
        os.fsync(out.fileno())


def status():
    rows=history()
    attempts=[r for r in rows if r["kind"]=="reserve"]
    stopped=any(r.get("error") in ("quota","permission","billing") for r in rows)
    return dict(model=MODEL, saved=bool(_KEY), discovered=_DISCOVERED, busy=_BUSY,
                stopped=stopped, attempts=len(attempts),limit=CAP,
                reserved_s=len(attempts)*TIMEOUT, connected_s=round(sum(r.get("connected_s",0) for r in rows),2),
                armed=_ARMED[0] if _ARMED and _ARMED[1]>CLOCK() else None)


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
    if not _KEY or _BUSY:
        return {"error":"missing_key_or_busy"}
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
    s=status()
    if path not in ("sip","direct") or not _DISCOVERED or not _KEY or s["busy"] or s["stopped"] or s["attempts"]>=CAP:
        return {"error":"not_ready_or_limit"}
    _ARMED=(path,CLOCK()+180)
    return status()


def reserve(path):
    global _ARMED, _BUSY
    s=status()
    if s["armed"]!=path or _BUSY or not _KEY or not _DISCOVERED or s["stopped"] or s["attempts"]>=CAP:
        raise PermissionError()
    _ARMED=None
    attempt=secrets.token_hex(6)
    record(dict(kind="reserve",id=attempt,path=path,at=int(time.time()),max_s=TIMEOUT))
    _BUSY=True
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
        self.profile=profile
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
        if active:
            windows=self.stats["input_windows"]
            now=self.elapsed()
            if not windows or now-windows[-1]["last_ms"]>300:
                windows.append({"first_ms":now})
            windows[-1]["last_ms"]=now
            self.stats["active_input_samples"]=self.stats.get("active_input_samples",0)+len(pcm)//2
            self.last_input=CLOCK()
            self.waiting=True
        self.frames.put_nowait((pcm, self.elapsed(), active))
        self.stats["queue_peak_frames"]=max(self.stats.get("queue_peak_frames",0),self.frames.qsize())

    async def sender(self,ws):
        while True:
            pcm,queued,active=await self.frames.get()
            self.stats["max_queue_wait_ms"]=max(self.stats.get("max_queue_wait_ms",0),round(self.elapsed()-queued,1))
            self.stats.setdefault("first_input_ms",self.elapsed())
            await asyncio.wait_for(ws.send(json.dumps({"realtimeInput":{"audio":{
                "data":base64.b64encode(pcm).decode(),"mimeType":"audio/pcm;rate=16000"}}})),3)
            self.stats["sent_samples"]+=len(pcm)//2
            self.stats["last_input_sent_ms"]=self.elapsed()
            if active:
                self.stats["last_active_sent_ms"]=self.elapsed()

    async def receive(self,ws):
        async for msg in ws:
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
            sc=event.get("serverContent") or {}
            if not sc:
                continue
            turns=self.stats["turns"]
            if len(turns)==self.turn:
                turns.append({"first_event_ms":self.elapsed()})
            turn=turns[-1]
            if sc.get("interrupted"):
                start=CLOCK()
                detected=self.elapsed()
                self.draining=True
                await self.emit("flush",None)
                self.stats["interruptions"].append({"detected_ms":detected,"at_ms":self.elapsed(),
                    "flush_dispatch_ms":round((CLOCK()-start)*1000,2)})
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
                audio=base64.b64decode(blob["data"],validate=True)
                if not audio or len(audio)%2 or len(audio)>480000:
                    raise ValueError("format")
                if self.draining:
                    self.stats["discarded_samples"]+=len(audio)//2
                    continue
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
        global _BUSY
        payload=setup(self.voice,self.profile)
        self.stats["id"]=reserve(self.path)
        self.started=CLOCK()
        try:
            async with asyncio.timeout(TIMEOUT-3), websockets.connect(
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
            if not self.stats["generated_samples"] and not self.stats["error"]:
                self.stats["error"]="empty_audio"
            self.stats["connected_s"]=round(CLOCK()-self.connected,3) if self.connected else 0
            self.stats["duration_s"]=round(CLOCK()-self.started,3)
            self.stats["generated_audio_s"]=round(self.stats["generated_samples"]/24000,3)
            self.stats["input_queue_capacity"]=self.frames.maxsize
            self.stats["active_input_s"]=round(self.stats.get("active_input_samples",0)/16000,3)
            self.stats["input_audio_s"]=round(self.stats["sent_samples"]/16000,3)
            try:
                record(self.stats)
            finally:
                _BUSY=False
