"""Non-billable transport probes. No API keys, phone numbers, payloads or calls."""
import asyncio
import socket
import ssl
import sys
from importlib.metadata import version

import aiohttp
import httpx
import websockets

gateway = "10.254.73.2"
twilio = "api.twilio.com"
gemini = "generativelanguage.googleapis.com"
openai = "api.openai.com"
targets = {
    twilio: "/2010-04-01/Accounts.json",
    gemini: "/v1beta/models",
    openai: "/v1/models",
    "api.deepgram.com": "/v1/projects",
    "api.elevenlabs.io": "/v1/user",
    "api.anthropic.com": "/v1/models",
    "api.cartesia.ai": "/voices",
}
failed = []


async def check(label, fn):
    try:
        value = await asyncio.wait_for(fn(), 21)
        print(label, value)
    except Exception as exc:
        failed.append(label)
        print(label, "FAIL", type(exc).__name__, getattr(exc, "errno", ""))


async def probe(host, client):
    assert socket.gethostbyname(host) == gateway
    async with client.get("https://" + host + targets[host], allow_redirects=False) as response:
        assert 100 <= response.status <= 599
        return f"verified TLS + HTTP {response.status}"


async def httpx_test():
    async with httpx.AsyncClient(timeout=12) as client:
        r = await client.get("https://" + openai + "/v1/models")
        return f"HTTP {r.status_code}"


async def ws_test(url, client):
    try:
        async with client.ws_connect(url) as ws:
            await ws.close()
            return "WSS 101 upgrade"
    except aiohttp.WSServerHandshakeError as err:
        if "api.openai.com" in url:
            raise
        return f"TLS reached HTTP {err.status} (no upgrade)"


async def sdk_ws():
    try:
        async with websockets.connect("wss://" + gemini +
                "/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent",
                open_timeout=13, close_timeout=2):
            return "WSS 101 upgrade"
    except websockets.exceptions.InvalidStatus as err:
        raise RuntimeError("Gemini WSS upgrade failed") from err


async def denied(host, port, sni=None):
    try:
        # The SNI test uses a direct gateway address and still requires a valid certificate.
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port,
            **({"ssl": ssl.create_default_context(), "server_hostname": sni} if sni else {})), 6)
    except ssl.SSLCertVerificationError:
        raise
    except (OSError, asyncio.TimeoutError) as err:
        return f"blocked ({type(err).__name__})"
    writer.close()
    raise AssertionError("unexpected connection")


async def main():
    print("Client versions", *(f"{p}={version(p)}" for p in ("aiohttp", "httpx", "websockets")))
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=18)) as client:
        # aiohttp defaults to trust_env=False, just like the Twilio provider.
        await asyncio.gather(*(check(host, lambda host=host: probe(host, client)) for host in targets))
        await asyncio.gather(
            check("httpx", httpx_test), check("websockets Gemini", sdk_ws),
            check("aiohttp OpenAI", lambda: ws_test("wss://api.openai.com/v1/realtime", client)),
            check("aiohttp Deepgram", lambda: ws_test("wss://api.deepgram.com/v1/listen", client)),
            check("unapproved SNI", lambda: denied(gateway, 443, "example.com")),
            check("unapproved DNS", lambda: denied("example.com", 443)),
            check("plain HTTP", lambda: denied(gateway, 80)),
            check("direct IP", lambda: denied("1.1.1.1", 443)),
        )
    if failed:
        sys.exit(1)


asyncio.run(main())
