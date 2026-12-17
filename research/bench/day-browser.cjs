// Optional end-to-end check on the original sRGB source crops. Load only the
// corresponding fold model, then use the ordinary preview and download UI.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const [inputs,report,outputs]=process.argv.slice(2);
assert(outputs,'Pass input directory, daylight.json, empty export directory');
fs.mkdirSync(outputs,{recursive:true});assert(!fs.readdirSync(outputs).length);
const results=JSON.parse(fs.readFileSync(report,'utf8'));
const scenes={...require('./day-scenes.json'),...require('./day-extra.json')};
(async()=>{
 const b=await chromium.launch(process.env.NORD_CHROME?{channel:'chrome'}:{});
 try{
  const page=await b.newPage({viewport:{width:1440,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route(/^https?:/,r=>r.abort());
  await page.goto(pathToFileURL(path.resolve(__dirname,'../../index.html')).href);
  await page.waitForFunction(()=>source&&!loading);
  const groups=[[14,15,16],[17,18],[21],[22],[23],[24],[1,2,3,7,8,9,10,11,12,13,28]];
  for(const [k,group] of groups.entries()){
   const model=k<6?results.history['scene['+k+']'].model:results.model;
   await page.evaluate(q=>{dayModel.splice(0,dayModel.length,...q)},model);
   for(const i of group){
    await page.setInputFiles('#file',path.join(inputs,i+'.png'));
    await page.waitForFunction(i=>filename===i+'.png'&&!loading,i);
    // Reproduce b54e369 without the later cross-brand adjustment.
    const v=await page.evaluate(()=>{source.dayScene=source.dayScene.slice(0,4);return source.dayScene});
    assert(v.every((z,j)=>Math.abs(z-scenes[i][j])<.003),'Source statistics changed '+i);
    await page.click('#pairTab');await page.click('#day');
    await page.selectOption('#dayMode',k===6?'protect':'auto');
    await page.waitForFunction(()=>!raf);
    assert.deepEqual(await page.evaluate(()=>[state.look,state.mix,state.adapt,state.protect]),[5,100,true,k===6]);
    await page.click('#save');await page.selectOption('#format','png');
    const download=page.waitForEvent('download');
    await page.click('#download');
    const file=await download;await file.saveAs(path.join(outputs,i+'.png'));await file.delete();
    assert.deepEqual(errors,[]);console.log(i,file.suggestedFilename());
   }
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
