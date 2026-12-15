const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const source=fs.readFileSync(__dirname+'/../dist/session.js','utf8');
function harness(connect,pairResponse={awaiting_console:true},hash='#pair='+'a'.repeat(40),phoneBrowser=false){
 const requests=[],targets=[],notices=[],timers=[],elements=new Map();let removed=false;
 const context=vm.createContext({token:'',browserPaired:false,connected:false,busy:false,consoleRecoveryHold:false,authEpoch:0,phoneBrowser,
  location:{hash,pathname:'/',search:''},history:{replaceState(){removed=true;}},
  $:id=>{if(!elements.has(id))elements.set(id,{value:'',required:true});return elements.get(id);},
  document:{addEventListener(){}},setInterval(){},setTimeout(fn){timers.push(fn);return timers.length;},clearTimeout(){},
  notice(message){notices.push(message);},showConnectionDiagnostic(){},status(){context.connected=true;},
  api:async(action,data)=>{requests.push(action);if(action==='connect')targets.push(data.target);if(action==='session/resume'&&!hash)throw Object.assign(Error('Unpaired'),{httpStatus:401});return action==='connect'?connect():action==='session/pair'?pairResponse:{awaiting_console:true};}
 });vm.runInContext(source,context);
 const settle=async()=>{for(let i=0;i<6;i++)await new Promise(r=>setImmediate(r));};
 return {context,requests,targets,notices,timers,settle,run:s=>vm.runInContext(s,context),removed:()=>removed};
}
test('startup removes fragment, pairs, connects and clears credential',async()=>{
 const h=harness(()=>({}));await h.settle();
 assert.deepEqual(h.requests,['session/pair','connect']);assert(h.removed());
 assert.equal(h.context.token,'');assert.equal(h.context.connected,true);
 assert.equal(h.context.browserPaired,true);
});
test('plain PC URL pairs locally and retries console connection without token',async()=>{
 const h=harness(()=>({}),{awaiting_console:true},'');await h.settle();
 assert.deepEqual(h.requests,['session/resume','session/local-pair','connect']);
 assert.equal(h.context.token,'');assert.equal(h.context.browserPaired,true);
 assert.equal(h.context.connected,true);
});
test('automatic connection ignores a stale or typed console target',async()=>{
 const h=harness(()=>({}));await h.settle();
 h.run("connected=false;awaitingConsole=true;$('target').value='OldConsole'");
 await h.run('autoConnectConsole()');
 assert.deepEqual(h.targets,['','']);
});
test('automatic connection reports only an accepted Xbox toast command',async()=>{
 const h=harness(()=>({connection_toast:'accepted'}));await h.settle();
 assert.match(h.notices.at(-1),/Xbox toast command accepted/);
});
test('plain phone URL never requests PC-local pairing',async()=>{
 const h=harness(()=>({}),{awaiting_console:true},'',true);await h.settle();
 assert.deepEqual(h.requests,['session/resume']);assert.equal(h.context.browserPaired,false);
});
test('missing console retains pairing, then connects',async()=>{
 let count=0;const h=harness(()=>{if(!count++)throw Object.assign(Error('absent'),{diagnostic:{code:'DEFAULT_CONSOLE_EMPTY'}});return {};});await h.settle();
 assert.equal(h.context.browserPaired,true);assert.equal(h.timers.length,1);
 await h.timers[0]();assert.equal(h.context.connected,true);
});
test('recovery hold is never retried or automatically confirmed',async()=>{
 const h=harness(()=>{throw Object.assign(Error('Recovery required'),{recoveryRequired:true,diagnostic:{code:'RECOVERY_REQUIRED'}});});await h.settle();
 assert.equal(h.timers.length,0);assert.equal(h.run('awaitingConsole'),false);assert.equal(h.context.browserPaired,true);
});
test('automatic connection has at most one outstanding request',async()=>{
 let finish;const h=harness(()=>new Promise(resolve=>finish=resolve));await h.settle();
 await h.run('autoConnectConsole()');assert.equal(h.requests.filter(x=>x==='connect').length,1);
 finish({});await h.settle();assert.equal(h.context.busy,false);
});
test('phone session retries a restarting bridge and resumes without another PIN',async()=>{
 const h=harness(()=>({}));await h.settle();let attempts=0;
 h.context.api=async action=>{
  if(action==='session/resume'&&attempts++===0)throw Object.assign(Error('Restarting'),{httpStatus:503});
  return {status:{drives:[]}};
 };
 h.run('connected=false;browserPaired=false');
 await h.run('resumeBrowserSession()');
 assert.equal(h.timers.length,1);
 assert.equal(h.context.connected,false);
 await h.timers[0]();
 assert.equal(h.context.connected,true);
 assert.equal(h.context.browserPaired,true);
 assert.equal(attempts,2);
});

