"""Pipecat adapter for the dedicated 2001 route only."""
import asyncio
import os
import time

from loguru import logger
from pipecat.audio import g711
from pipecat.audio.utils import create_stream_resampler
from pipecat.frames.frames import InputAudioRawFrame, OutputAudioRawFrame
from pipecat.processors.frame_processor import FrameProcessor

from api.services.pipecat import voice_live as live


class ThaiLab(FrameProcessor):
    def __init__(self, run_id, websocket):
        super().__init__()
        self.run_id = run_id
        self.websocket = websocket
        self.samples = self.output = self.peak = self.matched = self.rejected = 0
        self.live = live.status()["armed"]=="sip"
        self.session = live.GeminiSession("sip",live.CONFIG["voice"],self.emit,run_id) if self.live else None
        self.ready = self.played = False
        self.resampler = create_stream_resampler()
        self.output_resampler = create_stream_resampler()
        self.allowed = set()
        self.first_input = self.last_voice = None
        self.started = time.monotonic()
        self.queued_until = 0
        self.failed = asyncio.Event()
        for name,(_,wire) in live.SYNTHETIC.items():
            if name!="local":
                pcm = g711.ulaw_to_pcm(wire)
                self.allowed.update(pcm[i:i+320] for i in range(0,len(pcm),320))
        self.offline = g711.ulaw_to_pcm(live.SYNTHETIC["local"][1])

    async def emit(self,kind,data):
        if kind=="ready":
            self.ready=True
        if kind=="flush":
            await self.broadcast_interruption()
            await self.websocket.send_text("FLUSH_MEDIA")
            self.output_resampler=create_stream_resampler()
            self.queued_until=0
        if kind=="pcm":
            pcm=await self.output_resampler.resample(data,24000,8000)
            if pcm:
                now=time.monotonic()
                self.queued_until=max(now,self.queued_until)+len(pcm)/16000
                if self.queued_until-now>12:
                    raise BufferError()
                await self.push_frame(OutputAudioRawFrame(audio=pcm,sample_rate=8000,num_channels=1))
                self.output+=len(pcm)//2

    async def process_frame(self,frame,direction):
        await super().process_frame(frame,direction)
        if not isinstance(frame,InputAudioRawFrame):
            await self.push_frame(frame,direction)
            return
        if frame.sample_rate!=8000 or frame.num_channels!=1 or len(frame.audio)%320:
            self.failed.set()
            return
        for i in range(0,len(frame.audio),320):
            pcm=bytes(frame.audio[i:i+320])
            self.samples+=160
            peak=max(map(abs,memoryview(pcm).cast("h")))
            self.peak=max(self.peak,peak)
            if self.first_input is None:
                self.first_input=round(1000*(time.monotonic()-self.started))
            # Exact decoded-frame match. No microphone or unknown audio sent out.
            active=peak>180
            if active and pcm not in self.allowed:
                self.rejected+=1
                if self.rejected>4:
                    self.failed.set()
                continue
            if active:
                self.matched+=1
                self.last_voice=time.monotonic()
            if self.ready and self.session:
                try:
                    block=await self.resampler.resample(pcm if active else bytes(320),8000,16000)
                    if block:
                        await self.session.input(block,active)
                except asyncio.QueueFull:
                    self.session.stats["error"]="input_overflow"
                    self.failed.set()
                    return
            elif not self.live and not self.played and self.matched>=5:
                self.played=True
                await self.push_frame(OutputAudioRawFrame(audio=self.offline,sample_rate=8000,num_channels=1))
                self.output=len(self.offline)//2

    async def guard(self):
        await self.failed.wait()
        logger.warning("VONA_VOICE run={} input or queue rejected",self.run_id)

    async def supervise(self,worker):
        from api.services.pipecat.worker_runner import run_pipeline_worker

        async def provider():
            try:
                await self.session.run()
            except Exception:
                logger.warning("VONA_VOICE run={} provider stopped",self.run_id)
            finally:
                self.failed.set()

        async def monitor():
            await self.guard()
            await worker.cancel(reason="Voice lab session ended")

        tasks=[asyncio.create_task(monitor())]
        if self.session:
            tasks.append(asyncio.create_task(provider()))
        try:
            await asyncio.wait_for(run_pipeline_worker(worker),50)
            if self.session and not self.failed.is_set():
                self.session.requested_stop=True
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
