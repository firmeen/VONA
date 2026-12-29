"""Private calibration processor. Installed only in the VONA lab image."""
import asyncio
import json
import math
import os
import struct
import time
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import InputAudioRawFrame, OutputAudioRawFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.frame_processor import FrameProcessor

from api.db import db_client
from api.services.pipecat.audio_config import create_audio_config
from api.services.pipecat.worker_runner import run_pipeline_worker
from api.services.telephony import registry
from api.services.telephony import ws_auth

# A 100 ms phase-aligned mono waveform for responding to a non-silent input frame. Different from the
# injected 440 Hz probe so an echo cannot masquerade as a reply.
TONE = struct.pack("<800h", *(round(6100 * math.sin(2*math.pi*880*i/8000)) for i in range(800)))


class Calibration(FrameProcessor):
    def __init__(self, run_id):
        super().__init__()
        self.run_id = run_id
        self.samples = self.output = self.peak = 0
        self.started = time.monotonic()

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if not isinstance(frame, InputAudioRawFrame):
            await self.push_frame(frame, direction)
            return
        if frame.sample_rate != 8000 or frame.num_channels != 1:
            raise RuntimeError("Lab requires 8000 Hz mono PCM")
        count = len(frame.audio) // 2
        peak = max(map(abs, struct.unpack(f"<{count}h", frame.audio)), default=0)
        self.samples += count
        self.peak = max(peak, self.peak)
        if peak < 400:
            return
        if not self.output:
            logger.info("VONA_LAB run={} first_signal_ms={} frame_samples={}",
                        self.run_id, round((time.monotonic()-self.started)*1000), count)
        start = self.output % 800
        pcm = (TONE * ((start+count+799)//800))[start*2:(start+count)*2]
        await self.push_frame(OutputAudioRawFrame(audio=pcm, sample_rate=8000, num_channels=1))
        self.output += count


async def serve(websocket, run, workflow, config_id, kwargs):
    route = json.loads(Path(os.environ["VONA_LOCAL_ARI"]).read_text())
    context = run.initial_context or {}
    voice = os.getenv("VONA_VOICE_LAB") == "1" and context.get("called_number") == "2001"
    if voice:
        from api.services.pipecat.voice_live import ROUTE
        from api.services.pipecat.voice_sip import ThaiLab

        route = ROUTE
    if (config_id != route["config"] or workflow.organization_id != route["org"]
            or workflow.id != route["workflow"] or context.get("called_number") != ("2001" if voice else "2000")
            or context.get("direction") != "inbound"
            or not ws_auth.enforcement_enabled() or not ws_auth.token_configured()
            or websocket.client.host != "10.254.74.2"):
        await websocket.close(code=4403)
        raise PermissionError("Local ARI profile accepts only the protected lab route")
    audio = create_audio_config("ari")
    tone = ThaiLab(run.id, websocket) if voice else Calibration(run.id)
    ok = False
    try:
        transport = await registry.get("ari").transport_factory(
            websocket, run.id, audio, workflow.organization_id,
            telephony_configuration_id=config_id, **kwargs)
        worker = PipelineWorker(Pipeline([transport.input(), tone, transport.output()]),
            params=PipelineParams(audio_in_sample_rate=8000, audio_out_sample_rate=8000),
            enable_rtvi=False, enable_turn_tracking=False)

        @transport.event_handler("on_client_disconnected")
        async def disconnected(_transport, _client):
            await worker.cancel(reason="Local ARI peer disconnected")

        logger.info("VONA_LAB run={} workflow={} media_start channel={}",run.id,workflow.id,kwargs["channel_id"])
        if voice:
            await tone.supervise(worker)
        else:
            await asyncio.wait_for(run_pipeline_worker(worker), timeout=50)
        ok = tone.output > 0
    finally:
        metrics = dict(in_samples=tone.samples,out_samples=tone.output,peak=tone.peak,signal=ok)
        if voice:
            metrics.update(provider=tone.live, matched=tone.matched,rejected=tone.rejected,
                           first_input_ms=tone.first_input)
            logger.info("VONA_VOICE run={} live={} matched={} rejected={}",run.id,tone.live,tone.matched,tone.rejected)
        logger.info("VONA_LAB run={} media_end in={} out={} peak={}",run.id,tone.samples,tone.output,tone.peak)
        await db_client.update_workflow_run(run_id=run.id, state="completed", is_completed=True,
            gathered_context={"vona_lab":metrics},only_if_unfinished=True)
