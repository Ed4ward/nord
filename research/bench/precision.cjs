// stdin records contain source measurements only. No filenames, JPEG targets or photo IDs.
const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../../index.html','utf8');
const start=html.indexOf('const profile='),end=html.indexOf('function histogram(',start);
assert(start>0&&end>start);
const {defaults,table,interpolate16,spatial16}=new Function(
 html.slice(start,end)+'\nreturn {defaults,table,interpolate16,spatial16}'
)();
const lut=table({...defaults,look:8,mix:100});
const input=fs.readFileSync(0);
assert.equal(input.length%20,0);
const output=Buffer.alloc(input.length/20*18);
const rgb=new Float64Array(9);
for(let offset=0,n=0;offset<input.length;offset+=20){
 const get=k=>input.readUInt16LE(offset+2*k);
 const r=get(0)/257,g=get(1)/257,b=get(2)/257,kind=get(9);
 assert(kind===1||kind===2);
 const center=[get(6),get(7),get(8)];
 interpolate16(lut,r,g,b,rgb,0);
 spatial16(lut,r,g,b,kind,...center,...center,rgb,3);
 spatial16(lut,r,g,b,kind,get(3),get(4),get(5),...center,rgb,6);
 for(const v of rgb){
  assert(Number.isFinite(v)&&v>=0&&v<=255.000001);
  output.writeUInt16LE(Math.round(v*257),n);n+=2;
 }
}
process.stdout.write(output);
