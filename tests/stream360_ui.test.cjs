const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');

function harness(){
  const elements=new Map();
  const get=id=>{if(!elements.has(id))elements.set(id,{textContent:'',disabled:false,hidden:false,value:''});return elements.get(id);};
  const requests=[];
  const state={state:'listening',port:36000,connected:false,video_frames:0,audio_packets:0,last_status:null,last_error:null,safe_to_unload:false,preparing_unload:false};
  const frame={sequence:1,jpeg:'/9g=',codec:'jpeg'};
  const context={
    $:get,connected:true,busy:false,document:{hidden:false,querySelector:()=>({click:()=>requests.push({action:'cold-power-dialog'})})},setInterval:()=>{},
    task:fn=>fn(),
    api:async(action,data)=>{requests.push({action,data});if(action==='stream360/frame')return frame;if(action==='stream360/audio')return {sequence:1,packets:[{rate:48000,bits:16,pcm:Buffer.from([0,64,0,192]).toString('base64')}]};if(action==='stream360/audio-enable'){state.audio_enabled=data.enabled;return state;}if(action==='stream360/start')return state;if(action==='stream360/prepare-unload')return {...state,state:'receiving',connected:true,preparing_unload:true};if(action==='stream360/stop')return {...state,state:'stopped',port:null};return state;}
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../dist/stream360.js'),'utf8'),context);
  return {get,requests,context,state,frame};
}

test('live viewer starts only a real receiver and renders connection counts',async()=>{
  const h=harness();h.get('stream360-ip').value='192.168.1.50';
  await h.get('stream360-start').onclick();
  assert.equal(h.requests[0].action,'stream360/start');
  assert.equal(h.requests[0].data.console_ip,'192.168.1.50');
  assert.match(h.get('stream360-state').textContent,/Listening/);
  h.state.state='receiving';h.state.connected=true;h.state.video_frames=12;h.state.audio_packets=2;
  await h.context.refreshStream360();
  assert.equal(h.get('stream360-counts').textContent,'12 video frames · 2 audio packets');
  assert.equal(h.get('stream360-stop').disabled,true);
  await h.get('stream360-prepare').onclick();
  assert.equal(h.requests.at(-1).action,'stream360/prepare-unload');
  assert.match(h.get('stream360-signal').textContent,/Do not unload/);
});

test('paired JPEG frame appears in browser preview only while viewer is active',async()=>{
  const h=harness();
  h.state.state='receiving';h.state.connected=true;h.state.video_codec='jpeg';h.state.browser_frame_available=true;
  await h.context.refreshStream360();
  await h.context.refreshStream360Frame();
  assert.equal(h.requests.at(-1).action,'stream360/frame');
  assert.equal(h.get('stream360-preview').src,'data:image/jpeg;base64,/9g=');
  assert.equal(h.get('stream360-preview').hidden,false);
  h.state.connected=false;h.state.state='listening';
  await h.context.refreshStream360();
  assert.equal(h.get('stream360-preview').hidden,true);
});

test('stopped receiver keeps unload hidden after an old safe signal',()=>{
  const h=harness();
  h.context.renderStream360({...h.state,state:'stopped',safe_to_unload:true});
  assert.equal(h.get('stream360-unload').hidden,true);
  assert.equal(h.get('stream360-unload').onclick,null);
  assert.equal(h.requests.some(request=>request.action==='plugins/unload'),false);
});

test('SAFE_TO_UNLOAD updates the signal and keeps unload hidden',()=>{
  const h=harness();
  h.context.renderStream360({...h.state,state:'listening',last_status:'SAFE_TO_UNLOAD',safe_to_unload:true,last_error:null,waiting_seconds:30});
  assert.equal(h.get('stream360-unload').hidden,true);
  assert.equal(h.get('stream360-unload').onclick,null);
  assert.equal(h.get('stream360-listening').hidden,true);
  assert.equal(h.get('stream360-error').textContent,'');
  assert.match(h.get('stream360-signal').textContent,/SAFE_TO_UNLOAD received/);
  assert.equal(h.requests.some(request=>request.action==='plugins/unload'),false);
});

test('uncertain unload keeps clear hidden and does not open cold power',()=>{
  const h=harness();
  h.context.renderStream360({...h.state,state:'listening',safe_to_unload:true,unload_uncertain:true});
  assert.equal(h.get('stream360-unload').hidden,true);
  assert.match(h.get('stream360-signal').textContent,/Do not retry/);
  assert.match(h.get('stream360-signal').textContent,/cold reboot/);
  assert.equal(h.get('stream360-clear').hidden,true);
  assert.equal(h.get('stream360-clear').onclick,null);
  assert.equal(h.requests.some(request=>request.action==='cold-power-dialog'),false);
  assert.equal(h.requests.some(request=>request.action==='plugins/unload'),false);
});

test('peer mismatch writes the error and does not unload',()=>{
  const h=harness();
  h.context.renderStream360({...h.state,last_error:'peer-mismatch',pc_lan_ips:['192.168.1.20']});
  assert.equal(h.get('stream360-error').textContent,'Console address does not match the expected IPv4. The receiver remains ready.');
  assert.equal(h.requests.some(request=>request.action==='plugins/unload'),false);
});

test('listening receiver explains a missing console connection after 20 seconds',()=>{
  const h=harness();
  h.context.renderStream360({...h.state,waiting_seconds:21});
  assert.match(h.get('stream360-error').textContent,/No console TCP connection after 21 seconds/);
  assert.match(h.get('stream360-error').textContent,/receiver remains ready/);
  h.context.renderStream360({...h.state,waiting_seconds:0});
  assert.equal(h.get('stream360-error').textContent,'');
});

test('browser audio is opt in and decodes signed little-endian stereo PCM',async()=>{
  const h=harness(),played=[];
  h.context.atob=s=>Buffer.from(s,'base64').toString('binary');
  h.context.window={AudioContext:class{
    currentTime=0;destination={};async resume(){}async close(){}
    createBuffer(_channels,frames){const data=[new Float32Array(frames),new Float32Array(frames)];return {data,getChannelData:i=>data[i]};}
    createBufferSource(){return {connect(){},start(){played.push(this.buffer.data);}};}
  }};
  h.state.state='receiving';h.state.connected=true;
  await h.get('stream360-audio').onclick();
  assert.equal(h.requests.at(-1).action,'stream360/audio-enable');
  assert.equal(h.requests.at(-1).data.enabled,true);
  await h.context.refreshStream360Audio();
  assert.equal(h.requests.at(-1).action,'stream360/audio');
  assert.equal(played[0][0][0],0.5);
  assert.equal(played[0][1][0],-0.5);
  await h.get('stream360-audio').onclick();
  assert.equal(h.requests.at(-1).data.enabled,false);
});
