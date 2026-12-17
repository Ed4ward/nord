// Deterministic 16-bit PNG test, with independent row-filter and CRC implementations.
const assert=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib');
const html=fs.readFileSync(__dirname+'/../../index.html','utf8');
const code=html.slice(html.indexOf('const profile='),html.indexOf('function histogram('))
 +html.slice(html.indexOf('function ensure('),html.indexOf('async function load(item)'));
const {read16,write16,prepare16,state,render16}=new Function(
 'const compact={matches:false},tick=()=>Promise.resolve(),$=()=>({});function dehaze(){}\n'
 +code+'\nreturn {read16,write16,prepare16,state,render16}')();
function chunk(type,bytes){
 const body=Buffer.concat([Buffer.from(type),bytes]),record=Buffer.alloc(bytes.length+12);
 record.writeUInt32BE(bytes.length);body.copy(record,4);record.writeUInt32BE(zlib.crc32(body),record.length-4);
 return record;
}
function make(step,extra=0){
 const w=521,h=9,header=Buffer.alloc(13);
 header.writeUInt32BE(w);header.writeUInt32BE(h,4);header[8]=16;header[9]=step===6?2:6;
 const data=new Uint16Array(h*w*4),bytes=Buffer.alloc(h*(w*step+1)+extra);
 let previous=Buffer.alloc(w*step);
 for(let y=0;y<h;y++){
  const row=Buffer.alloc(w*step),start=y*(row.length+1);
  for(let x=0;x<w;x++){
   for(let c=0;c<4;c++){
    const v=(x*1009+y*3001+c*37)&65535;
    data[4*(y*w+x)+c]=c===3&&step===6?65535:v;
    if(c*2<step)row.writeUInt16BE(v,x*step+2*c);
   }
  }
  bytes[start]=y%5;
  for(let i=0;i<row.length;i++){
   const a=row[i-step]||0,b=previous[i],c=previous[i-step]||0;
   const p=a+b-c,best=[a,b,c].reduce((u,v)=>Math.abs(p-v)<Math.abs(p-u)?v:u);
   bytes[start+1+i]=row[i]-[0,a,b,Math.floor((a+b)/2),best][y%5];
  }
  previous=row;
 }
 const z=zlib.deflateSync(bytes);
 const file=new File([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',header),
  chunk('IDAT',z.subarray(0,3)),chunk('IDAT',z.subarray(3)),chunk('IEND',Buffer.alloc(0))],'input.png');
 return {data,file};
}
(async()=>{
 state.look=9;
 for(const step of [6,8]){
  const {file,data}=make(step),im=await read16(file);
  assert.deepEqual(im.data,data);
  await prepare16(im);
  state.mix=0;
  const original=await read16(await write16(im,null));
  assert.deepEqual(original.data,data);
  state.mix=100;
  const processed=await read16(await write16(im,null));
  const view=render16(im,im.w,im.h,0,im.h,null);
  assert.deepEqual(processed.data,Uint16Array.from(view,v=>Math.round(v*257)));
  assert(processed.data.some((v,j)=>j%4!==3&&v%257&&v!==data[j]));
  for(let j=3;j<data.length;j+=4)assert.equal(processed.data[j],data[j]);
  const corrupt=new Uint8Array(await file.arrayBuffer());corrupt[45]^=1;
  await assert.rejects(read16(new Blob([corrupt])));
  await assert.rejects(read16(make(step,1).file));
 }
 const patch=async color=>{
  const p={w:9,h:9,data:new Uint16Array(9*9*4),kind:0};
  for(let i=0;i<81;i++)p.data.set([...(i===40?[26000,26000,26000]:color),65535],i*4);
  await prepare16(p);return p.adjusted.slice(120,123);
 };
 assert.notDeepEqual(await patch([26000,26000,26000]),await patch([32000,20500,26000]));
 console.log('PNG16 RGB/RGBA, filters 0–4, CRC, stream bounds, identity, alpha and spatial response OK');
})().catch(e=>{console.error(e);process.exitCode=1});
