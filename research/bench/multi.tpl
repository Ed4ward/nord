<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NORD · 跨品牌评测</title>
<style>
*{box-sizing:border-box}body{font:15px/1.7 system-ui,sans-serif;background:#f6f5f1;color:#222823;margin:auto;max-width:1000px;padding:30px 18px 60px}header,nav{display:flex;align-items:center;flex-wrap:wrap;gap:10px;justify-content:space-between}header{border-bottom:1px solid #c6c6be;padding-bottom:14px}header b{letter-spacing:.18em}h1{font-size:clamp(24px,5vw,38px);line-height:1.3;margin:30px 0 12px}h2{font-size:19px;margin:28px 0 8px}p{max-width:78ch;color:#555e56}a{color:#275746}article{border:1px solid #e1dfd6;background:white;border-radius:13px;overflow:auto}select{border:1px solid #cdcfc9;padding:8px;border-radius:7px;background:white;color:inherit;font:inherit}table{font-variant-numeric:tabular-nums;border-collapse:collapse;white-space:nowrap;width:100%;text-align:right;font-size:14px}th,td{padding:10px 11px;border-bottom:1px solid #eee}th:first-child,td:first-child{position:sticky;left:0;background:white;text-align:left}th{color:#676e66;font-size:13px}tr.current td{font-weight:650;background:#eff2ee}td.ok,tr.current td.ok{color:#006547;background:#e0f5e6}#gate{color:#954317}footer{margin-top:24px;border-top:1px solid #c6c6be}small{color:#555e56}@media(max-width:620px){body{padding:14px 12px 40px}td,th{padding:9px 6px;font-size:12px}select{font-size:13px}}
</style>
<header><b>NORD</b><a href="https://ed4ward.github.io/nord/">打开调色工具 ↗</a></header>
<h1>跨品牌对拍 · 7 个品牌</h1>
<strong id="gate"></strong>
<p>新增 25 对样片，来自 6 个来源，共 4,744 个区域。旧版和新版都只读取待处理照片。新版每轮留出整个来源，其余来源用于选择参数。原有 20 对照片单独复查。</p>
<nav><select id="suite" aria-label="照片集合"><option>新增 · 25 对</option><option>旧日光 · 9 对</option><option>旧人像与近景 · 11 对</option></select><select id="units" aria-label="误差单位"><option>量程归一化 %</option><option>原始误差</option></select></nav>
<section id="summary"></section>
<h2>分项误差</h2>
<nav><select id="level" aria-label="分组"><option value="brands">按输入品牌</option><option value="sources">按来源</option><option value="photos">逐对照片</option></select><select id="mode" aria-label="调色方式"></select></nav>
<p id="wins"></p>
<section id="detail"></section>
<h2>哪些照片变好了？</h2><small>ΔE₀₀ 越低越好，单位列与上方一致。点击编号查看对拍出处。</small>
<section id="pairs"></section>
<footer><h2>如何读表</h2>
<p>新增样本先在每对照片内平均，再按共享场景、来源逐级等权汇总。不同输入设备拍摄同一场景时不会跨训练集和测试集。2,027 个区域用于色相统计。不同品牌对应的场景、拍摄者和哈苏机型不同，不能用此表给设备排名。</p>
<p>旧版为 b54e369 的自适应或保留明度方案。新版按来源留出，评估新参数选择流程。全量拟合为上线参数在开发数据上的读数。浏览器 PNG 使用逐来源留出参数先导出，再从相同位置取样。规则开发参考过这些结果，不能当作独立盲测。</p>
<p>绿色表示未舍入的误差严格低于 1%。ΔE₀₀、等明度 ΔE₀₀、明度和彩度以 100 为参考，色相以 180° 为参考。只在输入和参照彩度均不低于 10 的固定区域测色相。网页样张中包含后期编辑、ACR 显影和压缩图，不能等同于哈苏直出。</p>
<a href="https://github.com/Ed4ward/nord/tree/main/research/bench">数据、评分方法及复算工具 ↗</a></footer>
<script>
const r=__DATA__, $=id=>document.getElementById(id);
$('gate').textContent=(r.passed?'全部低于 1%':'尚未达到所有项低于 1%')+(r.regressions.length?' · 检测到回退':' · 工程回归检查通过');
const names={input:'原图',old:'旧版',new:'新版 · 留出',published:'全量拟合 · 诊断',browser:'浏览器 PNG'};
const authors=Object.fromEntries(r.photos.map(p=>[p.publication,p.credit]));
const num=(v,i)=>v.toFixed(3)+(i?'%':'');
function render(reset){
 const i=$('suite').selectedIndex,data=i?r.legacy[i-1]:r,pc=!$('units').selectedIndex;
 const keys=Object.keys(data.total.percent);
 if(reset){
  $('mode').replaceChildren(...keys.map(k=>new Option(i&&k==='new'?'新版复测':names[k],k)));
  $('mode').value='new';$('level').value='brands';$('level').options[1].disabled=!!i;
 }
 const mode=$('mode').value;
 const values=(p,k)=>p[pc?'percent':'raw'][k];
 function table(head,body){return '<article><table><thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+body+'</tbody></table></article>'}
 function row(p,k,title,active){
  return '<tr class="'+(active?'current':'')+'"><td>'+title+'</td>'+values(p,k).map((v,j)=>'<td class="'+(p.percent[k][j]<1?'ok':'')+'">'+num(v,pc)+'</td>').join('')+'</tr>';
 }
 const head=['对象','ΔE₀₀','等明度 ΔE₀₀','|ΔL*|','|ΔC*|',pc?'色相':'色相 °'];
 $('summary').innerHTML='<h2>'+data.total.pairs+' 对 · '+data.total.n+' 个区域</h2>'+table(head,keys.map(k=>row(data.total,k,i&&k==='new'?'新版复测':names[k],mode===k)).join(''));
 const wins=data.photos.filter(p=>p.raw.new[0]<p.raw.old[0]).length,ties=data.photos.filter(p=>p.raw.new[0]===p.raw.old[0]).length;
 $('wins').textContent='与旧版相比，新版综合色差下降 '+wins+' 对，持平 '+ties+' 对，上升 '+(data.photos.length-wins-ties)+' 对。';
 $('detail').innerHTML=table(head,data[$('level').value].map(p=>row(p,mode,(authors[p.name]||p.name)+' · '+p.n+' 区',false)).join(''));
 $('pairs').innerHTML=table(['编号','输入','哈苏参照','区域 / 色相','原图','旧版','新版'],data.photos.map(p=>{
 const link=i?'https://github.com/Ed4ward/nord/blob/main/research/README.md':p.article;
 return '<tr><td><a href="'+link+'" target="_blank" rel="noreferrer">'+p.name+' ↗</a></td><td>'+p.brand+' '+(p.model||'')+'</td><td>'+(p.reference||'X2D II')+'</td><td>'+p.n+' / '+p.hue+'</td>'+['input','old','new'].map(k=>'<td>'+num(values(p,k)[0],pc)+'</td>').join('')+'</tr>';
 }).join(''));
}
$('suite').onchange=()=>render(true);for(const id of ['level','mode','units'])$(id).onchange=()=>render(false);render(true);
</script></html>
