const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {test}=require('node:test');

function context(api){
  const elements=new Map();
  const get=id=>{if(!elements.has(id))elements.set(id,{});return elements.get(id);};
  const sandbox={document:{createElement:()=>({}),querySelector:()=>({append(){}})},$:get,
    api,connected:true,task:fn=>fn(),runTransfer:async()=>({state:'completed'}),decodeBytes:()=>new Uint8Array(),File:class {}};
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync('dist/folder_transfer.js','utf8'),sandbox);
  return sandbox;
}
test('folder upload rejects traversal, collisions and oversized totals before writes',()=>{
  const s=context(async()=>{throw Error('unexpected bridge call')});
  const manifest=path=>vm.runInContext('uploadManifest',s)([{webkitRelativePath:path,size:1}]);
  assert.throws(()=>manifest('Games/../evil.xex'),/unsupported/);
  assert.throws(()=>manifest('Games/bad name.xex'),/32-character/);
  assert.throws(()=>vm.runInContext('uploadManifest',s)([
    {webkitRelativePath:'Games/Title.xex',size:1},{webkitRelativePath:'Games/title.xex',size:1}]),/collision/);
  assert.throws(()=>vm.runInContext('uploadManifest',s)([{webkitRelativePath:'Games/a.xex',size:129*1024*1024}]),/128 MiB/);
  assert.equal(manifest('Games/Title.xex').length,1);
});
test('console folder walk refuses incomplete listings and excessive depth',async()=>{
  const s=context(async()=>({files:[],listing:{truncated:true}}));
  await assert.rejects(vm.runInContext('consoleManifest',s)('USB0:\\Games\\'),/incomplete/);
  s.api=async()=>({files:[{name:'sub',directory:true,size:0}],listing:{truncated:false,rejected:0}});
  await assert.rejects(vm.runInContext('consoleManifest',s)('USB0:\\Games\\'),/depth limit/);
});

