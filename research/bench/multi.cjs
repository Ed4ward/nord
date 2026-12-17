// No IDs, brand metadata or references in the rendering job.
const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../../index.html','utf8');
const start=html.indexOf('const profile='),end=html.indexOf('function histogram(',start);
assert(start>0&&end>start);
const {table,defaults,apply,multiProfile}=new Function(html.slice(start,end)+
 '\nreturn {table,defaults,apply,multiProfile}')();
const {jobs,check}=JSON.parse(fs.readFileSync(0,'utf8'));
if(check)assert.deepEqual(multiProfile,check,'Candidate differs from published profile');
const result=[];
for(const {pixels,scene,protect,profiles,model} of jobs){
 const rgba=Uint8ClampedArray.from(pixels.flatMap(v=>[...v,255]));
 assert.equal(scene.length,5);
 const rendered=[];
 for(const profile of profiles){
  const p={...defaults,look:5,mix:100,scene,protect,multiProfile:profile,dayModel:model};
  const lut=table(p);
  assert(lut.every(v=>Number.isFinite(v)&&v>=0&&v<=255));
  const out=rgba.slice();
  apply(out,lut);
  rendered.push(pixels.map((_,i)=>Array.from(out.slice(i*4,i*4+3))));
 }
 if(check){
  const p={...defaults,look:5,scene,protect,dayModel:model};
  const zero=rgba.slice();apply(zero,table({...p,mix:0}));assert.deepEqual(zero,rgba);
  const ramp=Uint8ClampedArray.from({length:1024},(_,i)=>i%4===3?255:i>>2);
  apply(ramp,table({...p,mix:100}));
  for(let j=0;j<ramp.length;j+=4){
   assert(Math.max(...ramp.slice(j,j+3))-Math.min(...ramp.slice(j,j+3))<=1);
   if(j)assert(ramp[j+1]>=ramp[j-3]);
  }
 }
 result.push(rendered);
}
process.stdout.write(JSON.stringify(result));
