<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NORD · 16 位色彩评测</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:36px 18px 64px;max-width:990px;background:#f6f5f1;color:#222623;font:15px/1.65 system-ui,sans-serif}header,section{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}b{letter-spacing:.16em}header{border-bottom:1px solid #bbb;padding-bottom:16px}a{color:#305952}h1{font-size:clamp(25px,5vw,40px);line-height:1.24;margin:35px 0 8px}p{color:#545b58;max-width:76ch}h2{font-size:19px;margin:26px 0 10px}select{border:1px solid #cdcfc9;padding:8px;border-radius:7px;background:white;color:inherit;font:inherit}
article{background:#fff;border:1px solid #e5e2d9;border-radius:12px;overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px;text-align:right;white-space:nowrap}th,td{padding:11px 12px;border-bottom:1px solid #eee}th:first-child,td:first-child{position:sticky;left:0;text-align:left;background:white}th{font-size:13px;color:#63675e}td.ok{color:#006848;background:#e5f4ea}tr.sel td{font-weight:650;background:#edefee}tr.sel td.ok{background:#dcf4e6}small{color:#696d6b}#status{color:#954317}footer{margin-top:30px;border-top:1px solid #ccc} @media(max-width:600px){td,th{padding:9px 7px;font-size:12px}body{padding:20px 12px}section{margin:18px 0 10px}section h2{margin:0}select{font-size:13px}}
</style>
<header><b>NORD</b><span>色彩评测　/　16 BIT</span></header>
<h1 id="status"></h1><p id="summary"></p>
<section><select id="mode" aria-label="逐张比较的模式"></select><select id="units" aria-label="误差单位"><option>量程归一化 %</option><option>原始误差</option></select></section>
<main></main>
<footer><h2>如何读表</h2>
<p>绿色表示严格低于 1%。按未舍入值判定。ΔE₀₀、等明度 ΔE₀₀、明度与彩度的参考量程为 100，色相角为 180°。每张照片先取区域平均，再按照片等权平均。只有空间模式和提供的浏览器导出纳入验收，其他行作对照。</p>
<p>色块测试先汇总局部输入再调色。浏览器测试先解码、逐像素调色、导出，再汇总相同位置。两者处理顺序不同。3FR 采用 4 × 4 合并显影，FFF 使用 16 位预览层。两者均可借助文件自带预览。普通 16 位 PNG 没有这层信息。</p>
<p>使用<a href="https://www.hasselblad.com/learn/sample-images/x-system/">哈苏 X 系列官网</a>另行发布的 JPEG 评分。13 张照片也用于开发时选择参数，不能据此推断新场景或其他相机的精度。<a href="https://github.com/Ed4ward/nord/tree/main/research/bench">方法、来源与复算</a></p></footer>
<script>
const report=__REPORT__,labels=__LABELS__;
const $=id=>document.getElementById(id),modes=Object.keys(report.groups[0].raw);
const primary=modes.at(-1);
for(const key of modes)$('mode').add(new Option(labels[key],key));
$('mode').value=primary;
$('status').textContent=report.passed?'所有项目均低于 1%':'尚未达到全部低于 1% 的目标';
const wins=report.photos.filter(r=>r.raw[primary][0]<r.raw.lut8[0]).length;
$('summary').textContent=labels[primary]+'与 8 位 LUT 比较，13 张照片中有 '+wins+' 张综合色差下降。固定 64,563 个区域，其中 12,827 个用于色相角统计。'+(report.regressions.length?'检测到回归，请查看 JSON。':'');
function update(){
 const mode=$('mode').value,pct=!$('units').selectedIndex;
 const head='<article><table><thead><tr><th>输入 / 模式</th><th>ΔE₀₀</th><th>等明度 ΔE₀₀</th><th>|ΔL*|</th><th>|ΔC*|</th><th>色相'+(pct?'':' °')+'</th></tr></thead><tbody>';
 const end='</tbody></table></article>';
 function row(r,key,label,sel){
  return '<tr class="'+(sel?'sel':'')+'"><td>'+label+'</td>'+r[pct?'percent':'raw'][key].map((v,i)=>'<td class="'+(r.percent[key][i]<1?'ok':'')+'">'+v.toFixed(3)+(pct?'%':'')+'</td>').join('')+'</tr>';
 }
 document.querySelector('main').innerHTML=report.groups.map(g=>'<h2>'+g.name+'　<small>'+g.n.toLocaleString()+' 个区域</small></h2>'+head+modes.map(k=>row(g,k,labels[k],k===mode)).join('')+end).join('')+'<h2>逐张误差 · '+labels[mode]+'</h2>'+head+report.photos.map(p=>row(p,mode,p.name,false)).join('')+end;
}
$('units').onchange=$('mode').onchange=update;update();
</script></html>
