'use strict';
// Dependency-free DOM harness: exercise the shipped app handlers, not a second
// implementation of candidate generation. Real browser/console QA is separate.
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const app=fs.readFileSync(path.join(__dirname,'../dist/app.js'),'utf8');
const html=fs.readFileSync(path.join(__dirname,'../dist/index.html'),'utf8');
const measured={file:'unknown.xex',inspection_id:'opaque-snapshot',plugin:false,verification:{status:'unknown',label:'No reviewed baseline',actual_sha256:'a'.repeat(64),actual_size:600,metadata:{title_id:'415608C3',media_id:'12345678',version:'00000001',base_version:'00000001'}}};
const candidate={id:'game-test',title:'Test game',provenance:'Synthetic bytes',filename:'unknown.xex',...measured.verification.metadata,sha256:'a'.repeat(64),size:600,state:'candidate',unmodified:false};

function harness(withCompanion=false,storage=new Map(),mobile=false){
  const elements=new Map(),requests=[],downloads=[],blobs=[];
  class Element{
    constructor(tag='div'){this.tag=tag;this.hidden=false;this.value='';this.textContent='';this.children=[];this.listeners={};this.dataset={};this.open=false;this.classList={add(){},remove(){},toggle(){}};}
    removeAttribute(name){delete this[name];}
    append(...nodes){this.children.push(...nodes);}
    get options(){return this.children;}
    setAttribute(key,value){this[key]=value;}
    querySelectorAll(selector){const found=[];for(const node of this.children){if(selector.startsWith('.')&&node.className?.split(' ').includes(selector.slice(1)))found.push(node);if(node.querySelectorAll)found.push(...node.querySelectorAll(selector));}return found;}
    querySelector(selector){if(selector==='[value="component"]')return this.children.find(node=>node.value==='component')||null;return this.querySelectorAll(selector)[0]||null;}
    prepend(...nodes){this.children.unshift(...nodes);}
    replaceChildren(...nodes){this.children=nodes;}
    addEventListener(event,fn){this.listeners[event]=fn;}
    emit(event){this.listeners[event]?.();}
    showModal(){this.open=true;}
    close(){this.open=false;this.emit('close');}
    reset(){for(const id of ['game-candidate-title','game-candidate-provenance'])get(id).value='';}
    focus(){this.focused=true;}
    select(){this.selectionStart=0;this.selectionEnd=this.value.length;}
    click(){if(this.tag==='a')downloads.push({href:this.href,name:this.download});else this.onclick?.();}
    remove(){}
  }
  const get=id=>{
    assert.ok(html.includes('id="'+id+'"'),'Missing HTML element '+id);
    if(!elements.has(id))elements.set(id,new Element());
    return elements.get(id);
  };
  const powerControls=['warm','cold','shutdown'].map(mode=>Object.assign(new Element('button'),{dataset:{consolePower:mode}}));
  get('plugin-route').append(Object.assign(new Element('option'),{value:'neighborhood'}),Object.assign(new Element('option'),{value:'component'}));
  powerControls.push(Object.assign(get('return-to-dash'),{id:'return-to-dash',dataset:{consolePower:'warm'}}));
  const context=vm.createContext({
    document:{getElementById:get,querySelectorAll:selector=>selector==='[data-console-power]'?powerControls:selector==='[data-launch-plugin-slot]'?get('launch-plugin-slots').children.map(row=>row.children[0].children[0]):[],querySelector:selector=>{const match=selector.match(/^\[data-launch-plugin-slot="([1-5])"\]$/);return match?get('launch-plugin-slots').children[Number(match[1])-1]?.children[0].children[0]:new Element();},addEventListener(){},createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text}),body:new Element('body')},
    window:{addEventListener(){},isSecureContext:false,confirm:()=>true},navigator:{userAgent:mobile?'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'},Blob,AbortSignal,Uint32Array,Uint8Array,DataView,btoa,atob,localStorage:{getItem:key=>storage.get(key)||null,setItem:(key,value)=>storage.set(key,value)},
    URL:{createObjectURL(blob){blobs.push(blob);return 'blob:synthetic';},revokeObjectURL(){}},
    setInterval(){},setTimeout(){},clearTimeout(){},
    fetch:async(url,options)=>{const request={action:url.slice(5),body:JSON.parse(options.body)};requests.push(request);return {ok:true,json:async()=>context.response(request)};},
    response:()=>({candidate}),measured,
  });
  vm.runInContext(app,context);
  if(withCompanion)vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/companion.js'),'utf8'),context);
  const run=code=>vm.runInContext(code,context);
  run('connected=true; resetGameCandidate();');get('game-preview-dialog').showModal();
  async function settle(){for(let i=0;i<20&&run('busy');i++)await new Promise(resolve=>setImmediate(resolve));assert.equal(run('busy'),false);}
  function submit(){get('game-candidate-form').onsubmit({preventDefault(){}});}
  function fill(){get('game-candidate-title').value=candidate.title;get('game-candidate-provenance').value=candidate.provenance;}
  return {get,run,context,requests,downloads,blobs,powerControls,submit,fill,settle};
}

test('unknown-file form requires user fields and sends only snapshot ID/title/provenance',async()=>{
  const h=harness();h.run('offerGameCandidate(measured)');
  assert.equal(h.get('game-candidate-title').value,'');
  assert.equal(h.get('game-candidate-form').hidden,false);
  h.submit();await h.settle();assert.deepEqual(h.requests,[]);
  h.fill();h.submit();await h.settle();
  assert.deepEqual(h.requests,[{action:'games/propose',body:{inspection_id:'opaque-snapshot',title:'Test game',provenance:'Synthetic bytes'}}]);
  assert.deepEqual(JSON.parse(h.get('game-candidate-json').value),candidate);
  assert.match(h.get('game-candidate-message').textContent,/Untrusted candidate/);
  assert.equal(h.context.measured.verification.status,'unknown');
});

test('copy/download preserve candidate JSON and clipboard failure selects manual fallback',async()=>{
  const h=harness();h.run('offerGameCandidate(measured)');h.fill();h.submit();await h.settle();
  let copied;h.context.navigator.clipboard={writeText:async text=>{copied=text;}};
  await h.get('game-candidate-copy').onclick();assert.equal(copied,h.get('game-candidate-json').value);
  h.get('game-candidate-download').onclick();
  assert.equal(h.downloads[0].name,'game-test.candidate.json');
  assert.equal(await h.blobs[0].text(),copied);
  delete h.context.navigator.clipboard;
  await h.get('game-candidate-copy').onclick();
  assert.equal(h.get('game-candidate-json').selectionEnd,copied.length);
  assert.match(h.get('game-candidate-message').textContent,/Copy the selected JSON manually/);
  assert.equal(h.requests.length,1);
});

test('ineligible inspections cannot submit candidates',async()=>{
  const h=harness();h.run('offerGameCandidate({candidate_unavailable:"Missing metadata"})');
  assert.equal(h.get('game-candidate-form').hidden,true);
  assert.equal(h.get('game-candidate-help').textContent,'Missing metadata');
  h.fill();h.submit();await h.settle();assert.deepEqual(h.requests,[]);
});

test('production assets contain no simulated console mode or mock extensions',()=>{
  assert.doesNotMatch(app,/\bdemo\b|demoFiles|demoGames|Simulate launch|Sample sensor/i);
  assert.doesNotMatch(html,/id="demo"|game-capabilities|explore demo/i);
});

test('Live game editing checks COD4 without offering a write or retaining stale module proof',async()=>{
  const h=harness();
  assert.match(html,/data-view="live-editing"/);
  assert.equal(h.run("titles['live-editing'][1]"),'See checks available for the running game.');
  assert.match(html,/id="live-editing-panel" class="panel" hidden/);
  h.run("connected=true;liveEditingOnStatus({current_title:{title_id:'415607E6',executable:'Usb0:\\\\Games\\\\COD4\\\\default.xex'}})");
  assert.equal(h.get('live-editing-panel').hidden,false);
  assert.equal(h.get('live-editing-check').disabled,false);
  let release;
  h.context.response=()=>new Promise(resolve=>{release=resolve;});
  const pending=h.run('refreshLiveEditing()');
  await new Promise(resolve=>setImmediate(resolve));
  h.run("liveEditingOnStatus({current_title:{title_id:'415607E6',executable:'Usb0:\\\\Games\\\\COD4\\\\default.xex'}})");
  release({state:'ready',title_id:'415607E6',executable:'Usb0:\\Games\\COD4\\default.xex',module:{name:'default.xex',base:'0x82000000',size:4096}});
  await pending;
  assert.deepEqual(h.requests.map(request=>request.action),['rte/status']);
  assert.equal(h.get('live-editing-module').textContent,'default.xex');
  assert.match(h.get('live-editing-status').textContent,/active title update and edit addresses remain unverified/);
  assert.equal(h.get('live-editing-build').disabled,false);
  assert.equal(h.get('live-editing-build-result').textContent,'Ready to measure the on-disk XEX.');
  h.context.response=()=>({title_id:'415607E6',process_path:'Usb0:\\Games\\COD4\\default.xex',scope:'on-disk-xex-only',
    file:{path:'Usb0:\\Games\\COD4\\default.xex',sha256:'a'.repeat(64),size:1234,media_id:'12345678',version:'00010000',base_version:'00000000'}});
  h.get('live-editing-build').onclick();await h.settle();
  assert.deepEqual(h.requests.map(request=>request.action),['rte/status','rte/build']);
  assert.match(h.get('live-editing-build-result').textContent,/On-disk file only; loaded code and active title update are unverified/);
  h.run("liveEditingOnStatus({current_title:{title_id:'FFFE07D1',executable:'dash.xex'}})");
  assert.equal(h.get('live-editing-empty').hidden,false);
  assert.equal(h.get('live-editing-empty-title').textContent,'No games are running');
  assert.equal(h.get('live-editing-panel').hidden,true);
  assert.equal(h.get('live-editing-check').disabled,true);
  assert.equal(h.get('live-editing-build').disabled,true);
  assert.doesNotMatch(h.get('live-editing-build-result').textContent,/SHA-256/);
  assert.equal(h.get('live-editing-module').textContent,'Not checked');
  h.run("liveEditingReset('Console connection unavailable.')");
  assert.equal(h.get('live-editing-title-id').textContent,'Title ID unavailable');
  h.get('live-editing-screenshot').onclick();await h.settle();
  assert.equal(h.get('console-screen-panel').open,true);
  assert.equal(h.get('page-title').children[0].textContent,'Console');
});

test('title-update inspection allows the bounded Neighborhood transfer to finish',async()=>{
  const h=harness();const waits=[];
  h.context.AbortSignal={timeout:ms=>{waits.push(ms);return undefined;}};
  await h.run('api("games/title-update",{game_path:"HDD:\\\\Games\\\\Example\\\\default.xex",path:"HDD:\\\\Content\\\\TU"})');
  await h.run('api("games/addons",{path:"HDD:\\\\Games\\\\Example\\\\default.xex"})');
  assert.deepEqual(waits,[300000,45000]);
});

test('new inspection, edited fields, close and reconnect clear stale export state',async()=>{
  const h=harness();
  const generate=async()=>{h.run('offerGameCandidate(measured)');h.fill();h.submit();await h.settle();};
  await generate();h.get('game-candidate-title').emit('input');
  assert.equal(h.get('game-candidate-output').hidden,true);assert.equal(h.get('game-candidate-json').value,'');
  await generate();h.run('resetGameCandidate("Reading another file…")');
  assert.equal(h.get('game-candidate-title').value,'');assert.equal(h.get('game-candidate-output').hidden,true);
  await generate();h.run('resetGames()');
  assert.equal(h.get('game-candidate-json').value,'');assert.equal(h.get('game-candidate-form').hidden,true);
  assert.equal(h.run('candidateInspection'),null);
});

test('late proposal response after dismissal cannot restore an export',async()=>{
  const h=harness();let resolve;
  h.context.response=()=>new Promise(r=>resolve=r);
  h.run('offerGameCandidate(measured)');h.fill();h.submit();
  await new Promise(r=>setImmediate(r));
  h.get('game-preview-dialog').close();resolve({candidate});await h.settle();
  assert.equal(h.get('game-candidate-output').hidden,true);
  assert.equal(h.get('game-candidate-json').value,'');assert.equal(h.run('candidateExport'),null);
});

test('late inspection after preview closes does not offer a candidate',async()=>{
  const h=harness();let resolve;
  h.context.response=({action})=>action==='browse'?{files:[{name:'unknown.xex',directory:false}]}:new Promise(r=>resolve=r);
  const preview=h.run('previewGame({id:1,name:"Test",folder:"Test:\\\\",executable:"unknown.xex"})');
  await new Promise(r=>setImmediate(r));h.get('game-preview-dialog').close();resolve(measured);await preview;
  assert.equal(h.get('game-candidate-form').hidden,true);
  assert.equal(h.get('game-candidate-file').textContent,'');
});

test('connection failure opens a diagnostic popup with copy fallback and suppresses repeated polling errors',async()=>{
  const h=harness();h.context.fetch=async()=>({ok:false,status:502,json:async()=>({error:'COM activation failed',diagnostic:{code:'XDEVKIT_COM_FAILED',stage:'com',architecture:'x86',title:'XDevkit could not be loaded',reason:'COM activation failed',hint:'Check COM registration.'}})});
  h.run("token='DO-NOT-COPY'; task(()=>api('connect')); ");await h.settle();
  assert.equal(h.get('connection-error-dialog').open,true);
  assert.equal(h.get('connection-error-code').textContent,'XDEVKIT_COM_FAILED');
  assert.equal(h.get('connection-error-technical').open,false);
  assert.match(h.get('connection-error-report').value,/XDEVKIT_COM_FAILED/);
  assert.doesNotMatch(h.get('connection-error-report').value,/DO-NOT-COPY/);
  await h.get('connection-error-copy').onclick();
  assert.equal(h.get('connection-error-report').selectionEnd,h.get('connection-error-report').value.length);
  h.get('connection-error-dialog').close();
  h.run("task(()=>api('status'))");await h.settle();
  assert.equal(h.get('connection-error-dialog').open,false);
  h.run("lastConnectionDiagnostic='';task(()=>api('connect'))");await h.settle();
  assert.equal(h.get('connection-error-dialog').open,true);
});

test('status timeout offers one guarded warm reboot before cold recovery',async()=>{
  const h=harness();let calls=0;
  h.context.fetch=async(url,options)=>{
    const request={action:url.slice(5),body:JSON.parse(options.body)};h.requests.push(request);
    if(request.action==='status'&&calls++===0)return {ok:false,status:504,json:async()=>({error:'Timed out',recovery_required:true,warm_reboot_available:true,diagnostic:{code:'ADAPTER_TIMEOUT',support_code:'NB-A01',title:'Neighborhood request timed out',reason:'Timed out',hint:'Try warm reboot.'}})};
    return {ok:true,json:async()=>({accepted:true,mode:'warm'})};
  };
  h.run('connected=true;sessionActive=true;task(()=>api(\'status\'))');await h.settle();
  assert.equal(h.get('connection-error-warm').hidden,false);
  h.get('connection-error-warm').onclick();await h.settle();
  assert.deepEqual(h.requests,[{action:'status',body:{}},{action:'console/power',body:{mode:'warm',confirmed:true}}]);
  assert.equal(h.run('connected'),false);
  assert.match(h.get('notice').textContent,/warm reboot command accepted/i);
});

test('pairing and browser network failures show distinct actionable reasons',async()=>{
  const h=harness();h.context.fetch=async()=>({ok:false,status:401,json:async()=>({error:'Incorrect token'})});
  h.run("task(()=>api('connect'))");await h.settle();assert.match(h.get('connection-error-report').value,/PAIRING_REJECTED/);
  h.context.fetch=async()=>{throw new TypeError('Failed to fetch');};
  h.run("task(()=>api('connect'))");await h.settle();assert.match(h.get('connection-error-report').value,/BRIDGE_UNREACHABLE/);
});

test('telemetry details show field-specific reasons and never raw adapter text',()=>{
  const h=harness();
  h.run("renderTelemetryDetails({motherboard:'Trinity',telemetry_fields:{cpu:{source:'jrpc',state:'INVALID_RESPONSE',raw:'private'},kernel:{source:'jrpc',state:'OK'},gpu:{source:'secret',state:'secret'}}})");
  assert.equal(h.get('metric-motherboard').textContent,'Trinity');
  const text=h.get('telemetry-details').children[0].children.map(x=>x.textContent).join(' ');
  assert.match(text,/JRPC · Reply format was not recognized/);
  assert.match(text,/Kernel build JRPC · Read successfully/);
  assert.doesNotMatch(text,/private|secret/);
  h.run('renderTelemetryDetails({})');
  assert.equal(h.get('metric-motherboard').textContent,'Unavailable');
});

test('JRPC2 and XRPC compatibility explanations follow observed capability',()=>{
  const h=harness();
  assert.match(h.run("telemetryCompatibility({plugin_support:{observed:['xrpc.xex'],jrpc:'rejected'}})"),/XRPC does not implement this consolefeatures/);
  assert.match(h.run("telemetryCompatibility({plugin_support:{observed:['xrpc.xex','jrpc2.xex'],jrpc:'responding'}})"),/telemetry is responding/);
  assert.match(h.run("telemetryCompatibility({plugin_support:{observed:['jrpc2.xex'],jrpc:'rejected'}})"),/visible in loaded modules/);
  assert.match(h.run("telemetryCompatibility({telemetry_fields:{cpu:{state:'COM_BINDING_FAILED'}}})"),/Windows could not bind/);
  h.run("renderTelemetryDetails({plugin_support:{observed:['xrpc.xex'],jrpc:'rejected'},telemetry_fields:{cpu:{source:'jrpc',state:'COMMAND_REJECTED',raw:'private'}}})");
  h.get('telemetry-help').onclick();
  assert.equal(h.get('telemetry-help-dialog').open,true);
  assert.match(h.get('telemetry-help-report').value,/CPU temperature: JRPC · Command rejected/);
  assert.doesNotMatch(h.get('telemetry-help-report').value,/private/);
});

test('footer diagnostics open reading details including storage count',()=>{
  const h=harness();
  h.run("renderTelemetryDetails({adapter_version:10,drives:['Usb4:\\\\'],telemetry_fields:{cpu:{source:'jrpc',state:'COMMAND_FAILED'}}})");
  assert.match(html,/<footer class="site-footer">[\s\S]*id="telemetry-help"/);
  h.get('telemetry-help').onclick();
  assert.equal(h.get('telemetry-help-dialog').open,true);
  assert.match(h.get('telemetry-help-report').value,/Telemetry adapter: 10/);
  assert.match(h.get('telemetry-help-report').value,/Backend adapter: 10/);
  assert.match(h.get('telemetry-help-report').value,/Storage roots discovered: 1/);
});

test('Discover storage requests the bridge and replaces old roots',async()=>{
  const h=harness();h.context.response=()=>({drives:['Usb3:\\'],storage:{state:'OK',unavailable:1}});
  h.get('path').value='Old:\\';h.get('storage-discover').onclick();await h.settle();
  assert.equal(h.requests[0].action,'storage/discover');
  assert.equal(h.get('path').value,'Usb3:\\');
  assert.equal(h.get('game-folder').value,'Usb3:\\');
  assert.equal(h.get('browse').disabled,false);
});


test('combined UI renders folders first, filters without requests, and builds parent breadcrumbs',async()=>{
 const h=harness(true);h.get('drive').append({value:'Usb3:\\'});h.get('path').value='Usb3:\\Games\\';h.get('app-filter').value='all';
 h.context.response=()=>({files:[{name:'z.xex',directory:false,size:100},{name:'beta',directory:true},{name:'Alpha',directory:true},{name:'a.txt',directory:false,size:2}]});
 await h.run('browse()');const rows=h.get('files').children;
 assert.deepEqual(rows.map(r=>r.dataset.name),['Alpha','beta','a.txt','z.xex']);
 const count=h.requests.length;h.get('app-search').value='z';h.get('app-search').oninput();assert.equal(rows.filter(r=>!r.hidden).length,1);assert.equal(h.requests.length,count);
 assert.equal(h.get('app-crumbs').children.length,2);h.get('app-crumbs').children[0].onclick();await h.settle();assert.equal(h.requests.at(-1).body.path,'Usb3:\\');
});
test('temperature alerts honor thresholds and clear when readings cool',()=>{
 const h=harness(true);h.get('alerts-enabled').checked=true;h.get('alert-cpu').value='70';h.get('alert-gpu').value='80';h.get('alerts-form').onsubmit({preventDefault(){}});
 h.run('companionStatus({temperatures:{cpu:75,gpu:60}})');assert.equal(h.get('temperature-alert').hidden,false);assert.match(h.get('temperature-alert').textContent,/CPU 75/);
 h.run('companionStatus({temperatures:{cpu:65,gpu:60}})');assert.equal(h.get('temperature-alert').hidden,true);
});
test('Companion status verifies the default module and explains the lower-capability route',async()=>{
 const h=harness(true);let capability={component:false,load:true};h.context.response=req=>req.action==='plugins/capabilities'?capability:{candidate};
 h.run('connected=true;companionStatus({temperatures:{}})');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.get('companion-status').hidden,false);
 assert.match(h.get('companion-status-title').textContent,/not detected/);
 assert.match(h.get('companion-status-message').textContent,/lower-capability|less capable/);
 assert.equal(h.run('companionPromptShown'),true);
 capability={component:true,load:true};h.run('companionCapabilityAt=0;companionStatus({temperatures:{}})');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.get('companion-status').hidden,true);
 assert.match(h.get('connection-toast').textContent,/Thanks for being awesome/);
 const loaded=harness(true);loaded.context.response=req=>req.action==='plugins/capabilities'?{component:true,load:true}:{candidate};
 loaded.run('connected=true;companionStatus({temperatures:{}})');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(loaded.get('companion-status').hidden,true);
});
test('Companion capability checks stay quiet while pending and avoid overlap',async()=>{
 const h=harness(true);let release;let calls=0;
 h.context.response=req=>req.action==='plugins/capabilities'?new Promise(resolve=>{calls++;release=resolve;}):{candidate};
 h.run('connected=true;companionStatus({temperatures:{}})');
 assert.equal(h.get('companion-status').hidden,true);
 await new Promise(resolve=>setImmediate(resolve));
 h.run('companionCapabilityAt=0;companionStatus({temperatures:{}})');
 assert.equal(calls,1);
 release({component:false,load:true});await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.get('companion-status').hidden,false);
 assert.match(h.get('companion-status-title').textContent,/not detected/);
});
test('connection launch.ini evidence suppresses the redundant Companion capability probe',async()=>{
 const h=harness(true),slots=[{number:1,path:'Hdd:\\xbdm.xex'},{number:2,path:'Hdd:\\NebulahCompanion.xex',module_observation:'name-observed'},{number:3,path:''},{number:4,path:''},{number:5,path:''}];
 h.context.response=req=>req.action==='console/launch-ini/plugins'?{state:'verified',active_path:'Hdd:\\launch.ini',slots}:{};
 h.run('const preEnabled=[];refreshControllerSupport=()=>{preEnabled.push(\"controller\");return Promise.resolve()};refreshConsoleControls=()=>{preEnabled.push(\"console\");return Promise.resolve()};');
 h.run('connected=false;status({drives:[],type:"xbox",kernel:"1",temperatures:{},current_title:{}})');
 await new Promise(resolve=>setImmediate(resolve));
 assert.deepEqual(h.requests.map(request=>request.action),['console/launch-ini/plugins']);
 assert.equal(h.run('companionLaunchIniConfigured'),true);
 assert.deepEqual(Array.from(h.run('preEnabled')),['controller','console']);
 assert.equal(h.get('companion-status').hidden,true);
 h.run('status({drives:[],type:"xbox",kernel:"1",temperatures:{},current_title:{}})');
 await new Promise(resolve=>setImmediate(resolve));
 assert.deepEqual(h.requests.map(request=>request.action),['console/launch-ini/plugins']);
});
test('scan cancellation sends cancel after the current step',async()=>{
 const h=harness(true);h.get('drive').append({value:'Usb3:\\'});h.get('path').value='Usb3:\\';h.get('scan-depth').value='3';
 h.context.response=req=>{if(req.action==='scan/start')return {id:'scan',state:'running'};if(req.action==='scan/step'){h.get('scan-cancel').onclick();return {id:'scan',state:'running',visited:1,found:0,remaining:2,errors:0};}if(req.action==='scan/cancel')return {state:'cancelled',visited:1,found:0,errors:0};return {files:[]};};
 h.get('scan-start').onclick();await h.settle();assert.deepEqual(h.requests.map(r=>r.action),['scan/start','scan/step','scan/cancel','library/list']);assert.match(h.get('scan-progress').textContent,/cancelled/);
});
test('download UI verifies hash before offering bytes for saving',async()=>{
 const h=harness(true);const digest=require('node:crypto').createHash('sha256').update('abc').digest('hex');
 h.context.response=req=>req.action==='transfer/start'?{id:'t',direction:'download',state:'running',path:'Usb3:\\abc.txt',size:3,offset:0,chunk_size:65536}:req.action==='transfer/chunk'?{id:'t',size:3,offset:3,content:'YWJj'}:{id:'t',state:'completed',sha256:digest};
 await h.run("downloadFile('Usb3:\\\\abc.txt')");assert.equal(h.downloads[0].name,'abc.txt');assert.equal(await h.blobs[0].text(),'abc');assert.match(h.get('transfer-message').textContent,/Verified bytes; browser save requested/);
});

test('upload stages locally then sends, verifies and finalizes in separate requests',async()=>{
 const h=harness(true);let phase=0;const digest=require('node:crypto').createHash('sha256').update('abc').digest('hex');
 h.context.file=new Blob(['abc']);
 h.context.response=req=>{
  if(req.action==='transfer/start'){assert.equal(req.body.upload_protocol,2);return {id:'t',path:req.body.path,size:3,offset:0,chunk_size:65536,state:'running',phase:'staging'};}
  if(req.action==='transfer/chunk')return {id:'t',size:3,offset:3,state:'running',phase:'staging'};
  if(req.action==='transfer/finish'){phase++;return {id:'t',state:phase===3?'completed':'running',phase:phase===1?'sent':'verified',sha256:phase===3?digest:undefined};}
  throw Error(req.action);
 };
 await h.run("runTransfer('upload','Usb3:\\\\abc.txt',file)");
 assert.equal(phase,3);assert.match(h.get('transfer-message').textContent,/Completed/);
});

test('RTE sidebar reads only a confirmed running title module and clears on title change',async()=>{
 const h=harness();vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/rte.js'),'utf8'),h.context);
 const snapshot={state:'ready',title_id:'415608C3',executable:'Hdd:\\Games\\BO2\\default_mp.xex',module:{name:'default_mp.xex',base:'0x82000000',size:4096}};
 h.context.response=request=>request.action==='rte/status'?snapshot:{title_id:'415608C3',executable:snapshot.executable,module_base:'0x82000000',module_size:4096,address:'0x82000000',length:4,hex:'58455832'};
 h.run("rteOnStatus({current_title:{title_id:'415608C3',executable:'Hdd:\\\\Games\\\\BO2\\\\default_mp.xex',name:'Cached custom title'}})");
 await h.run('refreshRte()');
 assert.equal(h.get('rte-title').textContent,'Cached custom title');
 assert.equal(h.get('rte-read').disabled,false);
 h.get('rte-use-base').click();h.get('rte-length').value='4';
 h.get('rte-read-form').onsubmit({preventDefault(){}});await h.settle();
 assert.deepEqual(h.requests.map(request=>request.action),['rte/status','rte/read']);
 assert.deepEqual(h.requests[1].body,{title_id:'415608C3',executable:snapshot.executable,module_base:'0x82000000',module_size:4096,address:'0x82000000',length:4});
 assert.match(h.get('rte-bytes').textContent,/58 45 58 32/);
 h.get('rte-watch').checked=true;
 h.run("rteOnStatus({current_title:{title_id:'12345678',executable:'other.xex'}})");
 assert.equal(h.get('rte-title').textContent,'Title name unavailable');
 assert.equal(h.get('rte-watch').checked,false);
 assert.equal(h.get('rte-read').disabled,true);
 assert.doesNotMatch(h.get('rte-bytes').textContent,/58 45/);
 await h.run('refreshRte()');h.get('rte-use-base').click();
 h.get('rte-read-form').onsubmit({preventDefault(){}});await h.settle();
 h.run("rteViewChanged('games')");
 assert.equal(h.get('rte-address').value,'');
 assert.equal(h.get('rte-read').disabled,true);
 assert.doesNotMatch(h.get('rte-bytes').textContent,/58 45/);
 h.run("rteReset('Console connection unavailable.')");
 assert.equal(h.get('rte-title').textContent,'Unavailable');
 assert.equal(h.get('rte-title-id').textContent,'Title ID unavailable');
});

test('COD4 module check reads only the active mapped header and clears on title change',async()=>{
 const h=harness();vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/rte.js'),'utf8'),h.context);
 h.context.response=request=>request.action==='rte/status'
   ?{state:'ready',title_id:'415607E6',executable:'Usb0:\\Games\\COD4\\default.xex',module:{name:'default.xex',base:'0x82000000',size:4096}}
   :{title_id:'415607E6',module_base:'0x82000000',address:'0x82000000',length:4,hex:'4D5A9000'};
 await h.run('refreshRte()');
 assert.equal(h.get('rte-cod4').hidden,false);
 h.get('rte-cod4-check').onclick();await h.settle();
 assert.deepEqual(h.requests.at(-1),{action:'rte/read',body:{title_id:'415607E6',executable:'Usb0:\\Games\\COD4\\default.xex',module_base:'0x82000000',module_size:4096,address:'0x82000000',length:4}});
 assert.match(h.get('rte-cod4-status').textContent,/does not verify the game build/);
 h.run("rteOnStatus({current_title:{title_id:'FFFE07D1',executable:'dash.xex'}})");
 assert.equal(h.get('rte-cod4').hidden,true);
});

test('RTE build report labels measured file bytes and clears on title change',async()=>{
 const h=harness();vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/rte.js'),'utf8'),h.context);
 const executable='Hdd:\\Games\\BO2\\default_mp.xex';
 h.context.response=request=>request.action==='rte/status'
   ?{state:'ready',title_id:'415608C3',executable,module:{name:'default_mp.xex',base:'0x82000000',size:4096}}
   :{title_id:'415608C3',scope:'on-disk-xex-only',file:{path:executable,sha256:'a'.repeat(64),size:1234,media_id:'12345678',version:'00010000',base_version:'00000000'}};
 await h.run('refreshRte()');assert.equal(h.get('rte-build').disabled,false);
 h.get('rte-build').onclick();await h.settle();
 assert.deepEqual(h.requests.at(-1),{action:'rte/build',body:{}});
 assert.match(h.get('rte-build-result').textContent,/On-disk file only; loaded code and active title update are unverified/);
 h.run("rteOnStatus({current_title:{title_id:'12345678',executable:'other.xex'}})");
 assert.equal(h.get('rte-build').disabled,true);
 assert.doesNotMatch(h.get('rte-build-result').textContent,/SHA-256/);
});

test('RTE build accepts a verified device-path mapping without equating it to loaded code',async()=>{
 const h=harness();vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/rte.js'),'utf8'),h.context);
 const executable='\\Device\\Mass0\\Games\\COD4\\default.xex';
 h.context.response=request=>request.action==='rte/status'
   ?{state:'ready',title_id:'415607E6',executable,module:{name:'default.xex',base:'0x82000000',size:4096}}
   :{title_id:'415607E6',process_path:executable,path_resolution:'dashlaunch-3.21-device-alias',scope:'on-disk-xex-only',
     file:{path:'USB0:\\Games\\COD4\\default.xex',sha256:'a'.repeat(64),size:1234,media_id:'12345678',version:'00010000',base_version:'00000000'}};
 await h.run('refreshRte()');h.get('rte-build').onclick();await h.settle();
 assert.match(h.get('rte-build-result').textContent,/Device path mapped through discovered storage and DashLaunch 3.21/);
 assert.match(h.get('rte-build-result').textContent,/loaded code and active title update are unverified/);
});

test('connection toast and confirmed console power use dedicated route',async()=>{
  const h=harness();
  h.get('connection-toast').hidden=true;
  h.run('showConnectionToast()');
  assert.equal(h.get('connection-toast').hidden,false);
  assert.equal(h.get('connection-toast').textContent,'Console connected through Neighborhood.');
  h.run('setPowerControls(true)');
  assert.ok(h.powerControls.every(button=>button.disabled===false));
  h.context.response=()=>({accepted:true,mode:'cold'});
  h.context.window.confirm=()=>{throw Error('Browser confirm must not be used for console power');};
  h.powerControls[1].onclick();
  assert.equal(h.get('console-power-dialog').open,true);
  assert.equal(h.requests.length,0);
  h.get('console-power-cancel').onclick();
  assert.equal(h.requests.length,0);
  h.powerControls[1].onclick();
  h.get('console-power-confirm').onclick();await h.settle();
  assert.deepEqual(h.requests,[{action:'console/power',body:{mode:'cold',confirmed:true}}]);
  assert.equal(h.run('connected'),false);
  assert.equal(h.get('console-name').textContent,'Reconnect required');
  assert.equal(h.get('metric-drives').textContent,'—');
  assert.ok(h.powerControls.every(button=>button.disabled===true));
});

test('status-bar Return to dash confirms warm reboot through existing power route',async()=>{
  const h=harness();
  assert.match(html,/<section class="live-strip"[^>]*>[\s\S]*id="return-to-dash"[^>]*data-console-power="warm"/);
  h.context.response=()=>({accepted:true,mode:'warm'});
  h.get('return-to-dash').onclick();
  assert.match(h.get('console-power-message').textContent,/DashLaunch may open a different dashboard/);
  assert.equal(h.requests.length,0);
  h.get('console-power-confirm').onclick();await h.settle();
  assert.deepEqual(h.requests,[{action:'console/power',body:{mode:'warm',confirmed:true}}]);
});

test('Console tab sends a confirmed Xbox notification without browser confirm',async()=>{
  const h=harness();
  assert.match(html,/data-view="console"/);
  assert.match(html,/id="console-notify-icon"/);
  assert.match(html,/value="60">Avatar award unlocked/);
  assert.match(html,/value="68">Garbage/);
  h.run('connected=true;consoleNotifyAvailable=true;setPowerControls(true)');
  h.context.window.confirm=()=>{throw Error('Browser confirm must not be used for Xbox notification');};
  h.context.response=()=>({accepted:true});
  h.get('console-notify-message').value='Nebulah Link test';
  h.get('console-notify-icon').value='14';
  h.get('console-notify-form').onsubmit({preventDefault(){}});await h.settle();
  assert.deepEqual(h.requests,[{action:'console/notify',body:{message:'Nebulah Link test',icon:14,confirmed:true}}]);
  assert.match(h.get('console-notify-result').textContent,/Check the Xbox screen/);
});

test('on-demand Xbox capture stays in the browser and clears on disconnect',async()=>{
  const h=harness();h.context.response=()=>({png:'a'.repeat(120),width:1280,height:720});
  h.run('setPowerControls(true)');h.get('console-screen-capture').onclick();await h.settle();
  assert.deepEqual(h.requests,[{action:'console/screenshot',body:{}}]);
  assert.equal(h.get('console-screen-image').hidden,false);
  assert.match(h.get('console-screen-image').src,/^data:image\/png;base64,/);
  h.run('connected=false;setPowerControls(false)');
  assert.equal(h.get('console-screen-image').hidden,true);
  assert.equal(h.get('console-screen-image').src,undefined);
});

test('RPC diagnostics distinguish loaded tools from responding JRPC2 and Check JRPC2 sends praise',async()=>{
  const h=harness();
  h.context.response=req=>req.action==='plugins/list'
    ?{console:{state:'observed',items:['jrpc.xex','jrpc2.xex','rpc.xex','xrpc.xex'].map(name=>({name}))}}
    :req.action==='status'?{plugin_support:{jrpc:'responding'}}
    :req.action==='plugins/capabilities'?{load:true,component:true}
    :req.action==='console/screenshot'?{png:'a'.repeat(120),width:1280,height:720}:{accepted:true};
  h.get('rpc-tools-check').onclick();await h.settle();
  assert.match(h.get('rpc-tools-result').textContent,/JRPC: loaded \(handler unverified\)/);
  assert.match(h.get('rpc-tools-result').textContent,/JRPC2: loaded \(handler unverified\)/);
  assert.match(h.get('rpc-tools-result').textContent,/RPC: loaded \(handler unverified\)/);
  assert.match(h.get('rpc-tools-result').textContent,/XRPC: loaded \(handler unverified\)/);
  assert.match(h.get('rpc-tools-result').textContent,/consolefeatures telemetry: responding/);
  assert.match(h.get('rpc-tools-result').textContent,/JRPC2 module exports: resolved/);
  assert.match(h.get('rpc-tools-result').textContent,/Nebulah Companion protocol call: responding/);
  assert.deepEqual(h.requests.map(r=>r.action),['plugins/list','status','plugins/capabilities']);
  h.get('console-notify-refresh').onclick();await h.settle();
  assert.deepEqual(h.requests.slice(-2),[
    {action:'console/notify',body:{message:'You are awesome!',icon:1,confirmed:true}},
    {action:'console/screenshot',body:{}}
  ]);
  assert.match(h.get('footer-notify-status').textContent,/screen captured/);
  assert.equal(h.get('console-screen-image').hidden,false);
  assert.doesNotMatch(html,/♛/);
});

test('RPC diagnostics keep partial evidence when one probe fails',async()=>{
  const h=harness();
  h.context.fetch=async(url,options)=>{
    const action=url.slice(5);h.requests.push({action,body:JSON.parse(options.body)});
    return action==='status'?{ok:false,status:502,json:async()=>({error:'Console offline'})}
      :{ok:true,json:async()=>action==='plugins/list'
        ?{console:{state:'observed',items:[{name:'JRPC2.xex'}]}}
        :{load:false,component:false}};
  };
  h.get('rpc-tools-check').onclick();await h.settle();
  const result=h.get('rpc-tools-result').textContent;
  assert.match(result,/JRPC2: loaded \(handler unverified\)/);
  assert.match(result,/consolefeatures telemetry: unavailable/);
  assert.match(result,/JRPC2 module exports: unavailable/);
  assert.match(result,/Nebulah Companion protocol call: unavailable/);
  assert.doesNotMatch(result,/Console offline/);
});

test('Check JRPC2 does not send praise when its runtime probe fails',async()=>{
  const h=harness();
  h.context.response=()=>({load:false});
  h.get('console-notify-refresh').onclick();await h.settle();
  assert.deepEqual(h.requests.map(r=>r.action),['plugins/capabilities']);
  assert.match(h.get('footer-notify-status').textContent,/no Xbox notification was sent/);
});

test('failed module unload shows an error toast without claiming removal',async()=>{
  const h=harness();
  h.context.fetch=async()=>({ok:false,status:502,json:async()=>({error:'Module remains listed.',diagnostic:{code:'MODULE_UNLOAD_FAILED',stage:'module',phase:'module-inventory',reason:'The module remains listed.',hint:'Check the console module inventory.',support_code:'NB-M03'}})});
  await assert.rejects(h.run("api('plugins/unload',{name:'Xbox360Stream.xex',confirmed:true})"),/remains listed/);
 assert.match(h.get('connection-toast').textContent,/Xbox360Stream\.xex unload unconfirmed.*Do not repeat normal unload/);
  assert.equal(h.get('connection-toast').dataset.tone,'error');
});

test('unprepared 360Stream unload explains SAFE_TO_UNLOAD in a toast',async()=>{
  const h=harness();
  h.context.fetch=async()=>({ok:false,status:400,json:async()=>({error:'Stream360 also requires SAFE_TO_UNLOAD.'})});
  await assert.rejects(h.run("api('plugins/unload',{name:'Xbox360Stream.xex',confirmed:true})"),/SAFE_TO_UNLOAD/);
  assert.match(h.get('connection-toast').textContent,/unload blocked.*SAFE_TO_UNLOAD/);
});

test('observed loaded XEX names are green without asserting a file path',async()=>{
  const h=harness();
  h.context.response=req=>req.action==='plugins/list'
    ?{console:{state:'observed',source:'xbdm',items:[{name:'Xbox360Stream.xex'},{name:'Nfinite.exe'}]},backend:[],user:[]}
    :{};
  await h.run('showInventory()');
  const rows=h.get('plugin-inventory').children[0].children[2].children;
  assert.match(rows[0].className,/inventory-row-loaded-xex/);
  assert.doesNotMatch(rows[1].className,/inventory-row-loaded-xex/);
  assert.equal(rows[0].children[0].children[0].textContent,'Xbox360Stream.xex');
});

test('Console tab disables Xbox notification when JRPC2 probe fails',async()=>{
  const h=harness();h.run('connected=true');
  h.context.response=()=>({load:false,reason:'JRPC2 unavailable'});
  h.run("openWorkspaceView('console')");await h.settle();
  assert.deepEqual(h.requests,[{action:'plugins/capabilities',body:{}}]);
  assert.equal(h.get('console-notify-send').disabled,true);
  assert.match(h.get('console-notify-result').textContent,/command handler/);
  h.get('launch-ini-panel').open=true;h.get('launch-ini-panel').emit('toggle');await h.settle();
  assert.equal(h.requests.at(-1).action,'console/launch-ini');
});

test('upload shows the bridge-adjusted filename before staging bytes',async()=>{
 const h=harness(true),digest=require('node:crypto').createHash('sha256').update('abc').digest('hex');
 const original='Screenshot 2025-10-11 at 3.38.24 PM.pdf',short='Screenshot_2025-10-11_a5c19a.pdf';
 h.context.file=new Blob(['abc']);h.context.uploadPath='Usb3:\\'+original;
 let phase=0,prompt;
 h.context.window.confirm=message=>{prompt=message;assert.deepEqual(h.requests.map(r=>r.action),['transfer/start']);return true;};
 h.context.response=req=>{
  if(req.action==='transfer/start')return {id:'t',path:'Usb3:\\'+short,size:3,offset:0,chunk_size:65536,state:'running',phase:'staging'};
  if(req.action==='transfer/chunk')return {id:'t',size:3,offset:3,state:'running',phase:'staging'};
  if(req.action==='transfer/finish'){phase++;return {id:'t',state:phase===3?'completed':'running',phase:phase===1?'sent':'verified',sha256:phase===3?digest:undefined};}
  throw Error(req.action);
 };
 await h.run("runTransfer('upload',uploadPath,file)");
 assert.match(prompt,/Screenshot_2025-10-11_a5c19a\.pdf/);
 assert.equal(h.get('upload-name').value,short);
 assert.equal(h.get('download-path').value,'Usb3:\\'+short);
 assert.equal(phase,3);
});

test('declining adjusted upload filename prevents console write',async()=>{
 const h=harness(true);h.context.file=new Blob(['abc']);h.context.uploadPath='Usb3:\\Screenshot 2025-10-11 at 3.38.24 PM.pdf';
 h.context.window.confirm=()=>false;
 h.context.response=req=>req.action==='transfer/start'?{id:'t',path:'Usb3:\\Screenshot_2025-10-11_a5c19a.pdf',size:3,offset:0,state:'running',phase:'staging'}:{id:'t',state:'cancelled'};
 await h.run("runTransfer('upload',uploadPath,file)");
 assert.deepEqual(h.requests.map(r=>r.action),['transfer/start','transfer/cancel']);
 assert.match(h.get('transfer-message').textContent,/before console write/);
});

test('transfer panel exposes download form and browse action',async()=>{
 const h=harness(true);const digest=require('node:crypto').createHash('sha256').update('abc').digest('hex');
 h.context.response=req=>req.action==='transfer/start'?{id:'t',direction:'download',state:'running',size:3,offset:0,chunk_size:65536}:req.action==='transfer/chunk'?{id:'t',size:3,offset:3,content:'YWJj'}:req.action==='storage/discover'?{drives:['Usb3:\\']}:req.action==='browse'?{files:[]}:{id:'t',state:'completed',sha256:digest};
 h.get('download-path').value='Usb3:\\\\abc.txt';h.get('download-form').onsubmit({preventDefault(){}});await h.settle();
 assert.equal(h.requests[0].body.direction,'download');assert.equal(h.downloads[0].name,'abc.txt');
 h.get('drive').append({value:'Usb3:\\'});h.get('drive').value='Usb3:\\';h.get('path').value='Usb3:\\Games\\';h.get('download-browse').onclick();await h.settle();assert.equal(h.requests.at(-1).action,'browse');assert.equal(h.requests.at(-1).body.path,'Usb3:\\');
 const transferSection=html.split('<section id="library"')[1].split('</section>')[0];
 assert.match(transferSection,/id="download-form"/);assert.match(transferSection,/id="upload-form"/);
 assert.match(html,/data-view="library"[^>]*>[^<]*<span>File transfer<\/span>/);
});


test('download picker navigates, sorts and selects without changing upload folder',async()=>{
 const h=harness(true);h.get('drive').append({value:'Usb3:\\'});h.get('drive').value='Usb3:\\';h.get('path').value='Usb3:\\Games\\';
 h.context.response=req=>req.action==='storage/discover'?{drives:['Usb3:\\']}:{files:[{name:'z.bin',size:3},{name:'beta',directory:true},{name:'Alpha',directory:true},{name:'a.bin',size:2}]};
 h.get('download-browse').onclick();await h.settle();assert.equal(h.get('download-browser-dialog').open,true);
 assert.equal(h.requests.at(-1).body.path,'Usb3:\\');
 const rows=h.get('download-files').children;
 assert.deepEqual(rows.map(r=>r.dataset.name),['Alpha','beta','a.bin','z.bin']);
 h.get('download-search').value='z.';h.get('download-search').oninput();assert.equal(rows.filter(r=>!r.hidden).length,1);
 h.get('download-search').value='';rows[0].children.at(-1).click();await h.settle();
 assert.equal(h.requests.at(-1).body.path,'Usb3:\\Alpha\\');assert.equal(h.get('path').value,'Usb3:\\Games\\');
 h.get('download-up').click();await h.settle();assert.equal(h.requests.at(-1).body.path,'Usb3:\\');
 h.get('download-files').children[2].children.at(-1).click();await h.settle();
 assert.equal(h.get('download-path').value,'Usb3:\\a.bin');assert.equal(h.get('download-browser-dialog').open,false);
 assert.equal(h.requests.some(r=>r.action.startsWith('transfer/')),false);
});
test('download picker preserves the console filename nonbreaking space',async()=>{
 const h=harness(true),name='Screenshot 2025-10-11 at 3.38.24\u00a0PM.pdf';
 h.get('drive').append({value:'Hdd:\\'});h.get('drive').value='Hdd:\\';
 h.context.response=req=>req.action==='storage/discover'?{drives:['Hdd:\\']}:{files:[{name,size:3,directory:false}]};
 h.get('download-browse').click();await h.settle();
 h.get('download-files').children[0].children.at(-1).click();await h.settle();
 assert.equal(h.get('download-path').value,'Hdd:\\'+name);
 assert.equal(h.get('download-path').value.includes('\u00a0'),true);
});
test('download picker discovers missing roots and shows empty and failed listings',async()=>{
 const h=harness(true);h.context.response=req=>req.action==='storage/discover'?{drives:['Usb8:\\']}:{files:[]};
 h.get('download-browse').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['storage/discover','browse']);
 assert.equal(h.requests[1].body.path,'Usb8:\\');assert.match(h.get('download-browser-message').textContent,/empty/);
 h.context.response=()=>{throw Error('Unavailable drive');};h.get('download-refresh').click();await h.settle();
 assert.match(h.get('download-browser-message').textContent,/Could not open folder/);assert.equal(h.get('download-files').children.length,0);
 h.context.response=()=>({drives:[]});h.get('download-discover').click();await h.settle();
 assert.match(h.get('download-browser-message').textContent,/No storage roots/);
});

test('plugin picker reuses console browser, keeps folders visible, and selects only an XEX path',async()=>{
 const h=harness(true);h.get('path').value='Usb0:\\Games\\';h.get('plugin-inspect-path').value='Hdd:\\Plugins\\Old.xex';
 h.context.response=req=>req.action==='storage/discover'?{drives:['Usb0:\\','Hdd:\\']}:req.action==='browse'?{files:[{name:'Module.xex',size:400},{name:'readme.txt',size:9},{name:'More',directory:true}]}:{};
 h.get('plugin-browse').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['storage/discover','browse']);
 assert.equal(h.requests[1].body.path,'Hdd:\\Plugins\\');
 assert.equal(h.get('download-browser-title').textContent,'Choose a plugin XEX to inspect');
 assert.equal(h.get('download-filter').value,'xex');assert.equal(h.get('download-filter').disabled,true);
 const rows=h.get('download-files').children;
 assert.deepEqual(rows.map(r=>r.dataset.name),['More','Module.xex','readme.txt']);
 assert.equal(rows[0].hidden,false);assert.equal(rows[1].hidden,false);assert.equal(rows[2].hidden,true);
 rows[0].children.at(-1).click();await h.settle();assert.equal(h.requests.at(-1).body.path,'Hdd:\\Plugins\\More\\');
 h.get('download-drive').value='Usb0:\\';h.get('download-drive').onchange();await h.settle();assert.equal(h.requests.at(-1).body.path,'Usb0:\\');
 h.get('download-files').children[1].children.at(-1).click();await h.settle();
 assert.equal(h.get('plugin-inspect-path').value,'Usb0:\\Module.xex');
 assert.equal(h.get('download-browser-dialog').open,false);
 assert.equal(h.requests.some(r=>r.action==='plugins/inspect'||r.action==='plugins/load'),false);
 assert.equal(h.get('path').value,'Usb0:\\Games\\');
 h.get('download-browse').click();await h.settle();
 assert.equal(h.get('download-browser-title').textContent,'Choose a file to download');
 assert.equal(h.get('download-filter').value,'all');assert.equal(h.get('download-filter').disabled,false);
});

test('favorites and recent launches reload on Overview and route actions through validation',async()=>{
 const h=harness(true);h.context.response=req=>req.action==='favorites/list'?{favorites:[{name:'Folder',path:'Usb3:\\Games\\',directory:true}],recent:[{path:'Usb3:\\game.xex',launched:100,state:'confirmed-path'}]}:{files:[]};
 h.get('overview-favorites').open=true;
 h.run("openWorkspaceView('overview')");await h.settle();
 assert.equal(h.requests[0].action,'favorites/list');
 const row=h.get('favorites-list').children[0];row.children.find(n=>n.textContent==='Open folder').click();await h.settle();
 assert.equal(h.requests.at(-1).body.path,'Usb3:\\Games\\');
 assert.match(h.get('recent-list').children[0].children.find(n=>n.textContent.startsWith('Last launch:')).textContent,/Running executable confirmed/);
 let inspected;h.context.capture=p=>{inspected=p;};h.run('inspect=async path=>capture(path)');
 h.get('recent-list').children[0].children.find(n=>n.textContent==='Validate & launch').click();await h.settle();
 assert.equal(inspected,'Usb3:\\game.xex');assert.equal(h.requests.some(r=>r.action==='launch'),false);
 h.run('resetCompanion()');assert.equal(h.get('favorites-list').children.length,0);assert.equal(h.get('recent-list').children.length,0);
});
test('plugin view loads on entry, distinguishes unavailable scan and clears on reconnect',async()=>{
 const h=harness(true);h.context.response=req=>req.action==='plugins/capabilities'?{reason:'No tested runtime backend.'}:req.action==='plugins/library'?{files:[]}:req.action==='plugins/list'?{console:{state:'unavailable',items:[]},backend:[],user:[{name:'Example',state:'registered-not-loaded'}]}:{repositories:[]};
 h.run("openWorkspaceView('plugins')");await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['plugins/capabilities','plugins/library','plugins/list']);
 const group=h.get('plugin-inventory').children[0];assert.ok(group.querySelectorAll('.inventory-items')[0].children.some(n=>/module scan unavailable/.test(n.textContent)));
 assert.equal(h.get('plugin-inventory').children[2].querySelectorAll('.inventory-row').length,1);
 assert.equal(group.tag,'details');
 assert.equal(group.open,false);
 group.open=true;await h.run('showInventory()');assert.equal(h.get('plugin-inventory').children[0].open,true);
 assert.equal(h.requests.some(r=>r.action==='repos/list'),false);
 h.run('resetCompanion()');assert.match(h.get('plugin-inventory').textContent,/Reconnect/);
});
test('status loss clears stale plugin modules and load actions',async()=>{
 const h=harness(true),sha='a'.repeat(64);
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[{path:'Hdd:\\Plugins\\Example.xex',inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'observed',source:'xbdm',items:[{name:'JRPC2.xex'}]},backend:[],user:[]}:{};
 h.run("openWorkspaceView('plugins')");await h.settle();
 assert.equal(h.get('plugin-files').children.length,1);
 assert.equal(h.get('plugin-inventory').children[0].querySelectorAll('.inventory-row')[0].children[0].children[0].textContent,'JRPC2.xex');
 h.context.fetch=async()=>({ok:false,status:502,json:async()=>({error:'Console unavailable.'})});
 await assert.rejects(h.run('refreshStatus()'),/Console unavailable/);
 assert.equal(h.get('plugin-files').children.length,0);
 assert.match(h.get('plugin-inventory').textContent,/Reconnect/);
 assert.match(h.get('plugin-capabilities').textContent,/reconnect/i);
 const requests=h.requests.length;await h.run('showInventory()');assert.equal(h.requests.length,requests);
 assert.equal(h.get('plugin-files').children.length,0);
});
test('Games keeps a storage filter while Plugins owns the compact scan and XEX picker',()=>{
 const h=harness();
 assert.match(html,/<details id="nav-extra" class="nav-extra"><summary>More tools<\/summary>/);
 assert.doesNotMatch(html,/games-scan-options|id="games-online"/);
 assert.ok(html.indexOf('id="games-scan-location"')<html.indexOf('<section id="plugins"'));
 assert.ok(html.indexOf('<section id="plugins"')<html.indexOf('id="plugin-scan-panel"'));
 assert.ok(html.indexOf('id="plugin-scan-location"')<html.indexOf('id="games-scan-depth"'));
 assert.ok(html.indexOf('id="games-scan-depth"')<html.indexOf('id="games-scan"'));
 assert.match(html,/<div class="plugin-inspect-controls"><label>Console XEX path/);
 assert.match(html, /id="plugin-browse"[^>]*>Browse console files<\/button><button class="primary" type="submit">Inspect file/);
 h.get('games-open-scan').click();assert.equal(h.get('plugin-scan-panel').open,true);
 const actions=h.get('game-library-host').querySelectorAll('.games-library-actions')[0];
 assert.equal(actions.children[1],h.get('games-identify'));
 assert.equal(actions.children[2],h.get('games-prune'));
 assert.match(html,/<details id="launch-ini-panel" class="panel console-extra"><summary>DashLaunch launch\.ini<\/summary>/);
 assert.match(html,/<button class="play-card-action" type="button" data-goto="games">Open games/);
 assert.ok(html.indexOf('<h2>Console storage</h2>')<html.indexOf('<h2>Upload to console</h2>'));
 h.run("view('repositories')");assert.equal(h.get('nav-extra').open,true);
 h.run("view('discover')");assert.equal(h.get('nav-extra').open,true);
 h.run("view('usb')");assert.equal(h.get('nav-extra').open,true);
 h.run("view('games')");assert.equal(h.get('nav-extra').open,false);
});
test('collapsed overview favorites does not fetch until opened',async()=>{
 const h=harness(true);h.context.response=()=>({favorites:[],recent:[]});
 h.run("openWorkspaceView('overview')");await h.settle();assert.equal(h.requests.length,0);
 h.get('overview-favorites').open=true;h.get('overview-favorites').emit('toggle');await h.settle();
 assert.equal(h.requests[0].action,'favorites/list');
});
test('title lookup keeps candidate trust unchanged and clears stale artwork',async()=>{
 const h=harness(true);h.run('offerGameCandidate(measured)');h.fill();h.submit();await h.settle();
 const before=h.get('game-candidate-json').value;
 h.context.response=()=>({state:'available',title:'Community title',title_id:'415608C3',source:'Community',cover:null,cached:true});
 h.run("$('game-cover').textContent='Old artwork';gamePreviewGeneration=1");await h.run("offerTitleLookup('415608C3')");
 assert.equal(h.get('game-preview-name').textContent,'Community title');assert.match(h.get('game-preview-source').textContent,/cached/);
 assert.equal(h.get('game-cover').textContent,'Artwork unavailable');assert.equal(h.get('game-candidate-json').value,before);
 assert.equal(JSON.parse(before).state,'candidate');assert.equal(JSON.parse(before).unmodified,false);
 assert.equal(h.requests.at(-1).body.online,undefined);
 h.get('preview-title-lookup').click();await h.settle();assert.equal(h.requests.at(-1).body.online,true);
});
test('private display requires consent and discards late response after closing',async()=>{
 const h=harness(true);const synthetic='A'.repeat(32);let resolve;
 h.context.response=req=>req.action==='cpu-key/prepare'?{confirmation_ticket:'test-consent'}:new Promise(r=>{resolve=r;});
 h.get('cpu-key-open').click();await h.settle();assert.deepEqual(h.requests.map(r=>r.action),['cpu-key/prepare']);
 h.get('cpu-key-cancel').click();assert.equal(h.get('cpu-key-value').textContent,'');
 h.get('cpu-key-open').click();await h.settle();const pending=h.get('cpu-key-confirm').onclick();
 await new Promise(r=>setImmediate(r));h.get('cpu-key-cancel').click();resolve({cpu_key:synthetic});await pending;
 assert.equal(h.get('cpu-key-value').textContent,'');assert.equal(h.get('cpu-key-dialog').open,false);
 assert.equal(h.get('events').children.some(n=>n.textContent.includes(synthetic)),false);
});

test('title lookup failure is visible inside preview without changing candidate export',async()=>{
 const h=harness(true);h.run('offerGameCandidate(measured)');h.fill();h.submit();await h.settle();const before=h.get('game-candidate-json').value;
 h.run("previewTitleId='415608C3'");h.context.fetch=async()=>({ok:false,status:400,json:async()=>({error:'Title ID not found'})});
 h.get('preview-title-lookup').click();await h.settle();assert.match(h.get('game-preview-source').textContent,/Title ID not found/);
 assert.equal(h.get('game-candidate-json').value,before);
});

test('shortcut mode is submitted explicitly and resets when selecting another file',async()=>{
  const h=harness(true);h.context.response=r=>r.action==='games/list'?{shortcuts:[]}:{saved:true};
  h.get('game-name').value='BO2';h.get('game-folder').value='Usb:\\Games\\';h.get('game-executable').value='default_mp.xex';h.get('game-mode').value='multiplayer';
  h.get('game-save').onsubmit({preventDefault(){}});await h.settle();
  assert.equal(h.requests.find(r=>r.action==='games/save').body.mode,'multiplayer');
  h.get('game-executable').oninput();assert.equal(h.get('game-mode').value,'');
});

test('XEX favorite prompts for mode, saves it, and displays it after refresh',async()=>{
  const h=harness(true);let saved;
  h.context.response=r=>{if(r.action==='favorites/save'){saved=r.body;return {saved:true};}return {favorites:[saved],recent:[]};};
  h.run("openFavorite({path:'Usb:\\\\default_mp.xex',name:'BO2'})");
  assert.equal(h.get('favorite-dialog').open,true);assert.equal(h.requests.length,0);
  h.get('favorite-mode').value='zombies';h.get('favorite-form').onsubmit({preventDefault(){}});await h.settle();
  assert.equal(saved.mode,'zombies');assert.equal(h.get('favorite-dialog').open,false);
  assert.match(JSON.stringify(h.get('favorites-list').children),/Zombies/);
});


test('Settings shows PC permissions and selectable saved console cards',async()=>{
 const h=harness(true);vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/launcher.js'),'utf8'),h.context);
 h.run('browserPaired=true; connected=true;');
 const profile={id:'a'.repeat(24),name:'Living room',target:'192.168.12.218'};
 h.context.response=req=>req.action==='profiles/list'?{profiles:[profile]}:{default_console_ip:'',allow_writes:false,admin_control:false};
 await h.run('loadAppSettings()');
 assert.equal(h.get('settings-allow-writes').checked,false);
 assert.match(h.get('settings-access-summary').textContent,/Write access is off/);
 const cards=h.get('settings-profile-list').children;
 assert.equal(cards.length,1);
 assert.equal(cards[0].children[0].textContent,'Living room');
 cards[0].onclick();
 assert.equal(h.get('target').value,'192.168.12.218');
 assert.equal(h.get('settings-profile-remove').disabled,false);
});

test('remembered RPC startup check runs once per connection',async()=>{
 const h=harness(true);vm.runInContext(fs.readFileSync(path.join(__dirname,'../dist/launcher.js'),'utf8'),h.context);
 h.run('browserPaired=true;connected=true;');
 h.context.response=req=>req.action==='launcher/settings'?{phone_access:true,browser:'default',open_browser:true,rpc_on_startup:true}:req.action==='plugins/list'?{console:{state:'observed',items:[]}}:req.action==='plugins/capabilities'?{load:true,component:true}:{};
 await h.run('loadLauncherSettings()');
 h.run('autoCheckRpcOnConnect()');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.requests.filter(request=>request.action==='plugins/list').length,1);
 h.run('autoCheckRpcOnConnect()');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.requests.filter(request=>request.action==='plugins/list').length,1);
 h.run('setPowerControls(false);connected=true;autoCheckRpcOnConnect()');await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.requests.filter(request=>request.action==='plugins/list').length,2);
});

test('console profiles restore locally while target defaults to Neighborhood',async()=>{
  const storage=new Map(),h=harness(true,storage);
  h.get('target').value='LivingRoom';let profiles=[];
  h.context.response=r=>{if(r.action==='profiles/save'){profiles=[{id:'a'.repeat(24),...r.body}];return {saved:true};}return {profiles};};
  await h.run("rememberConsole('LivingRoom')");
  assert.equal(profiles[0].target,'LivingRoom');
  const fresh=harness(true,storage);
  assert.equal(fresh.get('target').value,'');
  assert.equal(fresh.get('profile-select').children[1].textContent,'LivingRoom');
  assert.equal(fresh.requests.length,0);
  assert.equal(fresh.run('token'),'');
  assert.deepEqual(Object.keys(JSON.parse(storage.get('nebulah-console-profiles-v1'))),['profiles']);
  h.requests.length=0;await h.run("rememberConsole('LivingRoom')");
  assert.equal(h.requests.some(r=>r.action==='profiles/save'),false);
});

test('malformed console cache cannot select an invalid target',()=>{
  const storage=new Map([['nebulah-console-profiles-v1',JSON.stringify({last_target:'https://remote/path',profiles:[{id:'a'.repeat(24),name:'Bad',target:'bad/path'}]})]]);
  const h=harness(true,storage);
  assert.equal(h.get('target').value,'');assert.equal(h.get('profile-select').children.length,1);assert.equal(h.requests.length,0);
});

test('refresh resumes cookie session without retaining pairing token or idle timer',async()=>{
  const h=harness(true);h.context.response=()=>({status:{drives:[]}});
  h.run("status=()=>{connected=true;sessionActive=true;};token='pairing-secret';");
  h.run(fs.readFileSync(path.join(__dirname,'../dist/session.js'),'utf8'));
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(h.requests[0].action,'session/resume');assert.equal(h.run('browserPaired'),true);assert.equal(h.run('token'),'');
  assert.equal(h.get('session-sign-out').hidden,false);
  assert.equal(h.requests.some(r=>r.action==='session/activity'),false);
  assert.equal(h.run('connected'),true);
  h.get('session-sign-out').onclick();await new Promise(resolve=>setImmediate(resolve));
  assert.equal(h.run('connected'),false);assert.equal(h.run('sessionActive'),false);assert.equal(h.run('browserPaired'),false);
  assert.equal(h.get('session-sign-out').hidden,true);
  assert.equal(h.requests.at(-1).action,'session/logout');
 assert.equal(h.get('token').required,false);assert.match(h.get('notice').textContent,/pairing ended/);
});

test('shortcut cards restore cached covers and offer explicit cover lookup',async()=>{
  const h=harness(true);const entry={id:1,name:'BO2',folder:'Usb:\\Games\\',executable:'default_mp.xex',mode:'multiplayer',cover:'data:image/jpeg;base64,YQ=='};
  h.context.response=r=>r.action==='games/list'?{shortcuts:[entry]}:{cover:entry.cover};
  await h.run('loadGames()');
  const card=h.get('game-shortcuts').children[0],cover=card.children[0];
  assert.equal(cover.children[0].src,entry.cover);
  assert.equal(cover.children[1].textContent,'Refresh cover art');
  assert.equal(card.children[3].tag,'details');
  cover.children[1].click();await h.settle();
  assert.deepEqual(h.requests.find(r=>r.action==='games/cover').body,{id:1});
  const css=fs.readFileSync(path.join(__dirname,'../dist/style.css'),'utf8');
  assert.match(css,/repeat\(auto-fill,minmax\(min\(100%,260px\),300px\)\)/);
});

test('Games page renders scanned XEX library cards without auto-inspecting files',async()=>{
 const h=harness(true);h.context.response=r=>r.action==='games/list'?{shortcuts:[]}:r.action==='library/list'?singleEntryFixture([{path:'Usb:\\Games\\Halo\\default.xex',size:16384,scanned:1760000000}]):{};
 await h.run('connected=true;loadGames()');
 assert.equal(h.requests.map(r=>r.action).join(','),'games/list,library/list');
 assert.equal(h.run('gameLibraryList.children.length'),1);
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Halo');
 assert.match(h.run('gameLibraryList.children[0].children[3].children[1].children[1].textContent').replace(/,/g,''),/16384/);
 h.run("gameLibraryQuery='missing';renderGameLibrary(gameLibraryFiles)");
 assert.equal(h.run('gameLibraryList.children[0].className'),'empty-state');
 h.run("gameLibraryQuery='';gameLibraryView='list';renderGameLibrary(gameLibraryFiles)");
 assert.equal(h.run('gameLibraryList.className'),'game-library-list');
 assert.equal(h.requests.length,2);
});
test('old cached target is ignored but its valid saved profiles remain',()=>{
  const storage=new Map([['nebulah-console-profiles-v1',JSON.stringify({last_target:'OldConsole',profiles:[{id:'a'.repeat(24),name:'Other console',target:'OtherConsole'}]})]]);
  const h=harness(true,storage);
  assert.equal(h.get('target').value,'');
  assert.equal(h.get('profile-select').children[1].textContent,'Other console');
});
test('manual connection keeps the entered target and acknowledges an accepted Xbox toast',async()=>{
  const h=harness(true);h.run('browserPaired=true;connected=true');h.get('target').value='OtherConsole';
  h.context.response=req=>req.action==='connect'?{drives:[],connection_toast:'accepted'}:{profiles:[]};
  h.get('connection-form').onsubmit({preventDefault(){}});await h.settle();
  assert.deepEqual(h.requests.find(r=>r.action==='connect').body,{target:'OtherConsole',recovery_confirmed:false});
  assert.match(h.get('notice').textContent,/Xbox toast command accepted/);
});

test('temporary bridge restart keeps status polling without a blocking error dialog',async()=>{
 const h=harness(true);
 await h.run('connected=true;sessionActive=true;refreshStatus=async()=>{throw Object.assign(Error("Restarting"),{action:"status",httpStatus:503})};task(refreshStatus)');
 assert.equal(h.run('sessionActive'),true);
 assert.match(h.get('notice').textContent,/restarting/i);
 assert.equal(h.get('connection-error-dialog').open,false);
});

test('plugin workspace uses module endpoints with the saved measured digest',async()=>{
 const h=harness(true),sha='a'.repeat(64),path='Usb3:\\Xbox360Stream.xex';
 let loaded=false;
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,reason:'JRPC2 available.'}:req.action==='plugins/library'?{files:[{path,inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'observed',source:'xbdm',items:loaded?[{name:'Xbox360Stream.xex',state:'loaded-module',unload_ready:true}]:[],received:loaded?1:0,rejected:0},backend:[],user:[]}:req.action==='plugins/load'?(loaded=true,{name:'Xbox360Stream.xex',state:'loaded',sha256:sha,review_status:'unknown',runtime_path:path,path_mode:'selected-path'}):req.action==='plugins/unload'?(loaded=false,{name:'Xbox360Stream.xex',state:'unloaded'}):{repositories:[]};
 h.run("openWorkspaceView('plugins')");await h.settle();
 h.get('plugin-files').children[0].querySelectorAll('.plugin-file-actions')[0].children.find(n=>n.textContent==='Load module').click();await h.settle();
 assert.deepEqual(h.requests.find(r=>r.action==='plugins/load').body,{path,sha256:sha,confirmed:true,route:'neighborhood'});
 assert.equal(h.get('connection-toast').textContent,'Xbox360Stream.xex loaded and listed on console.');
 h.get('plugin-inventory').children[0].querySelectorAll('.inventory-row')[0].querySelectorAll('.inventory-row-actions')[0].children.find(n=>n.textContent==='Unload module').click();await h.settle();
 assert.deepEqual(h.requests.find(r=>r.action==='plugins/unload').body,{name:'Xbox360Stream.xex',confirmed:true,route:'component'});
 assert.equal(h.get('connection-toast').textContent,'Xbox360Stream.xex unloaded and absent from console.');
 assert.equal(h.requests.some(r=>r.action==='launch'),false);
});
test('inspected plugin files sort by name and filter by name or console path',async()=>{
 const h=harness(true),sha='a'.repeat(64);
 const files=[
  {path:'Usb0:\\Plugins\\Zeta.xex',inspection:{sha256:sha,inspected_at:1000}},
  {path:'Hdd:\\Plugins\\Alpha.xex',inspection:{sha256:sha,inspected_at:1000}},
 ];
 h.context.response=req=>req.action==='plugins/capabilities'?{load:false,unload:false,reason:'Unavailable.'}:req.action==='plugins/library'?{files}:req.action==='plugins/list'?{console:{state:'observed',items:[]}}:{repositories:[]};
 await h.run('loadPluginWorkspace()');
 const rows=h.get('plugin-files').children;
 assert.equal(rows.length,2);
 assert.match(h.get('plugin-files').className||'game-grid plugin-file-list',/game-grid/);
 assert.match(rows[0].className,/game-card/);
 assert.equal(rows[0].querySelectorAll('.game-cover').length,0);
 assert.equal(rows[0].children[0].children[0].textContent,'Alpha.xex');
 assert.equal(rows[1].children[0].children[0].textContent,'Zeta.xex');
 assert.equal(rows[0].children[3].tag,'details');
 assert.equal(h.get('plugin-file-count').textContent,'2 inspected files');
 h.get('plugin-file-search').value='usb0';h.get('plugin-file-search').oninput();
 assert.equal(rows[0].hidden,true);assert.equal(rows[1].hidden,false);
 assert.equal(h.get('plugin-file-count').textContent,'1 of 2 shown');
 h.get('plugin-file-search').value='alpha';h.get('plugin-file-search').oninput();
 assert.equal(rows[0].hidden,false);assert.equal(rows[1].hidden,true);
});
test('Companion runtime copies stay behind one main file card',async()=>{
 const h=harness(true),sha='a'.repeat(64),main='Hdd:\\NebulahCompanion.xex',run='Hdd:\\NebulahCompanion-123456789abc.xex';
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,component:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[main,run].map(path=>({path,inspection:{sha256:sha,inspected_at:1000}}))}:req.action==='plugins/list'?{console:{state:'observed',items:[{name:'NebulahCompanion-123456789abc.xex',bridge_load_path:run,bridge_selected_path:main,managed_by_bridge:true}]},backend:[],user:[]}:{};
 await h.run('showInventory()');
 const cards=h.get('plugin-files').children;
 assert.equal(cards.length,1);
 assert.equal(cards[0].children[0].children[0].textContent,'NebulahCompanion.xex');
 assert.match(cards[0].children[0].children[1].textContent,/Loaded from this path/);
 assert.equal(cards[0].querySelectorAll('.plugin-file-actions')[0].children.some(button=>button.textContent==='Load module'),false);
 const inventory=h.get('plugin-inventory').children[0].querySelectorAll('.inventory-row')[0];
 assert.equal(inventory.children[0].children[0].textContent,'NebulahCompanion.xex');
});
test('Remove forgets only the selected inspected plugin card',async()=>{
 const h=harness(true),sha='a'.repeat(64),path='Hdd:\\Plugins\\Old.xex';let files=[{path,inspection:{sha256:sha,inspected_at:1000}}];
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,reason:'Ready.'}:req.action==='plugins/library'?{files}:req.action==='plugins/list'?{console:{state:'observed',items:[{name:'Old.xex',managed_by_bridge:true,bridge_load_path:path,unload_ready:true}]}}:req.action==='plugins/forget'?(files=[],{removed:true}):{};
 await h.run('loadPluginWorkspace()');
 const actions=h.get('plugin-files').children[0].querySelectorAll('.plugin-file-actions')[0].children;
 actions.find(button=>button.textContent==='Remove').click();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='plugins/forget').body,{path,sha256:sha});
 assert.equal(h.get('plugin-files').children.length,0);
 assert.equal(h.requests.some(request=>request.action==='plugins/unload'||request.action==='transfer/delete'),false);
 assert.match(h.get('notice').textContent,/Console file and loaded module unchanged/);
});
test('inspected plugin card shows loaded name match and hides a second load action',async()=>{
 const h=harness(true),sha='a'.repeat(64),path='Usb0:\\Plugins\\Module.xex';
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[{path,inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'partial',items:[{name:'Module.xex'}]}}:{repositories:[]};
 await h.run('loadPluginWorkspace()');
 const card=h.get('plugin-files').children[0];
 assert.match(card.children[0].children[1].textContent,/Loaded · path unknown/);
 assert.equal(card.querySelectorAll('.plugin-file-actions')[0].children.some(node=>node.textContent==='Load module'),false);
 assert.match(card.children[3].children.at(-1).textContent,/loaded file path and bytes are unknown/);
});
test('bridge session path highlights only the matching inspected plugin copy',async()=>{
 const h=harness(true),sha='a'.repeat(64),name='Xbox360Stream.xex';
 const usb='Usb:\\360stream\\'+name,hdd='Hdd:\\360stream\\'+name;
 let loaded=true;
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[usb,hdd].map(path=>({path,inspection:{sha256:sha,inspected_at:1000}}))}:req.action==='plugins/list'?{console:{state:'observed',items:loaded?[{name,managed_by_bridge:true,bridge_load_path:usb,unload_ready:true}]:[]},backend:[],user:[]}:req.action==='plugins/unload'?(loaded=false,{name,state:'unloaded'}):{repositories:[]};
 await h.run('loadPluginWorkspace()');
 const cards=h.get('plugin-files').children;
 assert.equal(cards.length,2);
 assert.match(cards[0].children[0].children[1].textContent,/Loaded from another path/);
 assert.match(cards[1].children[0].children[1].textContent,/Loaded from this path/);
 assert.equal(cards.every(card=>card.querySelectorAll('.plugin-file-actions')[0].children.every(button=>button.textContent!=='Load module')),true);
 assert.equal(cards[0].querySelectorAll('.plugin-file-actions')[0].children.some(button=>button.textContent==='Unload module'),false);
 const unload=cards[1].querySelectorAll('.plugin-file-actions')[0].children.find(button=>button.textContent==='Unload module');
 assert.ok(unload);
 unload.click();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='plugins/unload').body,{name,confirmed:true,route:'component'});
 assert.equal(h.get('connection-toast').textContent,name+' unloaded and absent from console.');
});

test('reconnected manager offers one unload action when duplicate file paths are unknown',async()=>{
 const h=harness(true),sha='a'.repeat(64),name='MatrixMods.xex';
 const paths=['Hdd:\\'+name,'Nfinite:\\'+name];
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:false,component:true,reason:'Ready.'}:req.action==='plugins/library'?{files:paths.map(path=>({path,inspection:{sha256:sha,inspected_at:1000}}))}:req.action==='plugins/list'?{console:{state:'observed',items:[{name}]},backend:[],user:[]}:req.action==='plugins/managed-state'?{state:'managed'}:req.action==='plugins/unload'?{name,state:'unloaded'}:{};
 await h.run('loadPluginWorkspace()');
 const cards=h.get('plugin-files').children;
 const actions=cards.flatMap(card=>card.querySelectorAll('.plugin-file-actions')[0].children.filter(button=>button.textContent==='Unload managed module by name'));
 assert.equal(actions.length,1);
 assert.ok(cards.every(card=>/Loaded.*path unknown/.test(card.children[0].children[1].textContent)));
 actions[0].click();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='plugins/managed-state').body,{name});
 assert.deepEqual(h.requests.find(request=>request.action==='plugins/unload').body,{name,confirmed:true,route:'component'});
});

test('failed managed unload requires the force-release dialog before one API call',async()=>{
 const h=harness(true),sha='a'.repeat(64),name='MatrixMods.xex',path='Hdd:\\'+name;
 let loaded=true;
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,component:true,force_release:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[{path,inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'observed',items:loaded?[{name,unload_uncertain:true,force_ready:true}]:[]},backend:[],user:[]}:req.action==='plugins/managed-state'?{state:'release-uncertain'}:req.action==='plugins/force-release'?(loaded=false,{name,state:'unloaded'}):{};
 await h.run('loadPluginWorkspace()');
 const action=h.get('plugin-files').children[0].querySelectorAll('.plugin-file-actions')[0].children.find(button=>button.textContent==='Force release…');
 assert.ok(action);
 action.click();await h.settle();
 assert.equal(h.get('plugin-force-dialog').open,true);
 assert.equal(h.requests.some(request=>request.action==='plugins/force-release'),false);
 h.get('plugin-force-confirm').click();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='plugins/force-release').body,{name,confirmed:true});
 assert.equal(h.get('plugin-force-dialog').open,false);
});

test('verified USB loader alias identifies the selected inspected file',async()=>{
 const h=harness(true),sha='a'.repeat(64),path='Usb0:\\Menus\\Module.xex',runtime='Usb:\\Menus\\Module.xex';
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,component:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[{path,inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'observed',items:[{name:'Module.xex',managed_by_bridge:true,bridge_load_path:runtime,bridge_selected_path:path,unload_ready:true}]}}:{repositories:[]};
 await h.run('loadPluginWorkspace()');
 const card=h.get('plugin-files').children[0];
 assert.match(card.children[0].children[1].textContent,/Loaded from this path/);
 assert.equal(card.querySelectorAll('.plugin-file-actions')[0].children.some(button=>button.textContent==='Unload module'),true);
 assert.match(card.children[3].children.at(-1).textContent,/In-game features are unverified/);
});

test('uncertain unload stays visible but disables repeated card and inventory actions',async()=>{
 const h=harness(true),name='Myten_VIP.xex',path='Hdd:\\'+name,sha='a'.repeat(64);
 h.context.response=req=>req.action==='plugins/capabilities'?{load:true,unload:true,reason:'Ready.'}:req.action==='plugins/library'?{files:[{path,inspection:{sha256:sha,inspected_at:1000}}]}:req.action==='plugins/list'?{console:{state:'observed',items:[{name,managed_by_bridge:true,bridge_load_path:path,unload_ready:false,unload_uncertain:true}]},backend:[],user:[]}:{repositories:[]};
 await h.run('showInventory()');
 const card=h.get('plugin-files').children[0],actions=card.querySelectorAll('.plugin-file-actions')[0].children;
 assert.match(card.children[0].children[1].textContent,/unload unconfirmed/);
 assert.equal(actions.some(button=>button.textContent==='Unload module'),false);
 const inventory=h.get('plugin-inventory').children[0].querySelectorAll('.inventory-row')[0];
 assert.match(inventory.children[0].children[1].textContent,/Do not repeat normal unload/);
 assert.equal(inventory.querySelectorAll('.inventory-row-actions').length,0);
});

test('DashLaunch picker lists copies only after active-source verification and confirms runtime switch',async()=>{
 const h=harness(),sha='a'.repeat(64);let switched=false;
 const result=()=>({state:'verified',active_path:switched?'Usb0:\\launch.ini':'HDD:\\launch.ini',candidates:[
  {path:'HDD:\\launch.ini',sha256:sha,size:100,active:!switched},
  {path:'Usb0:\\launch.ini',sha256:sha,size:100,active:switched}]});
 h.context.response=req=>req.action==='console/launch-ini'?result():req.action==='console/launch-ini-switch'?(switched=true,result()):{};
 h.run('task(refreshLaunchIni)');await h.settle();
 assert.match(h.get('launch-ini-status').textContent,/HDD:\\launch.ini/);
 h.get('launch-ini-list').children[1].children[1].click();
 assert.equal(h.get('launch-ini-dialog').open,true);
 h.get('launch-ini-confirm').click();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='console/launch-ini-switch').body,{path:'Usb0:\\launch.ini',sha256:sha,confirmed:true});
 assert.match(h.get('connection-toast').textContent,/Usb0:\\launch.ini/);
});

test('DashLaunch slots remain readable while beta editing is gated',async()=>{
 const h=harness(true),sha='a'.repeat(64);
 h.context.response=req=>req.action==='console/launch-ini'?{state:'verified',active_path:'HDD:\\launch.ini',candidates:[{path:'HDD:\\launch.ini',sha256:sha,size:100,active:true}]}:
  req.action==='console/launch-ini/plugins'?{state:'verified',active_path:'HDD:\\launch.ini',slots:[
   {number:1,path:'Hdd:\\xbdm.xex',module_observation:'name-observed'},
   {number:2,path:'',module_observation:'not-observed'},
   {number:3,path:'',module_observation:'not-observed'},
   {number:4,path:'',module_observation:'not-observed'},
   {number:5,path:'',module_observation:'not-observed'}]}:
  {};
 h.run('task(refreshLaunchIni)');await h.settle();
 assert.equal(h.get('launch-plugin-slots').children.length,5);
 assert.match(h.get('launch-plugin-slots').children[0].children[2].textContent,/source path not proven/);
 assert.equal(h.get('launch-plugin-review').hidden,true);
 assert.equal(h.get('launch-plugin-slots').children[0].children[1].children[0].readOnly,true);
 assert.equal(h.get('launch-plugin-slots').children[1].children[3].children[0].hidden,true);
 assert.equal(h.requests.some(r=>r.action==='console/launch-ini/plugins/preview'||r.action==='console/launch-ini/plugins/save'),false);
});

test('unverified DashLaunch source exposes no selectable copies',async()=>{
 const h=harness();h.context.response=()=>({state:'unverified',candidates:[],reason:'Unknown DashLaunch version'});
 h.run('task(refreshLaunchIni)');await h.settle();
 assert.equal(h.get('launch-ini-list').children.length,0);
 assert.match(h.get('launch-ini-status').textContent,/not verified/);
});

test('old bridge launch.ini route gives a restart instruction',async()=>{
 const h=harness();h.context.fetch=async()=>({ok:false,status:400,json:async()=>({error:'Request failed validation or Neighborhood could not complete it. Check the connection, path, and XEX; inspect again before launching.'})});
 await assert.rejects(h.run("api('console/launch-ini')"),/Restart the local bridge/);
});

test('game launch toast distinguishes accepted command from observed title',()=>{
 const h=harness(true);h.run('trackLaunchAccepted()');
 h.run("companionStatus({launch_tracking:{state:'confirmed-title-id'},temperatures:{}})");
 assert.match(h.get('connection-toast').textContent,/Title ID confirmed; exact XEX path unavailable/);
 h.run("companionStatus({launch_tracking:{state:'confirmed-path'},temperatures:{}})");
 assert.match(h.get('connection-toast').textContent,/Title ID confirmed; exact XEX path unavailable/);
 const name=harness(true);name.run('trackLaunchAccepted()');
 name.run("companionStatus({launch_tracking:{state:'confirmed-executable-name'},temperatures:{}})");
 assert.match(name.get('launch-tracking').textContent,/exact file path was not confirmed/);
 assert.match(name.get('connection-toast').textContent,/executable name and Title ID observed; exact path unavailable/);
 const unknown=harness(true);unknown.run("companionStatus({launch_tracking:{state:'unconfirmed'},temperatures:{}})");
 assert.match(unknown.get('launch-tracking').textContent,/running file could not be verified/);
});

test('failed module request shows an error toast without claiming a load',async()=>{
 const h=harness();h.context.fetch=async()=>({ok:false,status:409,json:async()=>({error:'Module already loaded.'})});
 await assert.rejects(h.run("api('plugins/load',{path:'Test:\\\\module.xex'})"),/already loaded/);
 assert.match(h.get('connection-toast').textContent,/load failed or was not confirmed/);
 assert.equal(h.get('connection-toast').dataset.tone,'error');
});

test('HTTP success without module state cannot show a load success',async()=>{
 const h=harness();h.context.response=()=>({name:'Xbox360Stream.xex'});
 await assert.rejects(h.run("api('plugins/load',{path:'Usb0:\\\\Xbox360Stream.xex'})"),/not confirmed/);
 assert.equal(h.get('connection-toast').dataset.tone,'error');
});

test('module load report shows allowlisted call phase and return status on each explicit attempt',async()=>{
 const h=harness();h.context.fetch=async()=>({ok:false,status:502,json:async()=>({error:'Module load failed.',diagnostic:{code:'MODULE_LOAD_FAILED',support_code:'NB-M02',stage:'module',architecture:'x86',hresult:'0x80131501',phase:'module-result',module_status:'0xC0000001',path_mode:'verified-usb-alias',reason:'Module load failed.',hint:'Check the module.'}})});
 for(let attempt=0;attempt<2;attempt++){
   h.run("task(()=>api('plugins/load',{path:'Test:\\\\module.xex'}))");await h.settle();
   assert.equal(h.get('connection-error-dialog').open,true);
   assert.match(h.get('connection-error-report').value,/Phase: module-result/);
   assert.match(h.get('connection-error-report').value,/Module status: 0xC0000001/);
   assert.match(h.get('connection-error-report').value,/Module path mode: verified-usb-alias/);
   h.get('connection-error-dialog').close();
 }
});

test('game extras are found on request using a measured Title ID and render file candidates only',async()=>{
 const h=harness(true),game='Usb3:\\Games\\Example\\default.xex';
 const library=singleEntryFixture([{path:game,size:600,inspection:null}]);library.items[0].categories=['games'];
 const found={title_id:'415608C3',incomplete:false,items:{
   trainers:[{name:'trainer.xex',path:'Usb3:\\Aurora\\User\\Trainers\\415608C3\\trainer.xex',size:12,source:'Aurora trainer folder'}],
   title_updates:[{name:'TU01',path:'Usb3:\\Content\\0000000000000000\\415608C3\\000B0000\\TU01',size:20,source:'Content title-update folder'}],
   mods:[{name:'vehicle.ff',path:'Usb3:\\Games\\Example\\Mods\\vehicle.ff',size:3,source:'Game folder'}],mod_menus:[]}};
 h.context.response=request=>request.action==='library/list'?library:request.action==='games/inspect'?measured:request.action==='games/addons'?found:{};
 await h.run('loadGameLibrary()');
 const section=h.get('game-library-host').querySelectorAll('.library-addons')[0];
 assert.ok(section);assert.deepEqual(h.requests.map(request=>request.action),['library/list']);
 section.children[2].onclick();await h.settle();
 assert.deepEqual(h.requests.map(request=>request.action),['library/list','games/inspect','games/addons']);
 assert.deepEqual(h.requests[2].body,{path:game});
 const results=section.children[3];
 assert.equal(results.children.length,5);
 assert.match(results.children[0].textContent,/Matched Title ID 415608C3/);
 assert.match(results.children[1].children[0].textContent,/Trainers · 1/);
 assert.equal(results.children[2].children[1].children[1].textContent,found.items.title_updates[0].path);
 assert.match(results.children[4].children[0].textContent,/Mod menus · 0/);
 assert.equal(h.requests.some(request=>['validate','launch','transfer/start','metadata/lookup'].includes(request.action)),false);
});

test('unchanged status drives keep an open game content search attached',async()=>{
 const h=harness(true),game='Usb3:\\Games\\Example\\default.xex';
 const library=singleEntryFixture([{path:game,size:600,inspection:{metadata:{title_id:'415608C3'},plugin:false}}]);library.items[0].categories=['games'];
 h.context.response=request=>request.action==='library/list'?library:{};
 h.run('syncGameDrives(["Usb3:\\\\"])');await h.run('loadGameLibrary()');
 const card=h.run('gameLibraryList.children[0]'),addons=card.children.find(child=>child.className==='library-addons');
 addons.open=true;addons.children[3].textContent='Checking console folders…';
 h.run('syncGameDrives(["Usb3:\\\\"])');
 assert.equal(h.run('gameLibraryList.children[0]'),card);
 assert.equal(addons.open,true);
 assert.equal(addons.children[3].textContent,'Checking console folders…');
});

test('returning to Games keeps loaded cards and an open content panel in place',async()=>{
 const h=harness(true),game='Usb3:\\Games\\Example\\default.xex';
 const library=singleEntryFixture([{path:game,size:600,inspection:{metadata:{title_id:'415608C3'},plugin:false}}]);library.items[0].categories=['games'];
 h.context.response=request=>request.action==='library/list'?library:request.action==='games/list'?{shortcuts:[]}:{};
 await h.run('loadGameLibrary()');const card=h.run('gameLibraryList.children[0]');
 const addons=card.children.find(child=>child.className==='library-addons');addons.open=true;
 h.run("openWorkspaceView('games')");await h.settle();
 assert.equal(h.run('gameLibraryList.children[0]'),card);
 assert.equal(addons.open,true);
 assert.deepEqual(h.requests.map(request=>request.action),['library/list','games/list']);
});

test('selected title update reads structural details and placement preview transfers nothing',async()=>{
 const h=harness(true),game='Usb3:\\Games\\Example\\default.xex',update='Usb3:\\Content\\0000000000000000\\415608C3\\000B0000\\TU01';
 const library=singleEntryFixture([{path:game,size:600,inspection:{metadata:{title_id:'415608C3',media_id:'12345678'},plugin:false}}]);library.items[0].categories=['games'];
 h.context.response=request=>request.action==='library/list'?library:request.action==='games/addons'?{title_id:'415608C3',items:{title_updates:[{name:'TU01',path:update,size:6144,source:'Content folder'}]}}:request.action==='games/title-update'?{header:{title_id:'415608C3',media_id:'12345678',version:'00000007',display_name:'Update 7',title_name:'Example Game'},assessment:'matching-media-id',sha256:'a'.repeat(64),note:'Structural only.'}:request.action==='games/install-plan'?{destination:'Usb3:\\Games\\Example\\Mods\\patch.gsc',size:17,folder_exists:true,conflict:true,free:400,enough_space:true,note:'Preview only.'}:{};
 await h.run('loadGameLibrary()');const addon=h.get('game-library-host').querySelectorAll('.library-addons')[0];addon.children[2].onclick();await h.settle();
 const row=addon.children[3].children[2].children[1];row.children[3].onclick();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='games/title-update').body,{game_path:game,path:update});
 assert.match(row.children[4].textContent,/Media ID matches saved game/);
 assert.match(row.children[4].textContent,/Package: Update 7 · Title: Example Game/);
 const plan=addon.children[4];plan.children[3].files=[{name:'patch.gsc',size:17}];plan.children[4].onclick();await h.settle();
 assert.deepEqual(h.requests.find(request=>request.action==='games/install-plan').body,{game_path:game,kind:'mods',name:'patch.gsc',size:17});
 assert.match(plan.children[5].textContent,/name conflict/);
 assert.equal(h.requests.some(request=>request.action.startsWith('transfer/')),false);
});

test('Quick Find searches saved installs and mobile menu tracks expanded state',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'Usb3:\\Games\\Example\\default.xex',size:600,inspection:null}]);
 h.context.response=request=>request.action==='games/list'?{shortcuts:[]}:request.action==='library/list'?library:{};
 await h.run('connected=false;openQuickFind()');assert.match(h.get('quick-find-results').textContent,/Connect a console/);
 await h.run('connected=true;openQuickFind()');
 h.get('quick-find-input').value='example';h.get('quick-find-input').oninput();
 assert.equal(h.get('quick-find-results').children.length,1);
 h.get('quick-find-results').children[0].onclick();await h.settle();
 assert.equal(h.run('gameLibraryQuery'),'Usb3:\\Games\\Example\\default.xex');
 const menu=h.get('mobile-menu-toggle');menu.onclick();assert.equal(menu['aria-expanded'],'true');menu.onclick();assert.equal(menu['aria-expanded'],'false');
});

test('phone Quick Find keeps its loading message while a search is typed',async()=>{
 const h=harness(true,new Map(),true),library=singleEntryFixture([{path:'Usb3:\\Games\\Example\\default.xex',size:600}]);
 let release;h.context.response=request=>request.action==='library/list'?new Promise(resolve=>{release=resolve;}):{};
 h.run('connected=true');const pending=h.run('openQuickFind()');await new Promise(resolve=>setImmediate(resolve));
 h.get('quick-find-input').value='example';h.get('quick-find-input').oninput();
 assert.match(h.get('quick-find-results').textContent,/Loading saved installs/);
 release(library);await pending;
 assert.equal(h.get('quick-find-results').children.length,1);
});

test('paired PC displays bridge-lifetime phone PIN from navigation',async()=>{
 const h=harness(true);h.run('browserPaired=true');
 h.context.response=request=>request.action==='session/phone-pin'?{url:'http://192.168.12.158:8765/',pin:'012345'}:{};
 h.get('phone-pin-create').onclick();await h.settle();
 assert.deepEqual(h.requests.map(request=>request.action),['session/phone-pin']);
 assert.equal(h.get('phone-pin-create-dialog').open,true);
 assert.equal(h.get('phone-pin-code').textContent,'012345');
 assert.match(h.get('phone-pin-url').textContent,/192\.168\.12\.158/);
 h.run('connected=false');h.get('phone-pin-create').onclick();await h.settle();
 assert.equal(h.requests.length,1);
});

test('mobile navigation accepts six-digit PIN and never asks for bridge token',async()=>{
 const h=harness(false,new Map(),true);
 assert.equal(h.get('phone-pin-create').hidden,true);
 assert.equal(h.get('phone-pin-enter').hidden,false);
 h.get('phone-pin-enter').onclick();
 assert.equal(h.get('phone-pin-entry-dialog').open,true);
 h.context.startBrowserSession=()=>h.run('browserPaired=true;token=""');
 h.context.response=request=>request.action==='session/phone-pair'?{status:{drives:[]}}:{};
 h.get('phone-pin-input').value='012345';
 await h.get('phone-pin-form').onsubmit({preventDefault(){}});
 assert.deepEqual(h.requests.map(request=>request.action),['session/phone-pair']);
 assert.deepEqual(h.requests[0].body,{pin:'012345'});
 assert.equal(h.get('phone-pin-entry-dialog').open,false);
 assert.equal(h.run('browserPaired'),true);
});

test('saved game ID skips reread and a changed device discards late addon results',async()=>{
 const h=harness(true),game='Usb3:\\Games\\Example\\default.xex';let release;
 const library=singleEntryFixture([{path:game,size:600,inspection:{metadata:{title_id:'415608C3'},plugin:false}}]);library.items[0].categories=['games'];
 h.context.response=request=>request.action==='library/list'?library:new Promise(resolve=>{release=resolve;});
 await h.run('loadGameLibrary()');
 const section=h.get('game-library-host').querySelectorAll('.library-addons')[0];
 section.children[2].onclick();await new Promise(resolve=>setImmediate(resolve));
 assert.deepEqual(h.requests.map(request=>request.action),['library/list','games/addons']);
 h.get('games-scan-location').value='Usb3:\\';h.run('renderGameLibrary(gameLibraryFiles)');
 release({title_id:'415608C3',incomplete:false,items:{trainers:[{name:'late.xex',path:'Usb3:\\late.xex',size:1,source:'Aurora trainer folder'}]}});
 await h.settle();
 assert.equal(section.children[3].children.length,0);
});

function singleEntryFixture(files){
 return {files,items:files.map(item=>({id:item.path,name:item.path.split('\\').slice(-2,-1)[0]||'Title',format:item.format||'xex',kind:'installation',paths:[item.path]}))};
}

function savedLibraryFixture(){
 const inspection={metadata:{...measured.verification.metadata,disc:1,disc_count:1},sha256:'a'.repeat(64),size:600,plugin:false,inspected_at:1760000000};
 const files=[{path:'DriveA:\\Games\\Example\\default.xex',format:'xex',size:600,scanned:1760000000,inspection},
 {path:'DriveB:\\Games\\Example\\default.xex',format:'xex',size:600,scanned:1760000001,inspection},
 {path:'DriveA:\\Example.iso',format:'iso',size:900,scanned:1760000002,inspection:null},
 {path:'DriveA:\\00007000\\'+'A'.repeat(44),format:'god',size:100,scanned:1760000003,inspection:null}];
 const groups=[{id:'copies',name:'Example game',title_id:'415608C3',format:'xex',paths:files.slice(0,2).map(item=>item.path)},
 {id:'iso',name:'Example.iso',format:'iso',paths:[files[2].path]},
 {id:'god',name:'GOD candidate',format:'god',paths:[files[3].path]}];
 return {files,groups,items:groups};
}

test('community title collision shows install-folder hint without changing the title',async()=>{
 const h=harness(true),library=savedLibraryFixture();
 library.items=[{...library.items[0],name:'GTA IV',location_hint:'GTA 4 Episodes from Liberty City'}];
 h.context.response=()=>library;
 await h.run('loadGameLibrary()');
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'GTA IV · GTA 4 Episodes from Liberty City');
 assert.equal(h.run('gameLibraryList.children[0].children[0].textContent'),'GTA IV');
});

test('running title labels use friendly names',()=>{
 const h=harness(),title={title_id:'41560817',executable:'Hdd:\\Games\\MW2\\default_mp.xex'};
 h.run('renderTelemetry({current_title:'+JSON.stringify(title)+',temperatures:{}})');
 h.run('liveEditingOnStatus({current_title:'+JSON.stringify(title)+'})');
 assert.equal(h.get('current-title').textContent,'Call of Duty: Modern Warfare 2');
 assert.equal(h.get('quick-title').textContent,'Call of Duty: Modern Warfare 2');
 assert.equal(h.get('live-editing-title').textContent,'No games are running');
 assert.equal(h.get('live-editing-empty').hidden,false);
 assert.equal(h.get('live-editing-panel').hidden,true);
 assert.equal(h.run("runningTitleName({title_id:'FFFE07D1',executable:'dash.xex'})"),'Xbox 360 Dashboard');
 assert.equal(h.run("runningTitleName({title_id:'FFFE07D1',executable:'Hdd:\\\\Aurora\\\\default.xex'})"),'Aurora');
 assert.equal(h.run("runningTitleName({title_id:'12345678',executable:'default_mp.xex'})"),'Title name unavailable');
 assert.equal(h.run("runningTitleName({title_id:'12345678',executable:'default.xex',name:'Custom title'})"),'Custom title');
});

test('activity records only confirmed running-title transitions with friendly names',()=>{
 const h=harness();
 h.run("recordTitleTransition({current_title:{title_id:'415607E6',executable:'Hdd:\\\\Games\\\\COD4\\\\default.xex'}},false)");
 h.run("recordTitleTransition({current_title:{title_id:'415607E6',executable:'Hdd:\\\\Games\\\\COD4\\\\default.xex'}},true)");
 assert.equal(h.get('events').children.length,0);
 h.run("recordTitleTransition({current_title:{title_id:'415608C3',executable:'Usb0:\\\\Games\\\\BO2\\\\default_mp.xex'}},true)");
 assert.equal(h.get('events').children.length,1);
 const message=h.get('events').children[0].children[1].textContent;
 assert.match(message,/Call of Duty: Black Ops 2 · 415608C3/);
 assert.doesNotMatch(message,/Usb0:|Games|BO2/);
 h.run("recordTitleTransition({current_title:{title_id:null,executable:null}},true)");
 h.run("recordTitleTransition({current_title:{title_id:'415607E6',executable:'Hdd:\\\\Games\\\\COD4\\\\default.xex'}},false)");
 assert.equal(h.get('events').children.length,1);
 const events=h.get('events');Object.defineProperty(events,'lastElementChild',{get(){return {remove:()=>events.children.pop()}}});
 h.run("for(let i=0;i<101;i++)log('Event '+i)");
 assert.equal(events.children.length,100);
});

test('activity retains the previous title across an accepted launch disconnect',()=>{
 const h=harness();
 h.run("recordTitleTransition({current_title:{title_id:'FFFE07D1',executable:'Hdd:\\\\dash.xex'}},false)");
 h.run('preserveObservedTitle=true');
 h.run("recordTitleTransition({current_title:{title_id:null,executable:null}},false)");
 h.run("recordTitleTransition({current_title:{title_id:'415607E6',executable:'Usb0:\\\\Games\\\\COD4\\\\default.xex'}},false)");
 assert.equal(h.get('events').children.length,1);
 assert.match(h.get('events').children[0].children[1].textContent,/Call of Duty 4 .* 415607E6/);
 h.run("recordTitleTransition({current_title:{title_id:'415608C3',executable:'Hdd:\\\\Games\\\\BO2\\\\default_mp.xex'}},false)");
 assert.equal(h.get('events').children.length,1);
});

test('unified library uses server groups, filters formats and copies, and searches names/IDs/paths',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();h.context.response=()=>h.context.library;
 await h.run('loadGameLibrary()');
 assert.equal(h.run('gameLibraryList.children.length'),3);
 assert.match(h.run('gameLibrarySummary.textContent'),/3 installs · 4 entries/);
 assert.match(h.run('gameLibraryList.children[0].children[3].children[0].textContent'),/2 launch entries/);
 for(const [filter,count] of [['copies',1],['xex',1],['iso',1],['god',1],['uninspected',2]]){
   h.context.filter=filter;h.run('gameLibraryFilter=filter;renderGameLibrary(gameLibraryFiles)');
   assert.equal(h.run('gameLibraryList.children.length'),count);
 }
 for(const query of ['Example game','415608C3','DriveB:']){
   h.context.query=query;h.run("gameLibraryFilter='all';gameLibraryQuery=query;renderGameLibrary(gameLibraryFiles)");
   assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Example game');
   assert.equal(h.run('gameLibraryList.children.length'),1);
 }
 assert.equal(h.requests.length,1);
});

test('ISO/GOD candidates have no inspection, launch, conversion or delete controls',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();h.context.response=()=>h.context.library;
 await h.run('loadGameLibrary()');
 for(const format of ['iso','god']){
   h.context.format=format;h.run('gameLibraryFilter=format;renderGameLibrary(gameLibraryFiles)');
   assert.match(h.run('gameLibraryList.children[0].children[2].textContent'),/not verified/);
   assert.equal(h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[0].children.length"),0);
 }
 assert.equal(h.requests.length,1);
});

test('each copy reads its own path and reloads persisted metadata without a stored trust badge',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();
 h.context.response=r=>{
   if(r.action==='games/inspect'){h.context.library.groups[0].name='Refreshed title';return measured;}
   return h.context.library;
 };
 await h.run('loadGameLibrary()');
 h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[1].children[0].onclick()");await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','games/inspect','library/list']);
 assert.equal(h.requests[1].body.path,h.context.library.files[1].path);
 assert.equal(h.run("gameLibraryList.children.find(card=>card.dataset.groupId==='copies').children[1].textContent"),'Refreshed title');
 assert.equal(h.run("gameLibraryList.children.find(card=>card.dataset.groupId==='copies').children[2].className"),'game-badge unknown');
 assert.match(h.run("gameLibraryList.children.find(card=>card.dataset.groupId==='copies').children[3].children[1].children[2].textContent"),/Media ID 12345678/);
});

test('copy launch obtains a fresh validation ticket instead of using saved inspection data',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();
 h.context.response=r=>r.action==='library/list'?h.context.library:r.action==='registry/list'?{builds:[]}:{valid:true,plugin:false,ticket:'fresh-ticket',hash:'b'.repeat(64),checks:['Synthetic structural check']};
 await h.run('loadGameLibrary()');
 h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[1].children[1].onclick()");await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','registry/list','validate']);
 assert.equal(h.requests[2].body.path,h.context.library.files[1].path);
 assert.equal(h.run('selected.ticket'),'fresh-ticket');
 assert.equal(h.get('launch-dialog').open,true);
});

test('saved plugin observations omit title-launch controls',async()=>{
 const h=harness(true);const library=savedLibraryFixture();library.files=library.files.slice(0,1);library.files[0].inspection.plugin=true;library.groups=library.groups.slice(0,1);library.groups[0].paths=[library.files[0].path];h.context.response=()=>library;
 await h.run('loadGameLibrary()');
 assert.equal(h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[0].children.length"),1);
 assert.match(h.run('gameLibraryList.children[0].children[3].children[1].children[2].textContent'),/title launch blocked/);
});

test('cached cover is shared by title and cleared with console-scoped library state',async()=>{
 const h=harness(true);const library=savedLibraryFixture();library.covers={'415608C3':'data:image/jpeg;base64,c3ludGhldGlj'};library.groups[0].cover_title_id='415608C3';h.context.response=()=>library;
 await h.run('loadGameLibrary()');
 assert.equal(h.run('gameLibraryList.children[0].children[0].children[0].src'),library.covers['415608C3']);
 assert.equal(h.requests.length,1);
 h.run('resetGames()');assert.equal(h.run('Object.keys(gameLibraryCovers).length'),0);
});

test('reset clears saved files and ignores a late response from the previous console',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();h.context.response=()=>h.context.library;
 await h.run('loadGameLibrary()');
 const staleButton=h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[0].children[0]");
 let release;h.context.response=()=>new Promise(resolve=>{release=resolve;});
 const pending=h.run('loadGameLibrary()');await new Promise(resolve=>setImmediate(resolve));
 h.run('resetGames();connected=true');release(h.context.library);await pending;
 assert.equal(h.run('gameLibraryFiles.length'),0);
 assert.equal(h.run('gameLibraryGroups.length'),0);
 assert.equal(h.run('gameLibraryList.children.length'),0);
 h.run("gameLibraryQuery='Example';renderGameLibrary(gameLibraryFiles)");
 assert.equal(h.run('gameLibraryList.children[0].className'),'empty-state');
 staleButton.onclick();await h.settle();
 assert.equal(h.requests.length,2);
 assert.match(h.get('notice').textContent,/Library changed/);
});

test('late inspection after console reset cannot repopulate library or trigger another list request',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();h.context.response=()=>h.context.library;
 await h.run('loadGameLibrary()');
 let release;h.context.response=()=>new Promise(resolve=>{release=resolve;});
 h.run("gameLibraryList.children[0].querySelectorAll('.game-actions')[0].children[0].onclick()");
 await new Promise(resolve=>setImmediate(resolve));h.run('resetGames();connected=true');release(measured);await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','games/inspect']);
 assert.equal(h.run('gameLibraryFiles.length'),0);
 assert.equal(h.run('gameLibraryList.children.length'),0);
});

test('late shortcut response after reset cannot restore old console cards or start library loading',async()=>{
 const h=harness(true);let release;h.context.response=()=>new Promise(resolve=>{release=resolve;});
 const pending=h.run('loadGames()');await new Promise(resolve=>setImmediate(resolve));
 h.run('resetGames();connected=true');release({shortcuts:[{id:1,name:'Old console',folder:'DriveA:\\',executable:'default.xex'}]});await pending;
 assert.equal(h.get('game-shortcuts').children.length,0);
 assert.deepEqual(h.requests.map(r=>r.action),['games/list']);
});

test('bulk requests retain their independent transport timeout without session activity polling',()=>{
 assert.match(app,/\['transfer\/finish','transfer\/chunk','games\/title-update','rte\/build'\].includes\(action\)\?300000/);
 assert.doesNotMatch(fs.readFileSync(path.join(__dirname,'../dist/session.js'),'utf8'),/session\/activity|sessionDeadline/);
});

test('recovery response stops polling and requires explicit reconnect confirmation',async()=>{
 const h=harness(true);h.run('sessionActive=true;browserPaired=true;');
 h.context.fetch=async()=>({ok:false,status:423,json:async()=>({error:'Recovery required',recovery_required:true,diagnostic:{code:'RECOVERY_REQUIRED'}})});
 await assert.rejects(h.run("api('status')"),/Recovery required/);
 assert.equal(h.run('consoleRecoveryHold'),true);assert.equal(h.run('sessionActive'),false);
 let attempts=0;h.context.window.confirm=()=>false;
 h.context.fetch=async()=>{attempts++;return {ok:true,status:200,json:async()=>({drives:[]})};};
 h.get('connection-form').onsubmit({preventDefault(){}});await h.settle();assert.equal(attempts,0);
 h.context.window.confirm=()=>true;
 let connect;
 h.context.fetch=async(url,options)=>{if(url==='/api/connect')connect=JSON.parse(options.body);return {ok:true,status:200,json:async()=>url==='/api/connect'?{drives:[]}:{profiles:[]}};};
 h.get('connection-form').onsubmit({preventDefault(){}});await h.settle();
 assert.equal(connect.recovery_confirmed,true);assert.equal(h.run('consoleRecoveryHold'),false);
});

test('cancel during PC staging does not claim a remote partial file exists',async()=>{
 const h=harness(true);
 h.context.file={size:3,slice:()=>({arrayBuffer:async()=>Uint8Array.from([97,98,99]).buffer})};
 h.context.response=req=>{
  if(req.action==='transfer/start'){h.run('transferCancel=true');return {id:'fixture',path:req.body.path,size:3,offset:0,temporary:'Usb3:\\nb-fixture.part',phase:'staging'};}
  if(req.action==='transfer/cancel')return {id:'fixture',state:'cancelled',remote_partial_possible:false,temporary:'Usb3:\\nb-fixture.part'};
  throw Error('Unexpected '+req.action);
 };
 await h.run("runTransfer('upload','Usb3:\\\\new.bin',file)");
 assert.equal(h.get('transfer-message').textContent,'Cancelled.');
 assert.deepEqual(h.requests.map(r=>r.action),['transfer/start','transfer/cancel']);
});

test('visible shelf launch requires a chosen copy and always requests fresh validation',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();
 h.context.response=r=>r.action==='library/list'?h.context.library:r.action==='registry/list'?{builds:[]}:{valid:true,plugin:false,ticket:'new-ticket',hash:'b'.repeat(64),checks:[]};
 await h.run('loadGameLibrary()');
 const quick=h.run("gameLibraryList.children[0].querySelectorAll('.library-quick-actions')[0]");
 assert.equal(quick.children[1].disabled,true);
 quick.children[0].value=h.context.library.files[1].path;quick.children[0].onchange();assert.equal(quick.children[1].disabled,false);
 quick.children[1].click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','registry/list','validate']);
 assert.equal(h.requests[2].body.path,h.context.library.files[1].path);
 assert.equal(h.get('launch-dialog').open,true);
 assert.equal(h.requests.some(r=>r.action==='launch'),false);
});

test('category and favorite filters use local labels without reads or invented identities',async()=>{
 const h=harness(true),library=savedLibraryFixture();library.files[0].label={name:'My game',category:'games',favorite:true,mode:'campaign'};library.files[1].label={category:'emulators',favorite:false};h.context.response=()=>library;
 await h.run('loadGameLibrary()');
 for(const [category,count] of [['favorites',1],['games',1],['emulators',1],['apps',0],['uncategorized',2]]){
   h.context.category=category;h.run('gameLibraryCategory=category;renderGameLibrary(gameLibraryFiles)');
   assert.equal(h.run('gameLibraryList.children.filter(node=>node.className!=="empty-state").length'),count);
 }
 assert.equal(h.requests.length,1);
});

test('organizer saves per-location display fields only and ignores a stale console selection',async()=>{
 const h=harness(true);h.context.library=savedLibraryFixture();h.context.response=()=>h.context.library;
 await h.run('loadGameLibrary()');h.run("gameLibraryList.children[0].querySelectorAll('.library-quick-actions')[0].children[2].click()");
 h.get('library-organize-path').value=h.context.library.files[1].path;h.get('library-organize-path').onchange();
 h.get('library-organize-name').value='My copy';h.get('library-organize-category').value='games';h.get('library-organize-mode').value='multiplayer';h.get('library-organize-favorite').checked=true;
 h.get('library-organize-form').onsubmit({preventDefault(){}});await h.settle();
 assert.deepEqual(h.requests[1],{action:'library/label',body:{path:h.context.library.files[1].path,name:'My copy',category:'games',mode:'multiplayer',favorite:true}});
 assert.equal(h.get('library-organize-dialog').open,false);
 h.run('resetGames()');h.get('library-organize-form').onsubmit({preventDefault(){}});await h.settle();
 assert.equal(h.requests.filter(r=>r.action==='library/label').length,1);
});

test('Games scan discovers all roots and identifies through serial inspection',async()=>{
 const h=harness(true);let listed=0;
 const item={path:'Storage9:\\Games\\My title\\default.xex',size:600,scanned:1,format:'xex'};
 h.context.response=r=>{
   if(r.action==='storage/discover')return {drives:['Storage9:\\','Portable4:\\'],storage:{state:'OK'}};
   if(r.action==='scan/start')return {id:'scan',state:'running'};
   if(r.action==='scan/step')return {id:'scan',state:'completed',found:1,visited:2,errors:0,remaining:0};
   if(r.action==='library/list'){listed++;return singleEntryFixture([item]);}
   if(r.action==='games/inspect')return measured;
   if(r.action==='metadata/lookup')return {title:'My title',artwork_state:'unavailable'};
   if(r.action==='metadata/aurora-import')return {imported:0};
   throw Error('Unexpected '+r.action);
 };
 h.get('games-scan-depth').value='0';h.get('games-scan').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['storage/discover','scan/start','scan/step','library/list','games/inspect','metadata/lookup','metadata/aurora-import','library/list']);
 assert.deepEqual(h.requests[1].body,{paths:['Storage9:\\','Portable4:\\'],depth:0,formats:'xex',view:'installs'});
 assert.deepEqual(h.requests[5].body,{title_id:'415608C3',online:true});
 assert.equal(listed,2);assert.equal(h.get('games-cancel').disabled,true);
 assert.equal(h.requests.some(r=>/launch/.test(r.action)),false);
});

test('bulk identification skips inspected and oversized files and fetches each title once',async()=>{
 const h=harness(true);const library=savedLibraryFixture();const huge={path:'DriveA:\\Huge.xex',size:65*1024*1024,format:'xex'};library.files.push(huge);library.items.push(singleEntryFixture([huge]).items[0]);h.context.response=r=>r.action==='library/list'?library:r.action==='metadata/lookup'?{title:'Example',cover:null}:r.action==='metadata/aurora-import'?{imported:0}:measured;
 h.get('games-identify').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','metadata/lookup','metadata/aurora-import','library/list']);
 assert.match(h.get('games-progress').textContent,/1 files outside inspection limits/);
});

test('unread-game identification shows live progress and its final result in the bottom-left popup',async()=>{
 const css=fs.readFileSync(path.join(__dirname,'../dist/style.css'),'utf8');
 assert.match(css,/\.games-identify-toast\{position:fixed;bottom:18px;left:18px;/);
 const h=harness(true);let release;
 h.context.response=request=>request.action==='library/list'?singleEntryFixture([{path:'DriveA:\\Games\\Example\\default.xex',size:600}]):request.action==='metadata/lookup'?{title:'Example',artwork_state:'unavailable'}:request.action==='metadata/aurora-import'?{imported:0}:new Promise(resolve=>{release=resolve;});
 h.get('games-identify').click();await new Promise(resolve=>setImmediate(resolve));
 assert.equal(h.get('games-identify-toast').hidden,false);
 assert.equal(h.get('games-identify-toast-title').textContent,'Identifying unread games');
 assert.match(h.get('games-identify-toast-message').textContent,/Identifying 1/);
 release(measured);await h.settle();
 assert.equal(h.get('games-identify-toast-title').textContent,'Identification complete');
 assert.match(h.get('games-identify-toast-message').textContent,/Identification finished/);
 assert.equal(h.get('games-identify-toast').dataset.tone,'success');
 assert.equal(h.get('games-identify-toast').hidden,false);
 h.run('resetCompanion()');assert.equal(h.get('games-identify-toast').hidden,true);
});

test('identification failure stays visible as an error popup',async()=>{
 const h=harness(true);
 h.context.response=request=>request.action==='library/list'?singleEntryFixture([{path:'DriveA:\\Games\\Example\\default.xex',size:600}]):Promise.reject(Error('Read interrupted'));
 h.get('games-identify').click();await h.settle();
 assert.equal(h.get('games-identify-toast-title').textContent,'Identification failed');
 assert.equal(h.get('games-identify-toast').dataset.tone,'error');
 assert.match(h.get('games-identify-toast-message').textContent,/Identification stopped/);
 assert.equal(h.get('games-identify-toast').hidden,false);
});

test('Games cancellation waits for active folder and stops before identification',async()=>{
 const h=harness(true);h.run('syncGameDrives(["Storage9:\\\\"])');h.get('plugin-scan-location').value='Storage9:\\';
 h.context.response=r=>{
   if(r.action==='scan/start')return {id:'scan',state:'running'};
   if(r.action==='scan/step'){h.get('games-cancel').click();return {id:'scan',state:'running',found:1,visited:1,errors:0,remaining:1};}
   if(r.action==='scan/cancel')return {state:'cancelled',found:1,errors:0};
   if(r.action==='library/list')return {files:[]};
   throw Error('Unexpected '+r.action);
 };
 h.get('games-scan').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['scan/start','scan/step','scan/cancel','library/list']);
 assert.match(h.get('games-progress').textContent,/cancelled/);
});

test('late bulk inspection after console reset cannot fetch metadata or restore old library',async()=>{
 const h=harness(true);let release;
 h.context.response=r=>r.action==='library/list'?singleEntryFixture([{path:'DriveA:\\game.xex',size:600}]):new Promise(resolve=>{release=resolve;});
 h.get('games-identify').click();await new Promise(resolve=>setImmediate(resolve));
 h.run('resetGames();connected=true');release(measured);await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','games/inspect']);
 assert.equal(h.run('gameLibraryFiles.length'),0);
});

test('plugin inspection UI never requests runtime loading or title validation',async()=>{
 const h=harness(true);h.context.response=r=>r.action==='plugins/inspect'?{size:600,review_status:'unknown',sha256:'a'.repeat(64),note:'Structural only.'}:r.action==='plugins/capabilities'?{reason:'No tested runtime backend.'}:{files:[]};
 h.get('plugin-inspect-path').value='DriveA:\\plugin.xex';h.get('plugin-inspect-form').onsubmit({preventDefault(){}});await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['plugins/inspect','plugins/capabilities','plugins/library']);
 assert.match(h.get('plugin-inspect-result').textContent,/review: unknown/);
 assert.equal(h.requests.some(r=>/validate|launch|load|install/.test(r.action)),false);
});

test('large collections page cards and continue bounded identification across passes',async()=>{
 const h=harness(true);h.context.library=singleEntryFixture(Array.from({length:105},(_,i)=>({path:'DriveA:\\Title '+String(i).padStart(3,'0')+'\\default.xex',format:'xex',size:600})));
 h.context.response=r=>{
   if(r.action==='library/list')return h.context.library;
   if(r.action==='games/inspect'){h.context.library.files.find(item=>item.path===r.body.path).inspection={metadata:measured.verification.metadata,plugin:false,sha256:'a'.repeat(64),inspected_at:1};return measured;}
   if(r.action==='metadata/lookup')return {title:'Title',artwork_state:'unavailable'};
   if(r.action==='metadata/aurora-import')return {imported:0};
   throw Error('Unexpected '+r.action);
 };
 await h.run('loadGameLibrary()');assert.equal(h.run('gameLibraryList.children.length'),101);
 h.run('gameLibraryList.children[100].click()');assert.equal(h.run('gameLibraryList.children.length'),105);
 h.get('games-identify').click();await h.settle();
 assert.equal(h.requests.filter(r=>r.action==='games/inspect').length,100);
 assert.match(h.get('games-progress').textContent,/Pass limit reached/);
 h.get('games-identify').click();await h.settle();
 assert.equal(h.requests.filter(r=>r.action==='games/inspect').length,105);
 assert.match(h.get('games-progress').textContent,/Identification finished/);
});

test('cached names and failed lookups are not repeatedly fetched during bulk identification',async()=>{
 const h=harness(true),library=savedLibraryFixture();library.groups[0].metadata_available=true;h.context.response=()=>library;
 h.get('games-identify').click();await h.settle();
 assert.equal(h.requests.some(r=>r.action==='metadata/lookup'),false);
 library.groups[0].metadata_available=false;
 h.context.fetch=async(url,options)=>{const request={action:url.slice(5),body:JSON.parse(options.body)};h.requests.push(request);return {ok:request.action!=='metadata/lookup',status:request.action==='metadata/lookup'?400:200,json:async()=>request.action==='metadata/lookup'?{error:'No community title'}:library};};
 for(let i=0;i<2;i++){h.get('games-identify').click();await h.settle();}
 assert.equal(h.requests.filter(r=>r.action==='metadata/lookup').length,1);
 assert.equal(h.requests.filter(r=>r.action==='metadata/aurora-import').length,3);
});

test('bulk recovery error stops immediately without another read or automatic retry',async()=>{
 const h=harness(true);h.context.fetch=async(url,options)=>{const request={action:url.slice(5),body:JSON.parse(options.body)};h.requests.push(request);return {ok:request.action==='library/list',status:request.action==='library/list'?200:423,json:async()=>request.action==='library/list'?singleEntryFixture([{path:'DriveA:\\a.xex',size:600},{path:'DriveA:\\b.xex',size:600}]):{error:'Recovery required',recovery_required:true,diagnostic:{code:'RECOVERY_REQUIRED'}}};};
 h.get('games-identify').click();await h.settle();
 assert.deepEqual(h.requests.map(r=>r.action),['library/list','games/inspect']);
 assert.equal(h.run('connected'),false);assert.equal(h.get('games-cancel').disabled,true);
 assert.match(h.get('games-progress').textContent,/Identification stopped/);
});

test('failed game reads stay visible beside their card and in bulk progress',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'USB0:\\Games\\Example\\default.xex',size:600}]);
 h.context.fetch=async(url,options)=>{
  const request={action:url.slice(5),body:JSON.parse(options.body)};h.requests.push(request);
  return {ok:request.action!=='games/inspect',status:request.action==='games/inspect'?400:200,
          json:async()=>request.action==='games/inspect'?{error:'Console file could not be read.'}:library};
 };
 h.get('games-identify').click();await h.settle();
 assert.match(h.get('games-progress').textContent,/First read failure: Console file could not be read/);
 h.run("gameLibraryList.querySelectorAll('.library-copy')[0].querySelectorAll('.game-actions')[0].children[0].click()");await h.settle();
 assert.match(h.run("gameLibraryList.querySelectorAll('.library-read-status')[0].textContent"),/Read failed. Console file could not be read/);
});

test('resync offers bounded online metadata and local-only unread cleanup',async()=>{
 assert.doesNotMatch(html,/id="games-online"/);
 const h=harness(true);h.run('syncGameDrives(["USB0:\\\\"])');h.get('games-scan-location').value='USB0:\\';
 let prompt;h.context.window.confirm=message=>{prompt=message;return true;};
 h.context.response=request=>request.action==='library/prune-uninspected'?request.body.confirmed?{removed:2}:{count:2}:{files:[],items:[]};
 h.get('games-prune').click();await h.settle();
 assert.match(prompt,/2 unread game entries/);assert.match(prompt,/No console files will be deleted/);
 assert.deepEqual(h.requests.map(request=>request.action),['library/prune-uninspected','library/prune-uninspected','library/list']);
 assert.deepEqual(h.requests[1].body,{root:'USB0:\\',confirmed:true,expected_count:2});
 assert.equal(h.requests.some(request=>request.action.startsWith('scan/')||request.action==='delete-file'),false);
});

test('reading a game automatically caches its title and cover',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'DriveA:\\Games\\Example\\default.xex',size:600}]);
 library.items[0].categories=['games'];
 h.context.response=request=>request.action==='library/list'?library:request.action==='games/inspect'?measured:request.action==='metadata/lookup'?request.body.online?{title:'Example',artwork_state:'available'}:{state:'not-cached'}:{};
 await h.run('loadGameLibrary()');
 h.run("gameLibraryList.querySelectorAll('.library-copy')[0].querySelectorAll('.game-actions')[0].children[0].click()");await h.settle();
 assert.deepEqual(h.requests.map(request=>request.action),['library/list','games/inspect','metadata/lookup','metadata/lookup','library/list']);
 assert.equal(h.requests[3].body.online,true);
});

test('authoritative empty physical catalogue never resurrects raw auxiliary XEX groups',async()=>{
 const h=harness(true);const raw={path:'DriveA:\\Games\\Example\\unused.xex',size:600,format:'xex'};
 h.context.response=()=>({files:[raw],groups:[{name:'Unused',format:'xex',paths:[raw.path]}],items:[]});
 h.get('games-identify').click();await h.settle();
 assert.equal(h.run('gameLibraryList.children[0].className'),'empty-state');
 assert.equal(h.run('gameLibraryGroups.length'),0);
 assert.equal(h.requests.some(request=>request.action==='games/inspect'),false);
 assert.deepEqual(h.requests[0],{action:'library/list',body:{view:'installs'}});
});

test('bulk identification reads only selected launchers even if a response contains auxiliary files',async()=>{
 const h=harness(true),primary={path:'DriveA:\\Games\\Example\\default.xex',size:600,format:'xex'};
 const library=singleEntryFixture([primary]);
 library.files.push(...Array.from({length:120},(_,i)=>({path:'DriveA:\\Games\\Example\\helper'+i+'.xex',size:600,format:'xex'})));
 library.files.push({path:'DriveA:\\Plugins\\plugin.xex',size:600,format:'xex',inspection:{plugin:true}});
 h.context.response=request=>request.action==='library/list'?library:measured;
 h.get('games-identify').click();await h.settle();
 assert.deepEqual(h.requests.filter(request=>request.action==='games/inspect').map(request=>request.body.path),[primary.path]);
 assert.equal(h.run('gameLibraryList.children.length'),1);
});

test('physical folder categories work before metadata or user labels',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'DriveA:\\Homebrew\\Tool\\tool.xex',size:600}]);
 library.items[0].categories=['homebrew'];h.context.response=()=>library;
 await h.run('loadGameLibrary()');h.run("gameLibraryCategory='homebrew';renderGameLibrary(gameLibraryFiles)");
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Tool');
 h.run("gameLibraryCategory='uncategorized';renderGameLibrary(gameLibraryFiles)");
 assert.equal(h.run('gameLibraryList.children[0].className'),'empty-state');
 assert.equal(h.requests.length,1);
});

test('other launcher picker loads raw inventory only on request and clears on console reset',async()=>{
 const h=harness(true),primary={path:'DriveA:\\Games\\Example\\default.xex',size:600};
 const extra={path:'DriveA:\\Games\\Example\\default_mp.xex',size:600};
 const plugin={path:'DriveA:\\Plugins\\plugin.xex',size:600,inspection:{plugin:true}};
 h.context.response=request=>request.body.view==='installs'?singleEntryFixture([primary]):{files:[primary,extra,plugin]};
 await h.run('loadGameLibrary()');assert.equal(h.requests.length,1);
 const other=h.get('game-library-host').querySelectorAll('.library-other-files')[0];
 other.children[2].click();await h.settle();
 assert.equal(h.requests.length,2);assert.deepEqual(h.requests[1].body,{});
 assert.equal(h.run('gameLibraryOtherResult.children[0].children.length'),1);
 assert.equal(h.run('gameLibraryOtherResult.children[0].value'),extra.path);
 h.run('gameLibraryOtherResult.children[1].click()');await h.settle();
 assert.equal(h.get('library-organize-dialog').open,true);
 assert.equal(h.get('library-organize-path').value,extra.path);
 h.get('library-organize-form').onsubmit({preventDefault(){}});await h.settle();
 assert.equal(h.requests.some(request=>request.action==='library/label'),false);
 assert.match(h.get('notice').textContent,/Give this launch entry a name/);
 h.run('resetGames()');assert.equal(h.run('gameLibraryOtherResult.children.length'),0);
 assert.equal(h.get('library-organize-dialog').open,false);
});

test('older bridge response does not turn a raw file list into game cards',async()=>{
 const h=harness(true);h.context.response=()=>({files:[{path:'DriveA:\\helper.xex',size:600}],groups:[]});
 await h.run('loadGameLibrary()');
 assert.equal(h.run('gameLibraryList.children[0].className'),'empty-state');
 assert.match(h.run('gameLibrarySummary.textContent'),/Restart the updated local bridge/);
});

test('Games storage selector scans the selected root and preserves selection across case-only refreshes',async()=>{
 const h=harness(true),files=[{path:'Store7:\\Games\\First\\default.xex',size:600},{path:'Usb9:\\Games\\Second\\default.xex',size:600}];
 h.context.response=request=>request.action==='scan/start'?{id:'device-scan',state:'completed',found:1,errors:0}:singleEntryFixture(files);
 h.run('syncGameDrives(["Store7:\\\\","Usb9:\\\\"])');
 assert.deepEqual(h.get('games-scan-location').children.map(option=>option.value),['all','Store7:\\','Usb9:\\']);
 await h.run('loadGameLibrary()');
 h.get('games-scan-location').value='Usb9:\\';h.get('games-scan-location').onchange();
 await h.settle();
 assert.equal(h.run('gameLibraryList.children.length'),1);
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Second');
 assert.equal(h.get('game-drive').value,'Usb9:\\');
 assert.deepEqual(h.requests.map(request=>request.action),['library/list','scan/start','library/list']);
 assert.deepEqual(h.requests[1].body.paths,['Usb9:\\']);
 assert.deepEqual(h.requests[2].body,{view:'installs',root:'Usb9:\\'});
 assert.equal(h.requests.some(request=>request.action==='games/inspect'),false);
 h.run('syncGameDrives(["Store7:\\\\","Usb9:\\\\"])');assert.equal(h.get('games-scan-location').value,'Usb9:\\');
 h.run('syncGameDrives(["STORE7:\\\\","USB9:\\\\"])');assert.equal(h.get('games-scan-location').value,'USB9:\\');
 h.run('busy=true;requestLibraryStorageSelection("USB9:\\\\");syncGameDrives(["Store7:\\\\","Usb9:\\\\"]);busy=false;resumeLibraryStorageSelection()');await h.settle();
 assert.equal(h.requests.filter(request=>request.action==='scan/start').at(-1).body.paths[0],'Usb9:\\');
 h.run('syncGameDrives(["Store7:\\\\"])');assert.equal(h.get('games-scan-location').value,'all');
 h.run('resetGames()');assert.deepEqual(h.get('games-scan-location').children.map(option=>option.value),['all']);
});

test('Games library hides USB and service mirrors and scans physical Neighborhood paths once',async()=>{
 const h=harness(true),drives=['HDD:\\','USB:\\','USB0:\\','Nfinite:\\','GAME:\\'];
 const files=drives.map(root=>({path:root+'Games\\Example\\default.xex',size:600}));
 h.run('syncGameDrives(["HDD:\\\\","USB:\\\\","USB0:\\\\","Nfinite:\\\\","GAME:\\\\"])');
 assert.deepEqual(h.get('games-scan-location').children.map(option=>option.value),['all','HDD:\\','USB0:\\']);
 assert.deepEqual(h.get('game-drive').children.map(option=>option.value),drives);
 h.context.response=request=>request.action==='storage/discover'?{drives,storage:{state:'OK'}}:request.action==='scan/start'?{id:'aliases',state:'completed',found:2,errors:0}:singleEntryFixture(files);
 await h.run('loadGameLibrary()');
 assert.equal(h.run('gameLibraryList.children.length'),2);
 assert.equal(h.run('gameLibraryList.querySelectorAll(".library-copy").some(row=>row.dataset.gamePath.startsWith("USB:\\\\"))'),false);
 await h.run("scanGameLibrary('all',false)");
 assert.deepEqual(h.requests.find(request=>request.action==='scan/start').body.paths,['HDD:\\','USB0:\\']);
});

test('each storage selection displays its games, homebrew, stealth and emulators; All restores both roots',async()=>{
 const h=harness(true),files=['HDD:\\','USB0:\\'].flatMap(root=>[
   {path:root+'Games\\Example\\default.xex',size:600},
   {path:root+'Aurora\\Aurora.xex',size:600},
   {path:root+'Nfinite.xex',size:600},
   {path:root+'Snes360\\default.xex',size:600}]);
 const library=singleEntryFixture(files);
 library.items.forEach((item,index)=>{item.categories=[['games','homebrew','stealth','emulators'][index%4]];item.kind=index%4===2?'stealth':'installation';});
 h.run('syncGameDrives(["HDD:\\\\","USB0:\\\\"])');
 h.context.response=request=>request.action==='scan/start'?{id:'device',state:'completed',found:4,errors:0}:library;
 for(const root of ['HDD:\\','USB0:\\']){
   h.get('games-scan-location').value=root;h.get('games-scan-location').onchange();await h.settle();
   assert.equal(h.run('gameLibraryList.children.length'),4);
   assert.equal(h.run('gameLibraryList.querySelectorAll(".library-copy").every(row=>row.dataset.gamePath.startsWith($("games-scan-location").value))'),true);
   for(const category of ['games','homebrew','stealth','emulators']){
     h.context.category=category;h.run('gameLibraryCategory=category;renderGameLibrary(gameLibraryFiles)');
     assert.equal(h.run('gameLibraryList.children.length'),1);
   }
   h.run("gameLibraryCategory='all';renderGameLibrary(gameLibraryFiles)");
 }
 h.get('games-scan-location').value='all';h.get('games-scan-location').onchange();await h.settle();
 assert.equal(h.run('gameLibraryList.children.length'),8);
 assert.equal(h.requests.filter(request=>request.action==='scan/start').length,2);
 assert.equal(h.requests.some(request=>['games/inspect','metadata/lookup','plugins/load','validate'].includes(request.action)),false);
});

test('rapid storage change cancels the previous scan and serially loads the newest root',async()=>{
 const h=harness(true);let release;
 h.run('syncGameDrives(["HDD:\\\\","USB0:\\\\"])');
 h.context.response=request=>{
   if(request.action==='scan/start')return request.body.paths[0]==='HDD:\\'?{id:'hdd',state:'running'}:{id:'usb',state:'completed',found:1,errors:0};
   if(request.action==='scan/step')return new Promise(resolve=>{release=resolve;});
   if(request.action==='scan/cancel')return {state:'cancelled',found:0,errors:0};
   if(request.action==='library/list')return singleEntryFixture([{path:'USB0:\\Games\\Latest\\default.xex',size:600}]);
   throw Error('Unexpected '+request.action);
 };
 h.get('games-scan-location').value='HDD:\\';h.get('games-scan-location').onchange();await new Promise(resolve=>setImmediate(resolve));
 h.get('games-scan-location').value='USB0:\\';h.get('games-scan-location').onchange();
 assert.deepEqual(h.requests.map(request=>request.action),['scan/start','scan/step']);
 release({id:'hdd',state:'running',visited:1,found:0,remaining:1,errors:0});await h.settle();
 assert.deepEqual(h.requests.map(request=>request.action),['scan/start','scan/step','scan/cancel','scan/start','library/list']);
 assert.equal(h.requests[3].body.paths[0],'USB0:\\');
 assert.equal(h.requests[4].body.root,'USB0:\\');
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Latest');
 assert.match(h.get('games-progress').textContent,/USB0/);
});

test('device change during a library response discards stale cards and session reset clears queued selection',async()=>{
 const h=harness(true);let release;
 h.run('syncGameDrives(["HDD:\\\\","USB0:\\\\"])');h.get('games-scan-location').value='HDD:\\';
 h.context.response=()=>new Promise(resolve=>{release=resolve;});
 const loading=h.run('loadGameLibrary()');await new Promise(resolve=>setImmediate(resolve));
 h.get('games-scan-location').value='USB0:\\';
 release(singleEntryFixture([{path:'HDD:\\Games\\Old\\default.xex',size:600}]));await loading;
 assert.equal(h.run('gameLibraryFiles.length'),0);
 h.run('busy=true;requestLibraryStorageSelection("USB0:\\\\");resetCompanion();resetGames();busy=false;resumeLibraryStorageSelection()');
 assert.equal(h.requests.length,1);
});

test('Cancel also discards a queued storage selection without starting another scan',async()=>{
 const h=harness(true);h.run('busy=true;gamesWorkControls(true);requestLibraryStorageSelection("USB0:\\\\")');
 h.get('games-cancel').click();h.run('busy=false;resumeLibraryStorageSelection()');
 assert.deepEqual(h.requests,[]);
 assert.equal(h.run('libraryStorageSelection'),null);
});

test('selected storage scan and identification use only that discovered root',async()=>{
 const h=harness(true),files=[{path:'Store7:\\Games\\First\\default.xex',size:600},{path:'Usb9:\\Games\\Second\\default.xex',size:600}];
 h.run('syncGameDrives(["Store7:\\\\","Usb9:\\\\"])');h.get('plugin-scan-location').value='Usb9:\\';
 h.context.response=request=>request.action==='scan/start'?{id:'scan',state:'completed',found:1,errors:0}:request.action==='library/list'?singleEntryFixture(files):measured;
 h.get('games-scan').click();await h.settle();
 assert.deepEqual(h.requests[0].body.paths,['Usb9:\\']);
 assert.equal(h.requests.some(request=>request.action==='storage/discover'),false);
 assert.deepEqual(h.requests.filter(request=>request.action==='games/inspect').map(request=>request.body.path),[files[1].path]);
});

test('known plugin and stealth hints have no title launches, bulk reads or launch-mode controls',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'DriveA:\\Plugins\\JRPC2.xex',size:600},{path:'DriveA:\\Apps\\xbGuard.xex',size:600}]);
 library.items[0].kind='plugin';library.items[0].categories=['plugins'];library.items[0].name='JRPC2';library.items[0].name_source='known';
 library.items[1].kind='stealth';library.items[1].categories=['stealth'];library.items[1].name='xbGuard';library.items[1].name_source='known';
 h.context.response=()=>library;h.get('games-identify').click();await h.settle();
 assert.equal(h.requests.some(request=>['games/inspect','validate','launch','plugins/load'].includes(request.action)),false);
 assert.equal(h.run('gameLibraryList.querySelectorAll(".library-quick-actions").some(row=>row.children.some(button=>button.textContent==="Launch"))'),false);
 assert.match(h.run('gameLibraryList.children[0].children[2].textContent'),/name hint/);
 h.run("gameLibraryCategory='stealth';renderGameLibrary(gameLibraryFiles)");assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'xbGuard');
 h.run('gameLibraryList.children[0].querySelectorAll(".library-quick-actions")[0].children[1].click()');
 assert.equal(h.get('library-organize-mode').disabled,true);
});

test('known homebrew keeps friendly name and skips community lookup for its shared Title ID',async()=>{
 const h=harness(true),library=singleEntryFixture([{path:'DriveA:\\Homebrew\\Aurora\\Aurora.xex',size:600}]);
 Object.assign(library.items[0],{kind:'installation',categories:['homebrew'],name:'Aurora',name_source:'known',component:{id:'aurora'}});
 h.context.response=request=>request.action==='library/list'?library:measured;
 h.get('games-identify').click();await h.settle();
 assert.equal(h.requests.filter(request=>request.action==='games/inspect').length,1);
 assert.equal(h.requests.some(request=>request.action==='metadata/lookup'),false);
 assert.equal(h.run('gameLibraryList.children[0].children[1].textContent'),'Aurora');
 assert.doesNotMatch(h.run('gameLibraryList.children[0].querySelectorAll(".library-title-info")[0].textContent'),/\.xex/);
});

test('alternate launcher picker excludes known apps outside five-folder scope',async()=>{
 const h=harness(true),inside={path:'DriveA:\\Homebrew\\Tool\\launcher.xex',size:600};
 h.context.response=()=>({files:[inside,{path:'DriveA:\\Aurora.xex',size:600},{path:'DriveA:\\Other\\Games\\default.xex',size:600}],items:[]});
 const other=h.get('game-library-host').querySelectorAll('.library-other-files')[0];other.children[2].click();await h.settle();
 assert.deepEqual(h.run('gameLibraryOtherResult.children[0].children.map(option=>option.value)'),[inside.path]);
});

function executableUploadHarness(){
 const h=harness(true),sha256='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad';
 h.context.file={size:3,slice:()=>({arrayBuffer:async()=>Uint8Array.from([97,98,99]).buffer})};
 h.context.report={sha256,size:3,plugin:true,component:{name:'JRPC2',category:'plugins'},registry:{status:'unknown'},note:'Structural inspection does not prove safety or compatibility.'};
 let phase='staging';
 h.context.response=request=>{
   if(request.action==='transfer/start')return {id:'upload',path:request.body.path,size:3,offset:0,chunk_size:65536,phase,state:'running'};
   if(request.action==='transfer/chunk')return {id:'upload',size:3,offset:3,phase,state:'running'};
   if(request.action==='transfer/approve'){phase='approved';return {id:'upload',phase,state:'running'};}
   if(request.action==='transfer/cancel')return {id:'upload',state:'cancelled',remote_partial_possible:false};
   if(request.action==='transfer/finish'){
     phase=({staging:'checked',approved:'sent',sent:'verified',verified:'finalized'})[phase];
     return {id:'upload',state:phase==='finalized'?'completed':'running',phase,sha256,
             ...(phase==='checked'?{checkpoint:h.context.report,consent:'single-use-confirmation'}:{})};
   }
   throw Error('Unexpected '+request.action);
 };
 return h;
}

test('executable UI shows measured report and confirms before sending approval',async()=>{
 const h=executableUploadHarness();let prompt;
 h.context.window.confirm=message=>{prompt=message;assert.equal(h.requests.filter(request=>request.action==='transfer/finish').length,1);return true;};
 await h.run("runTransfer('upload','DriveA:\\\\Plugins\\\\JRPC2.xex',file)");
 assert.match(prompt,/JRPC2/);assert.match(prompt,/Review: unknown/);assert.match(prompt,/SHA-256: ba7816/);
 assert.deepEqual(h.requests.map(request=>request.action),['transfer/start','transfer/chunk','transfer/finish','transfer/approve','transfer/finish','transfer/finish','transfer/finish']);
 assert.deepEqual(h.requests[3].body,{id:'upload',consent:'single-use-confirmation',confirmed:true});
 assert.match(h.get('transfer-message').textContent,/Completed/);
});

test('executable UI decline or absent confirmation cancels without approval or sending',async()=>{
 for(const confirmation of [undefined,()=>false]){
   const h=executableUploadHarness();h.context.window.confirm=confirmation;
   await h.run("runTransfer('upload','DriveA:\\\\Plugins\\\\JRPC2.xex',file)");
   assert.deepEqual(h.requests.map(request=>request.action),['transfer/start','transfer/chunk','transfer/finish','transfer/cancel']);
   assert.match(h.get('transfer-message').textContent,/before console write/);
 }
});

test('executable UI fails closed on missing, inconsistent or rejected checkpoint reports',async()=>{
 for(const fault of ['missing','digest','revoked']){
   const h=executableUploadHarness();h.context.window.confirm=()=>{throw Error('Must not prompt for an invalid report');};
   if(fault==='missing')h.context.report=null;
   if(fault==='digest')h.context.report.sha256='b'.repeat(64);
   if(fault==='revoked')h.context.report.registry.status='revoked';
   await assert.rejects(h.run("runTransfer('upload','DriveA:\\\\Plugins\\\\JRPC2.xex',file)"),/checkpoint report missing or inconsistent/);
   assert.equal(h.requests.some(request=>request.action==='transfer/approve'),false);
   assert.equal(h.requests.filter(request=>request.action==='transfer/finish').length,1);
 }
});

test('friendly transfer error retains safe technical details in copied report',async()=>{
 const h=harness(true);
 h.context.fetch=async()=>({ok:false,status:400,json:async()=>({error:'long internal explanation',recovery_required:true,diagnostic:{code:'TRANSFER_CREATE_FAILED',support_code:'NB-T01',reason:'The upload could not finish sending.',hint:'Check console recovery before reconnecting.',stage:'transfer-create',phase:'sending',offset:1024,architecture:'x86',hresult:'0x82DA0101',secret:'DO_NOT_COPY'}})});
 let failure;try{await h.run("api('transfer/finish',{id:'fixture'})");}catch(error){failure=error;}
 assert.match(failure.message,/NB-T01/);assert.doesNotMatch(failure.message,/0x82DA0101|internal explanation/);
 h.context.failure=failure;h.run('showConnectionDiagnostic(failure)');
 const report=h.get('connection-error-report').value;
 assert.match(report,/Support: NB-T01/);assert.match(report,/HRESULT: 0x82DA0101/);
 assert.match(report,/Phase: sending/);assert.match(report,/Byte offset: 1024/);assert.doesNotMatch(report,/DO_NOT_COPY/);
});

