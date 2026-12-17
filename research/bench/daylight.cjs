// Validate the actual browser interpolator. Each job contains only RGB inputs,
// image statistics and a model trained outside the test group.
const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../../index.html','utf8');
const start=html.indexOf('const profile='),end=html.indexOf('function histogram(',start);
assert(start>0&&end>start);
const engine=(legacy)=>new Function('legacy',html.slice(start,end)
 .replace(/const daylight=.*?;/,'const daylight=legacy;')+
 '\nreturn {defaults,table,apply,dayModel}') (legacy);
const jobs=JSON.parse(fs.readFileSync(0,'utf8'));
const results=[];
for(const {pixels,scene,model,legacy,check,protect} of jobs){
 const {defaults,table,apply,dayModel}=engine(legacy);
 if(check)assert.deepEqual(dayModel,model,'Refit does not match the published coefficients');
 const p={...defaults,look:5,mix:100,scene,protect,dayModel:model};
 const lut=table(p);
 assert(lut.every(v=>Number.isFinite(v)&&v>=0&&v<=255));
 const rgba=Uint8ClampedArray.from(pixels.flatMap(rgb=>[...rgb,255]));
 if(scene){
  const ramp=Uint8ClampedArray.from({length:1024},(_,i)=>i%4===3?255:i>>2);
  apply(ramp,lut);
  for(let i=0;i<1024;i+=4){
   assert(Math.max(...ramp.slice(i,i+3))-Math.min(...ramp.slice(i,i+3))<=1);
   if(i)assert(ramp[i+1]>=ramp[i-3],'reversed gray ramp');
  }
  if(check){
   const zero=rgba.slice();apply(zero,table({...p,mix:0}));assert.deepEqual(zero,rgba);
  }
 }
 apply(rgba,lut);
 results.push(pixels.map((_,i)=>Array.from(rgba.slice(4*i,4*i+3))));
}
process.stdout.write(JSON.stringify(results));
