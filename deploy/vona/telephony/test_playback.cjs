// Offline harness for the actual inline player. No network, sound or credentials.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(__dirname+'/voice_lab.html','utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const sources=[], sent=[], elements={};
let socket, context;
class AudioContext {
  constructor(){context=this;this.currentTime=0;this.state='running'}
  resume(){}
  createBuffer(_,samples,rate){
    return {duration:samples/rate,getChannelData:()=>new Float32Array(samples)};
  }
  createBufferSource(){
    return {connect(){},disconnect(){},start(at){this.at=at;sources.push(this)},stop(){this.stopped=true}};
  }
}
class WebSocket {
  constructor(){socket=this;this.readyState=1}
  send(s){sent.push(JSON.parse(s))}
}
const ctx={AudioContext,WebSocket,location:{hash:'#test'},history:{replaceState(){}},
  document:{getElementById:id=>elements[id]??={value:'',add(){},append(){}},createElement:()=>({}),querySelectorAll:()=>[]},
  performance:{now:()=>1000*(context?.currentTime||0)},Option:class{},console};
vm.runInNewContext(script,ctx);
const msg=(kind,value)=>socket.onmessage({data:JSON.stringify({kind,value})});
const frame=(gen=0)=>{
  const data=new ArrayBuffer(964);
  new DataView(data).setUint32(0,gen);
  new Int16Array(data,4).fill(900);
  socket.onmessage({data});
};
(async()=>{
  msg('init',{model:'gemini-4-live',voices:['Aoede'],questions:{time:'เวลา'},armed:'direct',
    attempts:0,limit:5,connected_s:0,saved:true,discovered:true});
  elements.voice.value='Aoede';
  if(elements.profile)elements.profile.value='baseline';
  await elements.start.onclick();msg('ready');
  for(const seconds of [0,.020,.050,.060]){
    context.currentTime=seconds;frame();
  }
  const gaps=sources.slice(1).map((s,i)=>Math.round(1000*(s.at-sources[i].at-.02)) || 0);
  // A packet with 1 ms remaining on the existing schedule must stay contiguous.
  context.currentTime=.104;frame();
  assert.ok(Math.abs(sources.at(-1).at-.105)<1e-8);
  const pre=sources.length;
  msg('flush',0);
  const cancelled=sources.every(s=>s.stopped);
  frame(0);
  assert.equal(sources.length,pre);
  frame(1);
  assert.equal(sources.length,pre+1);
  msg('flush',1);
  msg('flush',1);
  frame(1);frame(0);
  assert.equal(sources.length,pre+1);
  frame(2);frame(1);
  assert.equal(sources.length,pre+2);
  elements.end.onclick();
  const count=sources.length;
  frame();
  console.log({gaps,cancelled,scheduledAfterEnd:sources.length-count});
  assert.equal(pre,5);
  assert.deepEqual(gaps,[0,0,0]);
  assert.ok(cancelled);
  assert.equal(sources.length,count);
  assert.ok(sources.every(s=>s.stopped));
  assert.equal(sent.filter(m=>m.op==='start').length,1);
  assert.equal(sources[0].buffer.duration,.02);
  msg('ended',{usage:[],responses:[],interruptions:[]});
  msg('flush');
  msg('status',{model:'gemini-4-live',attempts:5,limit:5,connected_s:0});
  assert.equal(elements.start.disabled,true);
  msg('playing','time');
  msg('preview','time');
  frame();
  assert.equal(sources.length,count);
  assert.ok(!script.includes('getUserMedia'));
  assert.equal(elements.profile.disabled,false);
  msg('status',{policy:{concurrent:1,session_s:60,max_reserved_s:450},active:0,capacity:0,
    reasons:['live_disabled'],warnings:['seconds'],reserved_s:450,remaining_s:0,stopped:true});
  assert.match(elements.budget.textContent,/live_disabled/);
  assert.equal(elements.start.disabled,true);
  assert.equal(sent.find(m=>m.op==='start').tagged,true);
  socket.onclose();
  assert.ok(sources.every(s=>s.stopped));
  console.log('PASS offline Web Audio scheduling, stop, cancellation and cap');
})().catch(e=>{console.error(e);process.exitCode=1});
