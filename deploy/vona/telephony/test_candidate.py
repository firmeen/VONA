"""Run in an isolated, networkless disposable copy of the lab image."""
import asyncio
import math
import os
import statistics
import struct
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    here=Path(__file__).resolve().parent
    assert here == Path("/candidate") and not Path("/run/vona-lab/usage.jsonl").exists()
    # Satisfy import-time URL validation only. This container has no network.
    os.environ.update(DATABASE_URL="postgresql+asyncpg://localhost/offline",
                      REDIS_URL="redis://localhost/0")
    sys.path.insert(0, "/app")
    # Exercise the built packages. Reject drift between host and image.
    from api.services.pipecat import voice_live as v
    from api.services.pipecat.voice_sip import ThaiLab
    from api.routes import voice_lab as routes
    for f in ("voice_live.py","voice_sip.py","voice_policy.py","hotel.json","fixtures.json","voice_routes.py","voice_lab.html"):
        target = (Path(routes.__file__) if f=="voice_routes.py" else
                  Path(routes.__file__).with_name(f) if f.endswith(".html") else Path(v.__file__).with_name(f))
        assert target.read_bytes() == (here/f).read_bytes(), f
    print("PASS image matches seven lab files")
    from pipecat.audio.utils import create_stream_resampler


    async def diagnostics():
        for src,dst in [(8000,16000),(24000,8000)]:
            converter=create_stream_resampler()
            chunk=struct.pack("<"+"h"*(src//50),*(round(6000*math.sin(i*2*math.pi*500/src)) for i in range(src//50)))
            result=bytearray()
            for _ in range(50):
                result.extend(await converter.resample(chunk,src,dst))
            wave=memoryview(result).cast("h")
            # Measure steady-state pitch away from the resampler's filter transient.
            middle=wave[dst//10:9*dst//10]
            cycles=sum(a<2000<=b for a,b in zip(middle,middle[1:]))
            onset=next(i for i,x in enumerate(wave) if abs(x)>1000)
            print("First active sample",onset,"steady Hz",cycles/.8)
            print("Resampler",src,dst,"samples",len(wave),"cycles",cycles,"peak",max(wave))
            assert len(wave)==dst and abs(cycles-400)<=1 and max(wave)<8000
        jitter=[]
        for _ in range(50):
            start=time.monotonic()
            await asyncio.sleep(.02)
            jitter.append((time.monotonic()-start)*1000-20)
        print("timer raw ms", [round(x,3) for x in jitter])
        print("20ms timer overshoot n min mean p50 p90 p95 p99 max",len(jitter),*[round(x,2) for x in
              [min(jitter),statistics.mean(jitter),statistics.median(jitter),sorted(jitter)[44],
               sorted(jitter)[47],max(jitter),max(jitter)]])
        from types import SimpleNamespace
        from unittest.mock import AsyncMock
        fake=SimpleNamespace(broadcast_interruption=AsyncMock(), websocket=SimpleNamespace(send_text=AsyncMock()),
                             queued_until=12, output_resampler=None)
        await ThaiLab.emit(fake,"flush",None)
        fake.broadcast_interruption.assert_awaited_once()
        fake.websocket.send_text.assert_awaited_once_with("FLUSH_MEDIA")
        assert not fake.queued_until and fake.output_resampler is not None
        print("PASS SIP flush dispatch mock")

        due=0
        old=0
        for _ in range(100):
            due=routes.next_deadline(due,due+.002,.020)
            old+=.022
        assert abs(due-2)<.001 and abs(old-2.2)<.001
        assert routes.next_deadline(0,.2,.02)>.2
        print("PASS simulated 100x20ms fixture + 2ms work each, old/new ms",round(old*1000),round(due*1000))
    asyncio.run(diagnostics())
    import unittest
    suite=unittest.TestSuite()
    for module in ("test_voice","test_governance"):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(module))
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
