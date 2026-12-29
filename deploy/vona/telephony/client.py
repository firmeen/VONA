"""VONA disposable local SIP/RTP test client. Only talks to the lab PBX."""
import concurrent.futures
import hashlib
import json
import math
import os
import re
import secrets
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

PBX = "10.254.75.2"
SIP = (PBX, 5060)
KEYS = json.loads(Path("/run/sip.json").read_text())
clock = time.monotonic
nonce = lambda: secrets.token_hex(8)
def check(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def emit(test, **fields):
    print(json.dumps(dict(test=test, **fields)), flush=True)


def digest(method, uri, user, password, challenge):
    # RFC 7616 challenge from the lab registrar. No stored SIP requests or logs.
    opts = dict(re.findall(r'(\w+)="?([^", ]+)', challenge))
    algo = opts.get("algorithm", "MD5")
    def h(value):
        return hashlib.new(algo.lower().replace("-", ""),value.encode()).hexdigest()
    realm, token = opts["realm"], opts["nonce"]
    c = nonce()
    a1, a2 = h(f"{user}:{realm}:{password}"), h(method+":"+uri)
    params = f'username="{user}",realm="{realm}",nonce="{token}",uri="{uri}",algorithm={algo}'
    if "opaque" in opts:
        params += ',opaque="'+opts["opaque"]+'"'
    extra = ""
    if "qop" in opts:
        params += ',qop=auth,nc=00000001,cnonce="'+c+'"'
        extra = "00000001:"+c+":auth:"
    return "Authorization: Digest "+params+',response="'+h(a1+":"+token+":"+extra+a2)+'"'


def packet(sock, rows, body=""):
    raw = "\r\n".join(rows+[f"Content-Length: {len(body)}", "", body])
    sock.sendto(raw.encode(), SIP)


def read(sock):
    raw, peer = sock.recvfrom(32768)
    check(peer == SIP, "wrong SIP peer")
    head, _, body = raw.decode().partition("\r\n\r\n")
    first, *rows = head.split("\r\n")
    return first, {k.lower():v.strip() for k,v in (l.split(":",1) for l in rows)}, body


def remote(body):
    media = re.search(r"m=audio (\d+) RTP/AVP (\d+)", body)
    check(media and ("c=IN IP4 "+PBX) in body, "invalid PBX SDP")
    port = int(media[1])
    check(12000 <= port <= 12039, "RTP outside approved range")
    return PBX,port


def reply(sock, headers, status="200 OK", body="", contact=""):
    rows = ["SIP/2.0 "+status]+[k+": "+headers[k.lower()] for k in ("Via","From","To","Call-ID","CSeq")]
    if contact:
        rows += ["Contact: "+contact]
    if body:
        rows += ["Content-Type: application/sdp"]
    packet(sock,rows,body)


def pcm(code, pt=0):
    if pt == 8:
        a = code ^ 85
        seg = (a >> 4) & 7
        v = ((a & 15)<<4) + 8
        if seg:
            v = (v+256) << (seg-1)
        return v if a & 128 else -v
    a = 255-code
    v = (((a & 15)*8+132) << ((a>>4)&7))-132
    return -v if a & 128 else v


def wave(pt, freq):
    table = [pcm(i,pt) for i in range(256)]
    return bytes(min(range(256),key=lambda c: abs(table[c]-x))
                 for x in (7200*math.sin(math.tau*freq*i/8000) for i in range(160)))


def tone_score(raw, pt, hz):
    sig = [pcm(b,pt) for b in raw]
    n = len(sig)
    energy = sum(x*x for x in sig)
    if not n or energy < n*400**2:
        return 0
    coef = 2*math.cos(math.tau*hz/8000)
    a=b=0
    for x in sig:
        a,b=x+coef*a-b,a
    return 2*(a*a+b*b-coef*a*b)/(n*energy)


class Endpoint:
    def __init__(self,user="1001",pt=0):
        self.user, self.pt = user, pt
        self.sip = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.sip.connect(SIP)
        self.sip.settimeout(8)
        self.ip,self.port = self.sip.getsockname()
        self.rtp = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.rtp.bind((self.ip,0))
        self.rtp.setblocking(False)
        self.contact = f"<sip:{user}@{self.ip}:{self.port}>"
        self.seq = 0
        self.regid=nonce()
        self.regtag=nonce()

    def sdp(self):
        payload = "PCMU" if self.pt==0 else "PCMA"
        return (f"v=0\r\no=lab 1 1 IN IP4 {self.ip}\r\ns=VONA\r\nc=IN IP4 {self.ip}\r\n"
                f"t=0 0\r\nm=audio {self.rtp.getsockname()[1]} RTP/AVP {self.pt}\r\n"
                f"a=rtpmap:{self.pt} {payload}/8000\r\na=ptime:20\r\na=sendrecv\r\n")

    def send(self,method,auth="",expiry=180):
        if method!="ACK":
            self.seq+=1
        if method!="ACK" or self.final:
            self.branch="z9hG4bK"+nonce()
        h=[method+" "+self.uri+" SIP/2.0",
           f"Via: SIP/2.0/UDP {self.ip}:{self.port};branch={self.branch};rport",
           "Max-Forwards: 5", "From: "+self.fr,"To: "+self.to,"Contact: "+self.contact,
           f"Call-ID: {self.cid}",f"CSeq: {self.seq} {method}"]
        if auth: h.append(auth)
        if method=="REGISTER": h.append("Expires: "+str(expiry))
        if method=="INVITE": h.append("Content-Type: application/sdp")
        packet(self.sip,h,self.sdp() if method=="INVITE" else "")

    def response(self,method):
        end=clock()+12
        while clock()<end:
            status,h,body=read(self.sip)
            if not status.startswith("SIP/2"):
                if status.startswith(("BYE","OPTIONS")): reply(self.sip,h)
                continue
            if h["call-id"]!=self.cid or h["cseq"]!=f"{self.seq} {method}": continue
            code=int(status.split()[1])
            if code<200: continue
            if method=="INVITE":
                self.final=code<300
                old=self.to
                self.to=h["to"]
                if self.final:
                    self.uri=re.search("<([^>]+)>",h["contact"])[1]
                self.send("ACK")
                if not self.final: self.to=old
            return code,h,body
        raise TimeoutError("SIP transaction timeout")

    def request(self,target=None,bad=False,expiry=180):
        if target:
            check(target in ("1002","6000","6001","2000","2001","9999","900000"),"off-plan call")
        method="INVITE" if target else "REGISTER"
        self.cid=nonce() if target else self.regid
        self.fr=f"<sip:{self.user}@{PBX}>;tag="+(nonce() if target else self.regtag)
        self.to=f"<sip:{target or self.user}@{PBX}>"
        self.uri="sip:"+(target+"@" if target else "")+PBX
        start=clock()
        self.send(method,expiry=expiry)
        code,h,body=self.response(method)
        check(code==401, f"{method}: expected auth challenge, got {code}")
        auth=digest(method,self.uri,self.user,nonce() if bad else KEYS[self.user],h["www-authenticate"])
        self.send(method,auth,expiry)
        code,h,body=self.response(method)
        ms=round((clock()-start)*1000,1)
        if bad:
            check(code in (401,403),"invalid registration accepted")
            emit("invalid-auth",status=code)
        elif target in ("9999","900000"):
            check(code in (403,404,484,603),f"unexpected dialplan status {code}")
            emit("no-route-"+target,status=code)
        elif target:
            check(code==200, f"{target} INVITE rejected {code}")
            self.peer=remote(body)
            check(f"RTP/AVP {self.pt}" in body, "codec mismatch")
            return ms
        else:
            check(code==200, f"REGISTER rejected {code}")
            emit("register" if expiry else "unregister",extension=self.user,ms=ms,status=code)

    def accept(self):
        while True:
            line,h,body=read(self.sip)
            if line.startswith("INVITE"): break
            if line.startswith("OPTIONS"): reply(self.sip,h)
        self.peer=remote(body)
        h["to"]+=";tag="+nonce()
        reply(self.sip,h,body=self.sdp(),contact=self.contact)
        check(read(self.sip)[0].startswith("ACK"), "no peer ACK")

    def close(self):
        self.sip.close()
        self.rtp.close()

    def bye(self):
        self.send("BYE")
        check(self.response("BYE")[0]==200,"BYE not accepted")

    def transmit(self,seq,tone):
        hdr=struct.pack("!BBHII",128,self.pt,seq,160*seq,self.port)
        self.rtp.sendto(hdr+tone,self.peer)

def media(caller, target, setup, peer=None, linger=False):
    pt=caller.pt
    endpoints=[caller]+([peer] if peer else [])
    expected={"2000":880,"6001":640}.get(target,440)
    probe=wave(pt,440)
    quiet=bytes([255 if pt==0 else 213])*160
    begin=clock()
    sent=None
    first=signal=None
    seq=good=rx=gaps=peer_good=samples=0
    sizes=set()
    last=None
    ended=False
    while clock()-begin < (8 if target=="2000" else 3.5):
        if clock() >= begin+seq*.02:
            if seq==8: sent=clock()
            for ep in endpoints: ep.transmit(seq,quiet if seq<8 else probe)
            seq+=1
        for ep in endpoints:
            while True:
                try: pkt,addr=ep.rtp.recvfrom(4096)
                except BlockingIOError: break
                check(addr==ep.peer,"RTP source mismatch")
                if len(pkt)<12 or (pkt[1]&127)!=pt: continue
                check(len(pkt)==172 or (target=="6001" and 12<len(pkt)<=332), f"RTP payload size {len(pkt)-12}")
                if ep!=caller:
                    peer_good+=tone_score(pkt[12:],pt,440)>.65
                    continue
                number=int.from_bytes(pkt[2:4],"big")
                if last is not None:
                    jump=(number-last)%65536
                    if 1<jump<1000: gaps+=jump-1
                last=number
                samples+=len(pkt)-12
                sizes.add(len(pkt)-12)
                rx+=1
                now=clock()
                if first is None: first=now
                if tone_score(pkt[12:],pt,expected)>.65:
                    good+=1
                    if signal is None: signal=now
        if good>=50 and (not peer or peer_good>=50) and target!="6001": break
        import select
        if select.select([caller.sip],[],[],0)[0]:
            line,h,_=read(caller.sip)
            if line.startswith(("BYE","OPTIONS")): reply(caller.sip,h)
            if line.startswith("BYE"):
                ended=True
                break
        time.sleep(.001)
    if not ended and not linger:
        if peer:
            with concurrent.futures.ThreadPoolExecutor(1) as pool:
                task=pool.submit(caller.bye)
                while True:
                    line,h,_=read(peer.sip)
                    if line.startswith("BYE"):
                        reply(peer.sip,h)
                        break
                task.result()
        else:
            caller.bye()
    emit(target,id=caller.cid,codec="PCMU" if not pt else "PCMA",setup_ms=setup,
         first_rtp_ms=round(1000*(first-begin),1) if first else None,
         signal_ms=round(1000*(signal-(begin if target=="6001" else sent)),1) if signal and sent else None,
         tx=seq,rx=rx,samples=samples,sizes=sorted(sizes),matched=good,hz=expected,peer_matched=peer_good,gaps=gaps,
         termination="abandoned" if linger else "remote" if ended else "local")
    check(good>=30 and (not peer or peer_good>=30),"one-way, missing or invalid audio")
    check(not ended or target=="6001","unexpected hangup")
    check(target!="6001" or (ended and abs(samples-12800)<=160),"incorrect playback duration")
    check(gaps==0,"missing RTP frames")


def call(target,pt=0,linger=False):
    caller=Endpoint(pt=pt)
    try:
        setup=caller.request(target)
        media(caller,target,setup,linger=linger)
    finally:
        caller.close()


def run(mode):
    if mode in ("thai-offline","thai-live"):
        from sip_voice import probe
        return probe(mode=="thai-live")
    if mode in ("test","auth","echo"):
        result=subprocess.run(["sipp",PBX+":5060","-sf","/lab/options.xml","-m","1","-timeout","7s","-nostdin"],cwd="/tmp",capture_output=True,timeout=10)
        check(result.returncode==0,"SIPp unauthenticated OPTIONS challenge failed")
        emit("SIPp-OPTIONS",status=401)
        a,b=Endpoint(),Endpoint("1002")
        a.request(bad=True)
        a.request()
        b.request()
        try:
            a.request("9999")
            a.request("900000")
            if mode=="auth": return
            with concurrent.futures.ThreadPoolExecutor(1) as pool:
                waiting=pool.submit(b.accept)
                setup=a.request("1002")
                waiting.result()
            media(a,"1002",setup,b)
        finally:
            a.request(expiry=0)
            b.request(expiry=0)
            a.close()
            b.close()
        call("6000")
        call("6000",8)
        call("6001")
    if mode=="playback":
        call("6001")
    if mode in ("test","vona","abandon"):
        call("2000",linger=mode=="abandon")
    if mode.startswith("bench"):
        width=int(mode[-1])
        check(width in (1,2,3),"maximum three lab calls")
        with concurrent.futures.ThreadPoolExecutor(width) as pool:
            for _ in range(2):
                list(pool.map(call, ["2000"]*width))
                time.sleep(1)
    if mode=="sample":
        for _ in range(20):
            call("2000")
            time.sleep(.45)
    if mode=="repeat":
        for _ in range(3): call("6000")


if __name__=="__main__":
    try:
        check(sys.argv[1] in {"thai-offline","thai-live","test","auth","echo","playback","vona","abandon","bench1","bench2","bench3","sample","repeat"},"invalid action")
        run(sys.argv[1])
    except Exception as e:
        print("FAILED",type(e).__name__, str(e) if isinstance(e,RuntimeError) else "check PBX health and timing")
        sys.exit(1)
