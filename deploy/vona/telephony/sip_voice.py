"""Run inside the disposable SIP client. Fixed synthetic caller only."""
import base64
import json
import select
import time

from client import Endpoint,check,pcm,read,reply,emit


def probe(live):
    with open("/run/synthetic.json") as f:
        wire=base64.b64decode(json.load(f)["time"][1])
    caller=Endpoint()
    try:
        setup=caller.request("2001")
        start=time.monotonic()
        # Give a live session time for its introduction.
        lead=400 if live else 100
        seq=got=voiced=gaps=clipped=0
        last_seq=last_active_tx=after_speech=None
        last_active_block=max(i for i in range(0,len(wire),160)
                              if max(abs(pcm(c)) for c in wire[i:i+160])>180)
        answered=None
        last_voice=None
        remote_end=False
        while time.monotonic()-start < (32 if live else 16):
            now=time.monotonic()
            if now>=start+seq*.02:
                i=(seq-lead)*160
                block=wire[i:i+160] if 0<=i<len(wire) else b"\xff"*160
                caller.transmit(seq,block)
                if i==last_active_block:
                    last_active_tx=time.monotonic()
                seq+=1
            while True:
                try:
                    pkt,addr=caller.rtp.recvfrom(4096)
                except BlockingIOError:
                    break
                check(addr==caller.peer and len(pkt)==172 and (pkt[1]&127)==0,"RTP format")
                got+=1
                rtp_seq=int.from_bytes(pkt[2:4],"big")
                if last_seq is not None and (rtp_seq-last_seq)%65536!=1:
                    gaps+=1
                last_seq=rtp_seq
                peak=max(abs(pcm(x)) for x in pkt[12:])
                if peak>=32000:
                    clipped+=1
                if seq>lead+(len(wire)//160 if live else 4) and peak>350:
                    voiced+=1
                    if answered is None:
                        received=time.monotonic()
                        answered=round((received-start)*1000)
                        if live and last_active_tx is not None:
                            after_speech=round((received-last_active_tx)*1000,1)
                    last_voice=now
            if select.select([caller.sip],[],[],0)[0]:
                line,h,_=read(caller.sip)
                if line.startswith(("BYE","OPTIONS")):
                    reply(caller.sip,h)
                if line.startswith("BYE"):
                    remote_end=True
                    break
            if voiced>=25 and last_voice and now-last_voice>.85:
                break
            time.sleep(.002)
        if not remote_end:
            caller.bye()
        emit("2001",setup_ms=setup,rx=got,active_packets=voiced,first_signal_after_setup_ms=answered,
             last_active_tx_to_rx_ms=after_speech,sequence_discontinuities=gaps,
             near_full_scale_packets=clipped,
             requested="provider" if live else "offline-announcement")
        check(voiced>=25,"No usable response. Check Voice.ps1 report and workflow metrics.")
    finally:
        caller.close()
