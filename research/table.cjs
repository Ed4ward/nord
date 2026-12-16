// Evaluate the same source as the browser with one held-out fit substituted.
const fs = require('node:fs');
const [look, model] = JSON.parse(fs.readFileSync(0, 'utf8'));
const html = fs.readFileSync('../index.html', 'utf8');
const start = html.indexOf('const profile=');
const end = html.indexOf('const cell=', start);
if (start < 0 || end < 0) throw new Error('Cannot find the NORD transform');
let source = html.slice(start, end);
if (model) {
  const key = {5:'daylight', 6:'filmResponse', 7:'cameraResponse'}[look];
  source = source.replace(new RegExp('const ' + key + '=.*?;'), 'const ' + key + '=model;');
}
const create = new Function('look', 'model', source +
  'return table({...defaults, look, mix:initialMix(look)});');
process.stdout.write(Buffer.from(create(look, model).buffer));
