const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const nodes=new Map();
const context={$:id=>{if(!nodes.has(id))nodes.set(id,{});return nodes.get(id);}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../dist/discover.js'),'utf8'),context);

test('IGDB suggestions match only game install names, without granting identity',()=>{
  vm.runInNewContext("discoverInstalls=[{name:'Call of Duty 4 Modern Warfare',kind:'installation'},{name:'Call of Duty Modern Warfare 2',kind:'installation'}]",context);
  assert.equal(context.discoverMatches('Call of Duty 4: Modern Warfare').length,1);
  assert.equal(context.discoverMatches('Call of Duty 4 Remastered').length,0);
  assert.equal(context.discoverMatches('').length,0);
});

