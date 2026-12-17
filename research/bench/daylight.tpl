<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NORD · 相机与手机评测</title>
<style>
*{box-sizing:border-box}body{font:15px/1.7 system-ui,sans-serif;background:#f6f5f1;color:#222823;margin:auto;max-width:1000px;padding:30px 18px 60px}header,nav{display:flex;align-items:center;flex-wrap:wrap;gap:10px;justify-content:space-between}header{border-bottom:1px solid #c6c6be;padding-bottom:14px}header b{letter-spacing:.18em}h1{font-size:clamp(24px,5vw,38px);line-height:1.3;margin:30px 0 12px}h2{font-size:19px;margin:28px 0 8px}p{max-width:78ch;color:#555e56}a{color:#275746}article{border:1px solid #e1dfd6;background:white;border-radius:13px;overflow:auto}select{border:1px solid #cdcfc9;padding:8px;border-radius:7px;background:white;color:inherit;font:inherit}table{font-variant-numeric:tabular-nums;border-collapse:collapse;white-space:nowrap;width:100%;text-align:right;font-size:14px}th,td{padding:10px 11px;border-bottom:1px solid #eee}th:first-child,td:first-child{position:sticky;left:0;background:white;text-align:left}th{color:#676e66;font-size:13px}tr.current td{font-weight:650;background:#eff2ee}td.ok,tr.current td.ok{color:#006547;background:#e0f5e6}#gate{color:#954317}footer{margin-top:24px;border-top:1px solid #c6c6be}small{color:#555e56}@media(max-width:620px){body{padding:14px 12px 40px}td,th{padding:9px 6px;font-size:12px}select{font-size:13px}}
</style>
<header><b>NORD</b><a href="https://ed4ward.github.io/nord/">打开调色工具 ↗</a></header>
<h1>相机与手机 · 无机内预览</h1>
<strong id="gate"></strong>
<p>20 对同场景照片，共 1,918 个区域。输入仅含富士或 OPPO 的照片和从中计算的明暗统计。哈苏成片用于训练折拟合及留出折评分。调色时不读取目标照片、文件名或机型。</p>
<nav><select aria-label="评测集合" id="suite"><option>日光 · 9 对</option><option>人像与近景 · 11 对</option></select><select id="units" aria-label="误差单位"><option>量程归一化 %</option><option>原始误差</option></select></nav>
<section id="comparison"></section>
<h2>按照片和场景查看</h2><nav><select aria-label="逐张评测方式" id="mode"></select><select aria-label="汇总方法" id="level"><option value="groups">按场景</option><option value="photos">按照片</option></select></nav>
<p id="hint"></p><section id="detail"></section>
<footer><h2>验收方法</h2>
<p>绿色表示未舍入误差严格小于 1%。ΔE₀₀、等明度 ΔE₀₀、L* 与 C* 以 100 为参考量程，色相以 180° 为参考。输入和参照的 C* 均不低于 10 时才统计色相。先在照片内平均，再按组内照片和场景组等权计算。</p>
<p>日光场景的旧版和新版分别重新拟合。按场景留出时，测试组不参与该轮拟合和参数排名。按设备留出时，用另一种设备的样本训练。整图导出使用对应场景留出参数，经浏览器处理后重新取样。全量拟合只作诊断。</p>
<p>人像和近景未参与系数拟合，开发时参考了这些结果设计保护规则。日光与额外检查都属于开发评测。没有检验其他手机品牌、夜景或不同光源的泛化。</p>
<a href="https://github.com/Ed4ward/nord/tree/main/research/bench">查看数据来源与复算命令 ↗</a></footer>
<script>
const report=__REPORT__;
const $=id=>document.getElementById(id),labels={source:'原图',fixed:'旧日光 · 场景留出',scene:'自适应 · 场景留出',fixedDevice:'旧日光 · 设备留出',device:'自适应 · 设备留出',refit:'全量拟合 · 诊断',protect:'保留明度',browser:'浏览器 PNG'};
$('gate').textContent=(report.passed?'严格 1% 目标已通过':'尚未达到所有项低于 1% 的目标')+(report.regressions.length?' · 检测到回退':' · 回归检查通过');
function show(reset){
 const extra=$('suite').selectedIndex===1,pct=!$('units').selectedIndex,d=extra?report.stress:report;
 const keys=Object.keys(d.devices[0].percent),label=k=>extra&&k==='scene'?'日光自适应':extra&&k==='fixed'?'旧日光':labels[k];
 if(reset){$('mode').replaceChildren(...keys.map(k=>new Option(label(k),k)));$('mode').value=extra?'protect':'scene'}
 const mode=$('mode').value;
 function row(item,k,title){
  return '<tr class="'+(k===mode?'current':'')+'"><td>'+title+'</td>'+item[pct?'percent':'raw'][k].map((v,j)=>'<td class="'+(item.percent[k][j]<1?'ok':'')+'">'+v.toFixed(3)+(pct?'%':'')+'</td>').join('')+'</tr>';
 }
 function table(rows){return '<article><table><thead><tr><th>对象</th><th>ΔE₀₀</th><th>等明度 ΔE₀₀</th><th>|ΔL*|</th><th>|ΔC*|</th><th>色相'+(pct?'':' °')+'</th></tr></thead><tbody>'+rows+'</tbody></table></article>'}
 $('comparison').innerHTML=(extra?d.devices:[d.total,...d.devices]).map(g=>'<h2>'+g.name+'　<small>'+g.n+' 个区域 · '+g.hue+' 个色相样本</small></h2>'+table(keys.map(k=>row(g,k,label(k))).join(''))).join('');
 $('hint').textContent=extra?'1–13 为富士人像，28 为 OPPO 近景。整图导出使用「保留明度」。':'14–18 为富士，21–24 为 OPPO。整图导出使用场景留出模型。';
 $('detail').innerHTML=table(d[$('level').value].map(g=>row(g,mode,g.name)).join(''));
}
$('suite').onchange=()=>show(true);
$('mode').onchange=$('units').onchange=$('level').onchange=()=>show(false);show(true);
</script></html>
