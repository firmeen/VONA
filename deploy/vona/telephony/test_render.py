"""Render the Voice Lab player offline in headless Chrome. No real audio device or provider."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).parent
BROWSER = Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe"

HARNESS = """
const sent=[];
let receiver;
class AudioContext extends OfflineAudioContext {
  constructor(){super(1, 12000, 24000);receiver=this}
  resume(){return Promise.resolve()}
}
class WebSocket {
  constructor(){this.readyState=1;window.stub=this}
  send(msg){sent.push(msg)}
}
"""
RUN = """
(async()=>{
 const signal=(kind,value)=>stub.onmessage({data:JSON.stringify({kind,value})});
 const pcm=(id,value)=>{
   const block=new ArrayBuffer(964);
   new DataView(block).setUint32(0,id);
   new Int16Array(block,4).fill(value);
   stub.onmessage({data:block});
 };
 signal('init',{voices:['Aoede'],questions:{},armed:'direct',attempts:0,limit:5});
 // Inject a non-realtime context directly. Never request actual speaker playback.
 audio=new AudioContext(); live=ready=true;
 signal('ready');
 for(let i=0;i<10;i++)pcm(0,900);
 let cutoff;
 const handle=receiver.suspend(.080).then(async()=>{
   cutoff=Math.round(receiver.currentTime*24000);
   signal('flush',0);
   pcm(0,900);
   pcm(1,1800);
   pcm(0,900);
   await OfflineAudioContext.prototype.resume.call(receiver);
 });
 const buffer=await receiver.startRendering();
 await handle;
 const samples=Array.from(buffer.getChannelData(0),x=>Math.round(x*32768));
 const before=samples.slice(600,cutoff);
 const tail=samples.slice(cutoff);
 const out=[cutoff,before.filter(s=>s!==900).length,tail.filter(s=>s===900).length,
            tail.indexOf(1800),tail.filter(s=>s===1800).length,dropCount];
 document.body.textContent='RESULT='+out.join(',');
})().catch(err=>document.body.textContent='ERROR='+err.name);
"""
if __name__ == "__main__":
    browser = Path(sys.argv[1]) if len(sys.argv)>1 else BROWSER
    page=(ROOT/"voice_lab.html").read_text(encoding="utf8")
    page=page.replace("<script>", "<script>"+HARNESS).replace("</script>", RUN+"</script>")
    with tempfile.TemporaryDirectory() as tmp:
        html=Path(tmp)/"offline.html"
        html.write_text(page,encoding="utf8")
        result=subprocess.run([str(browser),"--headless","--no-first-run","--disable-background-networking",
            "--disable-sync","--host-resolver-rules=MAP * ~NOTFOUND","--no-default-browser-check",
            "--user-data-dir="+str(Path(tmp)/"profile"),"--dump-dom","--timeout=12000",
            "--virtual-time-budget=5000",html.as_uri()+"#offline"],capture_output=True,timeout=45)
        match=re.search(rb"<body[^>]*>RESULT=([0-9,-]+)",result.stdout)
        if not match:
            sys.exit("No offline render result, exit "+str(result.returncode))
        samples=[int(x) for x in match[1].split(b",")]
        print("sample cutoff, gaps, residual, corrected lead, corrected length, drops",samples)
        assert samples[0]>600 and samples[1:]==[0,0,600,480,2]
