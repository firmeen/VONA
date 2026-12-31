"""Networkless policy, transport and accounting regressions for the built Voice Lab."""
import asyncio
import json
import secrets
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import AsyncMock, patch

from api.services.pipecat import voice_live as live
from api.services.pipecat import voice_policy as policy
from api.services.pipecat.voice_sip import ThaiLab
from api.routes import voice_lab as routes
from pipecat.audio import g711
from pipecat.frames.frames import InputAudioRawFrame
from pipecat.processors.frame_processor import FrameProcessor
from test_voice import Stream


def closed(key, seconds=90, **kwargs):
    return [{"kind":"reserve","path":"direct","max_s":seconds,"id":str(key)},
            dict(kind="end", path="direct", id=str(key), connected_s=3, usage=[], **kwargs)]


class Connection:
    def __init__(self):
        self.opened = asyncio.Event()
        self.closed = False

    async def __aenter__(self):
        self.opened.set()
        return self

    async def __aexit__(self, *args):
        self.closed = True

    async def send(self, data):
        pass

    async def recv(self):
        await asyncio.Event().wait()


class Controls(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        live.LEDGER = self.root/"usage"
        live.LEDGER.touch()
        live._ACTIVE_ID = live._TASK = None
        live._BUSY = live._HALTED = False
        live.POLICY = policy.Policy(live=True)
        live.POLICY_ERROR = None
        live.set_key(secrets.token_hex(24))
        live._DISCOVERED = True

    def test_schema(self):
        example = Path("/candidate").parent/"policy-example.json"
        data = asdict(policy.Policy())
        self.assertEqual(policy.load(example), (policy.Policy(), None))
        self.assertEqual(json.loads(example.read_text()), data)
        path = self.root/"policy.json"
        self.assertFalse(policy.load(path)[0].live)
        for invalid in ("{}", "null", "[", '{"live":false,"live":true}', *(
                json.dumps(dict(data, **bad)) for bad in [
                    dict(live="yes"),dict(session_s=91),dict(max_attempts=True),
                    dict(warning_pct=0),dict(max_reserved_s=-1),dict(concurrent=2),
                    dict(cost_ceiling_thb=float("nan")),dict(other=1)])):
            path.write_text(invalid)
            p, error = policy.load(path)
            self.assertEqual(error,"invalid_policy")
            self.assertFalse(p.live)
        path.write_text(json.dumps(dict(data,live=True,session_s=60,max_attempts=7,max_reserved_s=570)))
        self.assertEqual(policy.load(path)[0].session_s,60)

    def test_defaults_no_live(self):
        for p in (policy.Policy(), policy.Policy(live=True, concurrent=0),
                  policy.Policy(live=True,emergency_stop=True), policy.Policy(live=True,max_reserved_s=89)):
            live.POLICY=p
            self.assertIn("error", live.arm("direct"))
        self.assertEqual(live.history(),[])

    def test_prior_budget(self):
        rows=sum([closed(i) for i in range(5)],[])
        for row in rows:
            live.record(row)
        before=live.LEDGER.read_bytes()
        self.assertEqual(live.status()["capacity"],0)
        self.assertIn("error",live.arm("sip"))
        live.POLICY=replace(live.POLICY,session_s=60,max_reserved_s=570,max_attempts=8)
        s=live.status()
        self.assertEqual((s["reserved_s"],s["capacity"],s["remaining_s"]),(450,2,120))
        self.assertEqual(before,live.LEDGER.read_bytes())
        self.assertEqual(s["outcomes"]["legacy_closed"],5)
        self.assertIsNone(s["provider_quota"])

    def test_invalid_ledger(self):
        for rows in ([closed(1)[0]],closed(1)*2,closed(1)+[closed(1)[1]],[{"kind":"other"}]):
            live.LEDGER.write_text("\n".join(map(json.dumps,rows))+"\n")
            self.assertIn("error",live.arm("direct"))
        live.LEDGER.write_text("{")
        self.assertIn("invalid_ledger",live.status()["reasons"])

    def test_atomic(self):
        self.assertEqual(live.arm("direct")["armed"],"direct")
        def attempt(_):
            try:
                return live.reserve("direct")
            except PermissionError:
                return None
        with ThreadPoolExecutor(max_workers=6) as pool:
            wins=list(pool.map(attempt,range(24)))
        self.assertEqual(sum(bool(k) for k in wins),1)
        self.assertEqual(len(live.history()),1)
        self.assertEqual(live.status()["active"],1)

    def test_suspension(self):
        for error in ("quota","permission","billing","transport_failure"):
            rows=closed(1,error=error)
            s=policy.snapshot(rows,live.POLICY)
            self.assertTrue(s["reasons"])
            reviewed=replace(live.POLICY,acknowledged_holds=s["holds"])
            self.assertEqual(bool(policy.snapshot(rows,reviewed)["reasons"]),error!="transport_failure")

    def test_ceiling_and_duplicate(self):
        rows=closed(1)
        p=replace(live.POLICY,cost_ceiling_thb=1)
        self.assertIn("unknown_cost",policy.snapshot(rows,p)["reasons"])
        item=dict(tokens={"in_audio":3},turn_index=1,estimated_thb=1)
        rows[1]["usage"]=[item]
        self.assertIn("cost_ceiling",policy.snapshot(rows,p)["reasons"])
        rows[1]["usage"].append(item)
        self.assertIsNone(policy.snapshot(rows,p)["estimated_thb"])
        self.assertEqual(policy.event_cost([item,dict(item,turn_index=2)]),2)

    async def test_emergency(self):
        live.arm("direct")
        con=Connection()
        s=live.GeminiSession("direct","Aoede",AsyncMock())
        with patch.object(live.websockets,"connect",return_value=con):
            task=asyncio.create_task(s.run())
            await asyncio.wait_for(con.opened.wait(),2)
            live.emergency_stop()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(con.closed)
        self.assertFalse(live.status()["busy"])
        self.assertEqual(live.status()["outcomes"]["cancelled"],1)
        live._HALTED=False
        self.assertIn("review_holds",live.status()["reasons"])
        self.assertIn("error",live.arm("direct"))

    async def test_timeout(self):
        live.POLICY=replace(live.POLICY,session_s=10)
        live.arm("direct")
        con=Connection()
        s=live.GeminiSession("direct","Aoede",AsyncMock())
        with patch.object(live.websockets,"connect",return_value=con):
            await s.run()
        self.assertTrue(con.closed)
        self.assertEqual(s.stats["error"],"timeout")
        self.assertTrue(6.8<=s.stats["duration_s"]<10)
        self.assertEqual(live.status()["reserved_s"],10)
        self.assertEqual(live.status()["outcomes"]["failed"],1)
        self.assertIn("error",live.arm("sip"))

    async def test_generation_order(self):
        emit=AsyncMock()
        s=live.GeminiSession("direct","Aoede",emit)
        s.started=live.CLOCK()
        await s.input(bytes(640), True)
        audio={"serverContent":{"modelTurn":{"parts":[{"inlineData":{
            "mimeType":"audio/pcm","data":"AAABAA=="}}]}}}
        flush={"serverContent":{"interrupted":True}}
        end={"serverContent":{"turnComplete":True}}
        await s.receive(Stream(audio,flush,audio,flush,audio,end,audio,flush,audio,end,audio))
        self.assertEqual([c.args[0] for c in emit.await_args_list],["pcm","flush","flush","pcm","flush","pcm"])
        self.assertEqual(s.stats["discarded_samples"],6)
        for i,turn in enumerate(s.stats["turns"]):
            self.assertEqual(turn["generation"],i)
            self.assertLessEqual(turn["first_audio_received_ms"],turn["first_pcm_ms"])
            self.assertLessEqual(turn["first_pcm_ms"],turn["dispatched_ms"])
            self.assertGreaterEqual(turn["decode_ms"],0)

    def test_focus_delta(self):
        def prompt(profile):
            cfg=live.setup("Aoede",profile)
            return cfg["setup"].pop("systemInstruction")["parts"][0]["text"],cfg
        a,cfg=prompt("rhythm")
        b,candidate=prompt("focus")
        self.assertEqual(cfg,candidate)
        self.assertTrue(b.startswith(a+"\n"))
        self.assertIn("เฉพาะส่วนที่เปลี่ยน",b)

    async def test_private_sip_fixture(self):
        live.POLICY=policy.Policy()
        lab=ThaiLab(1,AsyncMock())
        wire=live.SYNTHETIC["time"][1]
        async def inject(pcm):
            frame=InputAudioRawFrame(audio=pcm,sample_rate=8000,num_channels=1)
            await lab.process_frame(frame,None)
        with patch.object(FrameProcessor,"process_frame",AsyncMock()), patch.object(lab,"push_frame",AsyncMock()):
            await inject(g711.ulaw_to_pcm(wire))
            self.assertTrue(lab.played)
            self.assertIsNone(lab.session)
            self.assertEqual(lab.push_frame.await_args.args[0].audio,lab.offline)
            # Synthetic noise over an approved fixture, never supplied to a provider.
            noisy = bytes(b ^ 31 for b in g711.ulaw_to_pcm(wire[:800]))
            await inject(noisy)
            self.assertTrue(lab.failed.is_set())
            self.assertEqual(lab.rejected,5)
            print("SIP fixture matched",lab.matched,"offline samples",lab.output)

    async def test_packet_tag_and_cleanup(self):
        # Run the actual Direct router with a scripted model and a local socket.
        received=[]
        controls=asyncio.Queue()
        await controls.put(dict(op="start",voice="Aoede",tagged=True))
        async def scripted(session):
            await session.emit("ready",None)
            await session.emit("pcm",b"ab")
            await session.emit("flush",None)
            session.turn=1
            await session.emit("pcm",b"cd")
            await asyncio.Event().wait()

        async def sent(buf):
            received.append(buf)
            if len(received)==2:
                await controls.put({"op":"stop"})
                await controls.put({"op":"invalid"})

        async def recv():
            return json.dumps(await controls.get())

        sock=AsyncMock()
        sock.receive_text.side_effect=recv
        sock.send_bytes.side_effect=sent
        with patch.object(live.GeminiSession,"run",scripted):
            await asyncio.wait_for(routes.direct(sock),2)
        self.assertEqual(received,[bytes(4)+b"ab",(1).to_bytes(4,"big")+b"cd"])
        self.assertIn("ended",[x.args[0]["kind"] for x in sock.send_json.await_args_list])

    async def test_guard_during_usage(self):
        live.POLICY=replace(live.POLICY,cost_ceiling_thb=0.001)
        s=live.GeminiSession("direct","Aoede",AsyncMock())
        s.started=live.CLOCK()
        await s.receive(Stream({"usageMetadata":{"totalTokenCount":10}}))
        self.assertEqual(s.stats["error"],"cost_guard")
        s.emit.assert_awaited_once_with("flush",None)

    async def test_middleware_offline(self):
        # Exercise the exact deployed function body without app startup or DB access.
        import ast
        from types import SimpleNamespace
        from fastapi.responses import JSONResponse
        from fastapi import Request
        tree=ast.parse(Path("/app/api/app.py").read_text())
        fn,=[node for node in ast.walk(tree) if isinstance(node,ast.AsyncFunctionDef)
             and node.name=="restrict_outbound"]
        fn.decorator_list=[]
        scope=dict(API_PREFIX="/api/v1",JSONResponse=JSONResponse,Request=Request)
        exec(compile(ast.Module(body=[fn],type_ignores=[]),"isolated_middleware","exec"),scope)
        next_handler=AsyncMock()
        for path in ("telephony/initiate-call","public/agent/test/unassigned","campaign/0/start",
                     "campaign/0/resume","campaign/0/redial","sms","messages","mcp"):
            req=SimpleNamespace(method="POST",url=SimpleNamespace(path="/api/v1/"+path))
            response=await scope["restrict_outbound"](req,next_handler)
            self.assertEqual(response.status_code,403)
        next_handler.assert_not_awaited()

    async def test_overflow(self):
        session=live.GeminiSession("direct","Aoede",AsyncMock())
        session.started=live.CLOCK()
        for _ in range(session.frames.maxsize):
            await session.input(bytes(640),False)
        with self.assertRaises(asyncio.QueueFull):
            await session.input(bytes(640),True)
        self.assertEqual(session.stats["input_windows"],[])

    async def test_sender_boundary(self):
        session=live.GeminiSession("direct","Aoede",AsyncMock())
        session.started=live.CLOCK()
        await session.input(bytes(640),True)
        await session.input(bytes(640),False)
        wire=AsyncMock()
        task=asyncio.create_task(session.sender(wire))
        try:
            async with asyncio.timeout(2):
                while session.stats["sent_samples"]<640:
                    await asyncio.sleep(.001)
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
        win=session.stats["input_windows"][0]
        self.assertLessEqual(win["last_ms"],win["last_sent_ms"])
        self.assertLessEqual(win["last_sent_ms"],session.stats["last_input_sent_ms"])

    async def test_private_command(self):
        from fastapi import HTTPException
        from types import SimpleNamespace
        with patch.object(routes,"check",AsyncMock()):
            for headers in ({},{"origin":"http://localhost:8000"}):
                with self.assertRaises(HTTPException):
                    await routes.command("emergency-stop",SimpleNamespace(headers=headers),None)
        self.assertFalse(live._HALTED)
        page=await routes.shell()
        self.assertIn("microphone=()",page.headers["Permissions-Policy"])
        self.assertNotIn(b"getUserMedia",page.body)

    async def test_no_live_on_exhaustion(self):
        for i in range(5):
            for row in closed(i):
                live.record(row)
        with patch.object(live.websockets,"connect") as connect:
            with self.assertRaises(PermissionError):
                await live.GeminiSession("sip","Aoede",AsyncMock()).run()
            connect.assert_not_called()
