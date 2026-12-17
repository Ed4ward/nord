// Optional browser integration run. The caller supplies original files locally.
// usage: node research/bench/exports.cjs /path/to/raw /path/to/empty-directory
const {chromium}=require('playwright');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const [source,dest]=process.argv.slice(2);
assert(source&&dest,'Specify RAW and export directories');
fs.mkdirSync(dest,{recursive:true});
assert(!fs.readdirSync(dest).length,'Use an empty directory');
(async()=>{
 const browser=await chromium.launch(process.env.NORD_CHROME?{channel:'chrome'}:{});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:900}});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  await page.route(/^https?:/,route=>route.abort());
  page.setDefaultTimeout(90000);
  await page.goto(pathToFileURL(path.resolve(__dirname,'../../index.html')).href);
  await page.waitForFunction(()=>source&&!loading);
  for(const {id,raw} of require('./sources.json')){
   const basename=path.basename(new URL(raw).pathname);
   const file=[basename,id+path.extname(basename)].map(s=>path.join(source,s)).find(f=>fs.existsSync(f));
   assert(file,'Missing '+basename);
   await page.setInputFiles('#file',file);
   await page.waitForFunction(()=>!loading);
   assert.deepEqual(await page.evaluate(()=>[filename,state.look,state.mix]),[path.basename(file),9,100]);
   await page.click('#save');
   assert(await page.locator('#cube').isDisabled());
   await page.selectOption('#format','png16');
   const event=page.waitForEvent('download');
   await page.click('#download');
   const d=await event;
   await d.saveAs(path.join(dest,'real'+id+'.png'));
   await d.delete();
   assert.deepEqual(errors,[]);
   console.log(id,basename);
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
