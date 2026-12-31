"""Run in the deployed API container via stdin. Strictly offline fixtures."""
import asyncio
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from api.services.pipecat import voice_live as v


class Stream:
    def __init__(self, *events):
        self.events=iter(events)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return json.dumps(next(self.events))
        except StopIteration:
            raise StopAsyncIteration


class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        v.LEDGER=Path(folder.name)/"test"
        v.LEDGER.touch()
        v._BUSY=v._HALTED=False
        v._ACTIVE_ID=v._TASK=None
        v.POLICY=v.governance.Policy(live=True, suspend_on_error=False)
        v.POLICY_ERROR=None
        v.set_key(None)

    def test_safety(self):
        self.assertIn("error",v.arm("direct"))
        self.assertRaises(PermissionError,v.reserve,"sip")
        self.assertIn("error",v.set_key("invalid"))
        self.assertEqual(v.reason(429),"quota")
        self.assertEqual(v.reason(403),"permission")
        self.assertEqual(v.reason(401),"authentication")
        self.assertEqual(v.reason(404),"unsupported_model")

    def test_project_discovery(self):
        methods={"gemini-live-1":[], "gemini-4-live":["bidiGenerateContent"],
                 "gemini-3.5-flash-lite":["generateContent","countTokens"]}
        self.assertEqual(v.MODEL,"gemini-4-live")
        self.assertTrue(v.supports_live(methods))
        self.assertEqual(v.setup("Aoede")["setup"]["model"],"models/"+v.MODEL)
        for missing in ([],None,"bidiGenerateContent",["generateContent"]):
            self.assertFalse(v.supports_live({v.MODEL:missing}))
        self.assertFalse(v.supports_live({}))
        with patch.object(v,"MODEL","gemini-live-1"):
            self.assertFalse(v.supports_live(methods))

    def test_limits(self):
        key=secrets.token_hex(24)
        v.set_key(key)
        v._DISCOVERED=True
        for _ in range(5):
            v.arm("sip")
            self.assertRaises(PermissionError,v.reserve,"direct")
            key_id=v.reserve("sip")
            self.assertRaises(PermissionError,v.reserve,"sip")
            v.record(dict(kind="end",id=key_id,path="sip",connected_s=0,usage=[]))
            v._ACTIVE_ID=None
            v._BUSY=False
        self.assertEqual(v.status()["reserved_s"],450)
        self.assertIn("error",v.arm("sip"))
        self.assertNotIn(key,v.LEDGER.read_text())

    def test_usage(self):
        details=v.usage({"promptTokenCount":1000,"responseTokenCount":500,
            "promptTokensDetails":[{"modality":"AUDIO","tokenCount":1000}],
            "responseTokensDetails":[{"modality":"AUDIO","tokenCount":500}]})
        self.assertAlmostEqual(details["estimated_thb"],.306)
        self.assertIsNone(v.usage({"totalTokenCount":100})["estimated_thb"])
        self.assertNotIn("tools",v.setup("Aoede")["setup"])
        self.assertRaises(ValueError,v.setup,"unknown")

    async def test_interruption(self):
        emitted=[]
        async def emit(kind,data):
            emitted.append(kind)
        session=v.GeminiSession("direct","Aoede",emit)
        session.started=v.CLOCK()
        pcm={"inlineData":{"mimeType":"audio/pcm;rate=24000","data":"AAABAA=="}}
        turn={"serverContent":{"modelTurn":{"parts":[pcm]}}}
        interrupted={"serverContent":{"interrupted":True,"modelTurn":{"parts":[pcm]}}}
        await session.receive(Stream(turn,interrupted,turn,{"serverContent":{"turnComplete":True}},turn))
        self.assertEqual(session.stats["discarded_samples"],4)
        self.assertEqual(emitted,["pcm","flush","pcm"])
        self.assertEqual(len(session.stats["interruptions"]),1)
        self.assertEqual(session.stats["error"],"provider_closed")

    def test_profile(self):
        a=v.setup("Aoede")
        b=v.setup("Aoede","rhythm")
        def instructions(payload):
            return payload["setup"].pop("systemInstruction")["parts"][0]["text"]
        baseline=instructions(a)
        improved=instructions(b)
        self.assertEqual(a,b)
        self.assertEqual(improved,baseline+"\n"+v.RHYTHM)
        self.assertIn(v.CONFIG["boundary"],baseline)
        self.assertIn(v.CONFIG["greeting"],baseline)
        self.assertRaises(ValueError,v.setup,"Aoede","custom")
        self.assertEqual(set(v.SYNTHETIC),set(v.FIXTURES))
        self.assertEqual(len(v.FIXTURES),11)

    def test_split_modalities(self):
        u=v.usage({"promptTokenCount":10,"responseTokenCount":6,"totalTokenCount":16,
            "promptTokensDetails":[{"modality":"AUDIO","tokenCount":3},{"modality":"AUDIO","tokenCount":4},
                                   {"modality":"TEXT","tokenCount":3}],
            "responseTokensDetails":[{"modality":"TEXT","tokenCount":2},{"modality":"AUDIO","tokenCount":4}]})
        self.assertEqual(u["tokens"]["in_audio"],7)
        self.assertAlmostEqual(u["estimated_thb"],.0027285,places=5)
        unknown=v.usage({"promptTokenCount":20,"responseTokenCount":0,
                         "promptTokensDetails":[{"modality":"OTHER","tokenCount":2}]})
        self.assertEqual(unknown["tokens"]["in_unknown"],2)
        self.assertEqual(unknown["tokens"]["in_unclassified"],18)
        self.assertIsNone(unknown["estimated_thb"])
        self.assertIsNone(v.usage({"promptTokenCount":0,"responseTokenCount":0,"totalTokenCount":10})["estimated_thb"])

    async def test_overlap_and_duplicate(self):
        async def emit(*args): pass
        s=v.GeminiSession("direct","Aoede",emit)
        s.started=v.CLOCK()
        event={"usageMetadata":{"promptTokenCount":1,"responseTokenCount":1},
               "serverContent":{"modelTurn":{"parts":[{"inlineData":{
                   "mimeType":"audio/pcm","data":"AAABAA=="}}]}}}
        await s.receive(Stream({"voiceActivity":{"type":"ACTIVITY_START"}},event,
                               {"voiceActivity":{"type":"ACTIVITY_END"}}))
        self.assertEqual([e["type"] for e in s.stats["activity_events"]],["ACTIVITY_START","ACTIVITY_END"])
        await s.input(bytes(640),True)
        await s.receive(Stream(event))
        self.assertTrue(s.stats["usage"][1]["possible_duplicate"])
        self.assertTrue(s.stats["responses"][0]["overlap"])
        for _ in range(23):
            await s.input(bytes(640),False)
        with self.assertRaises(asyncio.QueueFull):
            await s.input(bytes(640),False)
        self.assertEqual(s.stats["queue_peak_frames"],24)

    async def test_failure_cleanup(self):
        async def emit(*args): pass
        for exception,label in [(TimeoutError(),"timeout"),(OSError(),"transport_failure")]:
            v.set_key(secrets.token_hex(24))
            v._DISCOVERED=True
            v.arm("direct")
            session=v.GeminiSession("direct","Aoede",emit)
            with patch.object(v.websockets,"connect",side_effect=exception) as connect:
                await session.run()
                connect.assert_called_once()
            self.assertEqual(session.stats["error"],label)
            self.assertFalse(v.status()["busy"])
            self.assertIsNone(v.status()["armed"])
        await session.receive(Stream({"error":{"code":429}}))
        self.assertEqual(session.stats["error"],"quota")

    async def test_pages(self):
        class Stub:
            def __init__(self,*a,**kw):
                self.status=200
            async def __aenter__(self):
                return self
            async def __aexit__(self,*args):
                pass
            def get(self,url,**kwargs):
                self.page=kwargs["params"].get("pageToken")
                return self
            async def json(self):
                if not self.page:
                    return {"models":[{"name":"models/fake"}],"nextPageToken":"2"}
                return {"models":[{"name":"models/"+v.MODEL,"supportedGenerationMethods":["bidiGenerateContent"]}]}
        v.set_key(secrets.token_hex(24))
        with patch.object(v.aiohttp,"ClientSession",Stub):
            data=await v.discover()
        self.assertEqual(data["pages"],2)
        self.assertTrue(data["discovered"])

    async def test_provider_guard(self):
        import os
        from api.services.telephony.failure_reporting import instrument_telephony_provider
        from types import SimpleNamespace
        with patch.dict(os.environ,VONA_INBOUND_ONLY="1"):
            p=instrument_telephony_provider(SimpleNamespace())
            for fn in (p.initiate_call,p.transfer_call,p.transfer_external_pbx_call):
                with self.assertRaises(PermissionError):
                    await fn()

    def test_formats(self):
        from pipecat.audio import g711
        for pcm,wire in v.SYNTHETIC.values():
            self.assertTrue(v.active(pcm))
            self.assertEqual(len(wire)%160,0)
            self.assertLess(abs(len(wire)-len(pcm)/4),161)
            self.assertEqual(len(g711.ulaw_to_pcm(wire)),2*len(wire))


if __name__=="__main__":
    unittest.main(verbosity=2)
