// Exercise the shipping LUT builder and interpolator, without browser or network I/O.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const html = fs.readFileSync(__dirname + '/../../index.html', 'utf8');
const start = html.indexOf('const profile=');
const end = html.indexOf('function histogram(', start);
assert(start > 0 && end > start, 'Cannot find the production LUT engine');
const {table, defaults, apply, N} = new Function(
  html.slice(start, end) + '\nreturn {table, defaults, apply, N}'
)();
const look = Number(process.argv[2]);
const state = {...defaults, look, mix:100};
const lut = table(state);
assert.equal(lut.length, 3*N**3);
assert(lut.every(x=>Number.isFinite(x) && x>=0 && x<=255), 'Invalid LUT value');
const gray = Uint8ClampedArray.from({length:256*4}, (_,i)=>Math.floor(i/4));
apply(gray,lut);
for(let i=0;i<gray.length;i+=4) {
  if(i) assert(gray[i+1]>=gray[i-3], 'Reversed gray ramp');
  assert(Math.abs(gray[i]-gray[i+1])<=1 && Math.abs(gray[i+1]-gray[i+2])<=1, 'Gray cast');
}
const input = new Uint8ClampedArray(fs.readFileSync(0));
const zero = input.slice();
apply(zero,table({...state,mix:0}));
assert.deepEqual(zero,input,'0% mix must preserve input');
apply(input,lut);
process.stdout.write(input);
