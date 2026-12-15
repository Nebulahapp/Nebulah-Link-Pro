const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const source=fs.readFileSync(require('node:path').join(__dirname,'../dist/companion.js'),'utf8');
const hashing=source.slice(source.indexOf('class FileHash'),source.indexOf('let transferCancel'));
test('LAN-compatible incremental SHA-256 matches standard vectors and chunk boundaries',()=>{
 const context=vm.createContext({Uint32Array,Uint8Array,DataView});vm.runInContext(hashing+';globalThis.FileHash=FileHash',context);
 for(const size of [0,1,3,55,56,63,64,65,65536,1000000]){
  const bytes=Buffer.alloc(size);for(let i=0;i<size;i++)bytes[i]=i%251;
  const hash=new context.FileHash();for(let i=0;i<size;i+=997)hash.update(bytes.subarray(i,i+997));
  assert.equal(hash.hex(),crypto.createHash('sha256').update(bytes).digest('hex'));
 }
});

