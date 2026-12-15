'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../dist/iso.js','utf8');
const inspect=vm.runInNewContext(source+';localIso.inspect');

function disc(base=0,launcher='default.xex'){
  const pieces=[],magic=Buffer.from('MICROSOFT*XBOX*MEDIA');
  const descriptor=Buffer.alloc(28);magic.copy(descriptor);descriptor.writeUInt32LE(40,20);
  const name=Buffer.from(launcher),root=Buffer.alloc(14+name.length);
  root.writeUInt32LE(50,4);root.writeUInt32LE(0x200,8);root[13]=name.length;name.copy(root,14);
  descriptor.writeUInt32LE(root.length,24);
  const xex=Buffer.alloc(0x200);xex.write('XEX2');xex.writeUInt32BE(1,0x14);
  xex.writeUInt32BE(0x00040006,0x18);xex.writeUInt32BE(0x100,0x1c);
  xex.writeUInt32BE(0x08FEF3C1,0x100);xex.writeUInt32BE(0x4D530805,0x10c);
  xex[0x112]=1;xex[0x113]=2;
  pieces.push([base+32*2048,descriptor],[base+40*2048,root],[base+50*2048,xex]);
  let bytesRead=0;
  const file={name:'Local.iso',size:base+50*2048+xex.length,
    slice(start,end){const bytes=Buffer.alloc(end-start);bytesRead+=bytes.length;
      for(const [offset,part] of pieces){const first=Math.max(start,offset),last=Math.min(end,offset+part.length);
        if(first<last)part.copy(bytes,first-start,first-offset,last-offset);}
      return {arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.length)};
    }};
  return {file,xex,get bytesRead(){return bytesRead}};
}

test('local ISO inspection reads bounded slices and XEX identity',async()=>{
  const fixture=disc(),value=await inspect(fixture.file);
  assert.equal(value.titleId,'4D530805');assert.equal(value.mediaId,'08FEF3C1');
  assert.equal(value.disc,1);assert.equal(value.discCount,2);
  assert.equal(value.partitionOffset,0);assert(fixture.bytesRead<65536);
});
test('XGD3 partition is found without reading preceding image bytes',async()=>{
  const fixture=disc(0x02080000),value=await inspect(fixture.file);
  assert.equal(value.partitionOffset,0x02080000);assert(fixture.bytesRead<65536);
});
test('original Xbox, missing metadata and incomplete files are not identified as games',async()=>{
  await assert.rejects(inspect(disc(0,'default.xbe').file),/Original Xbox/);
  const corrupt=disc();corrupt.xex.writeUInt32BE(129,0x14);
  await assert.rejects(inspect(corrupt.file),/optional headers/);
  await assert.rejects(inspect({size:10,name:'short.iso'}),/complete local/);
});

