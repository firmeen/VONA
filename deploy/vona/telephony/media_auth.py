"""Run with stdin inside the API. No valid run or credential needed."""
import asyncio
import websockets


async def check():
    path = "ws://127.0.0.1:8000/api/v1/telephony/ws/ari?workflow_id=0&organization_id=0&workflow_run_id=0"
    async with websockets.connect(path, subprotocols=["media"], proxy=None) as ws:
        await asyncio.wait_for(ws.wait_closed(), timeout=8)
        if ws.close_code != 4401:
            raise SystemExit("FAILED unsigned media close code " + str(ws.close_code))
        print("PASSED unsigned media rejected 4401")


asyncio.run(check())
