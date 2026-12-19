'use strict';
const $=id=>document.getElementById(id);
const all=(q,root=document)=>[...root.querySelectorAll(q)];
const esc=t=>String(t).replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
const clone=structuredClone;
const symbols={
 layers:'M3 7l9-5 9 5-9 5z M3 12l9 5 9-5M3 17l9 5 9-5',
 grid:'M3 4h7v7H3zM14 4h7v7h-7zM3 15h7v5H3zM14 15h7v5h-7z',
 bag:'M4 8h16l1 13H3z M8 10V6a4 4 0 1 1 8 0v4',
 card:'M2 5h20v14H2z M13 5v14 M16 8h3v3h-3z M5 10h5M5 14h4',
 magnet:'M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2 M12 7l1.5 3.5L17 12l-3.5 1.5L12 17l-1.5-3.5L7 12l3.5-1.5z',
 crop:'M6 2v16h16M2 6h16v16M10 10h4v4h-4z',
 ledger:'M5 3h14a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2M7 3v18M11 8h5m-5 4h5m-5 4h3',
 arrow:'M4 12h16M14 6l6 6-6 6', undo:'M4 10h10a6 6 0 0 1 0 12H9M10 4l-6 6 6 6',
 redo:'M20 10H10a6 6 0 0 0 0 12h5M14 4l6 6-6 6',
 folder:'M3 20h18V7H11L9 4H3zM3 10h18',
 down:'M6 9l6 6 6-6',save:'M4 3h12l5 5v13H3V3zM7 3v6h9V3M7 21v-8h10v8',
 reset:'M3 11a9 9 0 1 1 2 7M3 4v7h7',
 import:'M4 15v5h16v-5M12 16V3M6 9l6-6 6 6', download:'M4 15v5h16v-5M12 3v12M6 9l6 6 6-6',
 info:'M12 3a9 9 0 1 1-9 9 9 9 0 0 1 9-9M12 11v6M12 7v.5',
 sparkle:'M9 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM18 2v6m-3-3h6m-1 11v5m-2.5-2.5h5',
 expand:'M3 9V3h6M3 15v6h6M15 3h6v6M15 21h6v-6',
 minus:'M5 12h14',plus:'M5 12h14M12 5v14',check:'M4 12l5 5L20 6',
 close:'M5 5l14 14M19 5L5 19',move:'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3',
 box:'M3 7l9-5 9 5v10l-9 5-9-5z M12 22V12M3 7l9 5 9-5M8 4l9 5',
};
const icon=name=>'<svg aria-hidden="true" class="icon" viewBox="0 0 24 24"><path d="'+symbols[name]+'"/></svg>';
all('[data-i]').forEach(el=>el.outerHTML=icon(el.dataset.i));
let cfg,project,result,historyStack=[],future=[],mode='sheet',style='A',product='postcard';
let editTimeout,toastTimeout,latest=0,isValid=false,isBusy=false,lastSaved='',scale=1,ox=0,oy=0,pointer=null;
let showGuides=false,cache=[],artSrc=[],aiAnswer,failed=false;
let sourceGroup=0;
const storageKey='moyi22.project.2';
const demo=new URLSearchParams(location.search).get('demo')==='1';
const titles={postcard:'明信片',tote:'帆布袋',magnet:'冰箱贴'};
const tabKey=(s=style,p=product)=>s+'-'+p;
const sel=(s=style,p=product)=>result.layouts[tabKey(s,p)];
const mm=arr=>arr.join(' × ')+' mm';
const setActive=(b,t)=>{b.classList.toggle('active',t);b.setAttribute('aria-pressed',t)};
function flash(msg,duration=3000){
 $('toast').textContent=msg;$('toast').hidden=false;
 clearTimeout(toastTimeout);toastTimeout=setTimeout(()=>$('toast').hidden=true,duration);
}
function problem(msg=''){
 $('banner').textContent=msg;$('banner').hidden=!msg;
 if(msg&&cfg){const b=document.createElement('button');b.textContent='回到设计台';b.dataset.mode='sheet';$('banner').append(b)}
}
function svgLink(code){
 const obj=URL.createObjectURL(new Blob([code],{type:'image/svg+xml;charset=utf-8'}));
 artSrc.push(obj);return obj;
}
async function api(route,body){
 let res;
 try{res=await fetch(route,body?{method:'POST',headers:{'Content-Type':'application/json',
 'X-Moyi-Local':cfg.local_token},body:JSON.stringify(body)}:{cache:'no-store'})}
 catch(_){throw new Error('本地服务没有响应。请检查启动窗口，重新运行 start.cmd 后刷新。')}
 if(!res.ok){
  const data=await res.json().catch(()=>({}));throw new Error(data.error||('服务返回 '+res.status));
 }
 return res;
}
function updateTools(){
 $('undo').disabled=!historyStack.length;$('redo').disabled=!future.length;
 all('[data-download]').forEach(el=>el.disabled=!isValid||isBusy);
}
function apply(projectData,saveHistory=true){
 const old=JSON.stringify(project);
 if(saveHistory&&old!==JSON.stringify(projectData)){
  historyStack.push(clone(project));if(historyStack.length>36)historyStack.shift();future=[];
 }
 project=clone(projectData);
 syncInputs();
 return refresh();
}
function syncInputs(){
 for(const key of ['theme','title','x','y','space','ppi']){
   $(key).value=project[key];
 }
 $('title').placeholder=project.theme;
 const spec=project.products[product];
 for(const prop of ['w','h','safe','bleed'])$(prop).value=spec[prop];
 all('label[for="w"]')[0].textContent=product==='tote'?'印区宽':'成品宽';
 all('label[for="h"]')[0].textContent=product==='tote'?'印区高':'成品高';
 $('productHint').textContent=product==='tote'?'尺寸指印区，袋身与印制工艺另行确认。':product==='magnet'?'正方形联动长宽，刀模需与印厂确认。':'印厂模板优先，宽高均为裁切后尺寸。';
 all('[data-color]').forEach(b=>setActive(b,b.dataset.color===project.color));
 $('custom').value=project.color;$('hex').textContent=project.color;
 all('[data-theme]').forEach(b=>setActive(b,b.dataset.theme===project.theme));
 all('.slider output').forEach(el=>el.value=project[el.getAttribute('for')]+'%');
 updateTools();
}
function mutator(key,value){
 const next=clone(project);next[key]=value;return apply(next);
}
function useTheme(value,caption=''){
 if($('catalog').open)$('catalog').close();mode='sheet';showGuides=false;resetZoom();
 if(!value.trim()){problem('请输入设计主题。');$('theme').focus();return}
 const n=clone(project);delete n.drawing;n.theme=value.trim();n.title=caption;n.variant=0;n.credit='local';n.color=cfg.defaults.color;
 if(n.theme===project.theme&&project.title===''&&n.color===project.color)n.variant=(project.variant+1)%10000;
 return apply(n);
}
function setValidity(ok){
 isValid=ok;$('loading').hidden=ok||failed;
 $('workspace').dataset.ready=String(ok);
 $('workspace').setAttribute('aria-busy',String(!ok&&!failed));
 $('status').classList.toggle('error',failed);
 if(failed){
  $('bleedSize').textContent='请修正参数';$('pixels').textContent='画板保留上次有效预览';
 }
 updateTools();
}
async function refresh(){
 clearTimeout(editTimeout);problem();const seq=++latest;
 failed=false;setValidity(false);
 $('workspace').dataset.mode=mode;
 $('loading').textContent='正在排版…';
 all('#nav button').forEach(b=>setActive(b,b.dataset.mode===mode));
 all('[data-prod]').forEach(b=>setActive(b,b.dataset.prod===product));
 $('guides').setAttribute('aria-pressed',showGuides||mode==='proof');
 $('guides').hidden=mode==='proof';
 $('compare').hidden=!['collection','products'].includes(mode);
 $('origin').hidden=mode!=='sources';
 if(!$('compare').hidden)$('compare').innerHTML='<div class="waitPanel"><b>'+(mode==='products'?'正在将三份印刷稿映射到样机…':'正在绘制三件作品…')+'</b><span></span></div>';
 if(!$('origin').hidden)$('origin').innerHTML='<p>正在核对来源…</p>';
 try{
  const start=performance.now();
  const response=await api('/api/render',{project,style,product,mode,view:cameraView});
  const updated=await response.json();
  if(seq!==latest)return;
  result=updated;project=updated.project;
  const old=artSrc;artSrc=[];
  renderUI();
  setTimeout(()=>old.forEach(url=>URL.revokeObjectURL(url)),2500);
  if(demo)lastSaved='演示模式 · 刷新复位';
  else try{localStorage.setItem(storageKey,JSON.stringify({project,product,style}));
   lastSaved='已在本机保留'}catch(_){lastSaved='请手动保存参数'}
  $('trace').textContent=result.job+'　·　'+Math.round(performance.now()-start)+' ms　·　'+lastSaved;
  setValidity(true);
 }catch(e){
  if(seq!==latest)return;
  failed=true;setValidity(false);problem(e.message+'　如需恢复，请点撤销或重置尺寸。');
 }
}
function renderUI(){
 const item=sel(),check=item.inspect;renderBrief();
 $('thumbs').innerHTML=['A','B','C'].map(s=>{
  const v=sel(s);
  const bg=v.svg.match(/<path fill="(#[a-fA-F0-9]{6})"/);
  return '<button class="'+(style===s?'active':'')+'" data-style="'+s+'" aria-pressed="'+(style===s)+'"><img alt="" style="background:'+(bg?bg[1]:'#faf7ed')+'" src="'+svgLink(v.svg)+'"><span class="name"><small>'+s+'</small>'+esc(v.name)+(s===style?icon('check'):'')+'</span></button>'
 }).join('');
 $('hero').src=svgLink(mode==='proof'||showGuides?item.proof:item.svg);
 $('hero').alt=item.name+' · '+titles[product];
 $('legend').hidden=mode!=='proof'&&!showGuides;
 $('lineCount').textContent=item.lines.length+' 行 · 字身 '+check.title_em_mm.toFixed(1)+' mm';
 $('styleTitle').textContent=style+'　'+item.name;
 $('styleDesc').textContent=item.description;
 $('trimSize').textContent=(product==='tote'?'印区 ':'净尺寸 ')+mm(item.stats.trim);
 $('bleedSize').textContent='含出血 '+mm(item.stats.bleed_box);
 $('pixels').textContent=item.stats.pixels.join(' × ')+' px　·　'+project.ppi+' PPI';
 $('modeText').textContent=(project.drawing?'定制分色矢量':(project.credit==='local'?'原创矢量':'SAIG 灵感 · 原创矢量'))+'　/　sRGB　/　文字已转曲';
 if(mode==='proof'){
   $('styleTitle').textContent=style+'　'+item.name+'　/　PDF 回读';
   $('styleDesc').textContent='安全边实测 ≥ '+check.min_safety_mm.toFixed(2)+' mm　·　最小描边 '+check.min_stroke_mm.toFixed(2)+' mm　·　无位图或字体依赖';
   $('trimSize').textContent=mm(item.stats.trim);
   $('bleedSize').textContent='预检 '+Object.values(check.checks).filter(Boolean).length+' 项通过';
   $('pixels').textContent='含出血 '+mm(item.stats.bleed_box);
 }
 if(mode==='collection'||mode==='products')compare();
 if(mode==='sources')sourceView();
 applyZoom();
}
function switchMode(target){
 mode=target;resetZoom();return refresh();
}
function currentStyleTabs(){
 return '<div class="seg">'+['A','B','C'].map(s=>'<button data-style="'+s+'" class="'+(style===s?'active':'')+'">'+s+' '+esc(sel(s).name)+'</button>').join('')+'</div>';
}
function productButtons(){
 return '<div class="seg">'+Object.keys(titles).map(p=>'<button data-prod="'+p+'" class="'+(product===p?'active':'')+'">'+titles[p]+'</button>').join('')+'</div>';
}
function compare(){
 const products=mode==='products';
 const detail=cameraView==='detail';
 let html='<div class="sectionTop"><div><h2>'+esc(project.title||project.theme)+'　'+(products?'立体样机':'三稿对比')+'</h2><p>'+
 (products?'使用实际 PDF 的净裁区域，按纸面、布纹与釉面分别套印。':'同一主题、三种构图。点击作品可以放大，选择一套继续编辑。')+'</p></div>'+
 (products?currentStyleTabs():productButtons())+'</div>';
 if(products)html+='<div class="lensBar"><div class="seg"><button data-camera="front" class="'+(!detail?'active':'')+'">整体场景</button><button data-camera="detail" class="'+(detail?'active':'')+'">近看材质</button></div><span>Blender Cycles　/　原创三维场景　·　点击图片放大</span></div>';
 html+='<div class="triptych'+(products?' productRow':'')+'">';
 let pairs=products?Object.keys(titles).map(p=>[style,p]):['A','B','C'].map(s=>[s,product]);
 for(const [s,p] of pairs){
  const t=sel(s,p),title=products?titles[p]:s+'　'+t.name;
  const details=products?((p==='tote'?'印区 ':'成品 ')+mm(t.stats.trim)+'　/　含出血 '+mm(t.stats.bleed_box)+'<br><small>'+esc(t.stage)+'</small>'):t.description;
  html+='<article><button class="view '+(products?'product':'')+'" data-full="'+esc(title)+'" '+(products?'data-view="'+tabKey(s,p)+'"':'')+'><img src="'+(products?t.sample:svgLink(t.svg))+'" alt="'+esc(title)+'"></button>'+
    '<div><h3>'+esc(title)+'</h3><p>'+(products?details:esc(details))+'</p><div class="row btns"><button class="quiet" data-download="'+(products?(detail?'detail':'preview'):'pdf')+'" data-target="'+tabKey(s,p)+'">'+icon('download')+(products?'保存样机':'下载 PDF')+'</button>'+
    '<button class="outline" data-edit="'+tabKey(s,p)+'">继续编辑 '+icon('arrow')+'</button></div></div></article>';
 }
 html+='</div><div class="infoRow">'+(products?'<button class="outline" data-mode="sheet">返回设计台</button>':'<button class="outline" data-mode="products">'+icon('box')+' 看立体样机</button>')+'<span>保留「AI生成」标识。用单张 PDF 打样，颜色以实物为准。</span><button class="primary" data-download="zip">'+icon('box')+'导出九份印刷稿及来源表</button></div>';
 $('compare').innerHTML=html;
}
function sourceView(){
 const item=sel(),checks=item.inspect;
 const rows=result.sources;
 const groups=[['L01','L02–05','L08–09'],['L06','TYPE','MOCK','PROFILE'],rows.filter(r=>r[3].startsWith('REF')).map(r=>r[3])];
 groups.push(rows.filter(r=>/^(VEC|AIGC|ART)/.test(r[3])).map(r=>r[3]));
 if(!groups[sourceGroup]?.length)sourceGroup=0;
 const makeLink=([label,link])=>'<a href="'+esc(link)+'" target="_blank" rel="noopener noreferrer">'+esc(label.split('，')[0])+' ↗</a>';
 let html='<div class="sectionTop"><div><h2>素材来源与标识</h2><p>'+esc(project.theme)+'　/　'+style+' '+esc(item.name)+'　/　'+cfg.products[product]+'</p></div><button class="primary" data-download="csv">'+icon('download')+'导出全部 '+result.rows+' 条记录</button></div>';
 html+='<div class="srcSummary"><button data-full="'+esc(item.name)+'" class="view"><img alt="成品" src="'+svgLink(item.svg)+'"></button>'+
 '<div><h3>'+esc(item.key)+'</h3><p>成品右下角保留「AI生成」标识。矢量字面高 '+checks.ai_min_outline_mm.toFixed(2)+' mm，占含出血短边 '+checks.ai_pct_with_bleed.toFixed(2)+'%，主图移动不影响标识。</p>'+
 '<p>'+(project.drawing?esc(project.drawing.receipt.model)+' · '+esc(project.drawing.method)+' · '+esc(result.status)+'。请核对图中主体及其使用范围。':'本地程序绘制，未嵌入第三方照片。历史外观仅作艺术概括，请核对自填题签的使用范围。')+'</p>'+
 '<p>'+result.refs.map(makeLink).join('　')+'</p></div></div><div class="source-tabs"><div class="seg">'+
 ['图形和标识','题签与样机','外观核对',project.drawing?'AI 原件与图块':'定制元素'].map((n,i)=>groups[i].length?'<button class="'+(sourceGroup===i?'active':'')+'" data-source="'+i+'">'+n+'</button>':'').join('')+
 '</div><p>本件共 '+rows.length+' 条　·　当前 '+groups[sourceGroup].length+' 条</p></div><div class="tablewrap"><table><thead><tr><th>资产编号</th><th>用途</th><th>作者与出处</th><th>权属依据与边界</th><th>生成与修改</th></tr></thead><tbody>';
 for(const row of rows.filter(r=>groups[sourceGroup].includes(r[3]))){
  const source=row[3]==='TYPE'?'<a href="https://openfontlicense.org/ofl-faq/" target="_blank" rel="noopener">OFL 说明 ↗</a>':row[3].startsWith('REF')?'<a href="'+esc(row[6])+'" target="_blank" rel="noopener">查看原文 ↗</a>':esc(row[6]);
  html+='<tr><td>'+esc(row[3])+'</td><td>'+esc(row[4])+'</td><td>'+esc(row[5])+'<br>'+source+'</td><td>'+esc(row[7])+'</td><td>'+esc(row[8])+'</td></tr>';
 }
 html+='</tbody></table></div><div class="infoRow"><span>完整台账按作品 ID 关联 PDF、母版和样机。生成记录与内容摘要随九稿包提供。</span><button class="outline" data-mode="sheet">返回设计台</button></div>';
 $('origin').innerHTML=html;
}
async function download(kind,target){
 if(!isValid||isBusy)return;
 isBusy=true;updateTools();problem();
 const [s,p]=target?target.split('-'):[style,product];
 flash(kind==='zip'?'正在逐件测量 9 份 PDF，并制作样机、标尺和素材记录…':'正在生成文件…',75000);
 try{
  const t=performance.now();
  const res=await api('/api/export',{project,style:s,product:p,kind});
  const name=(res.headers.get('Content-Disposition')||'').match(/filename="([^"]+)"/)?.[1]||'moyi22';
  const blob=await res.blob();const url=URL.createObjectURL(blob);
  const link=document.createElement('a');link.href=url;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  flash(name+'　已生成 · '+Math.round(performance.now()-t)+' ms',4600);
 }catch(e){$('toast').hidden=true;problem(e.message)}
 finally{isBusy=false;updateTools()}
}
function applyZoom(){
 $('hero').style.transform='translate('+ox+'px,'+oy+'px) scale('+scale+')';
 $('hero').classList.toggle('zoomed',scale>1);$('zoomText').textContent=scale===1?'适合':Math.round(scale*100)+'%';
}
function resetZoom(){scale=1;ox=oy=0;applyZoom()}
function magnify(src,title){
 $('largeTitle').textContent=title;$('full').src=src;$('full').classList.remove('actual');$('large').showModal();
}
function openAI(){
 $('consent').checked=false;$('ask').disabled=true;$('motif').value=cfg.motifs[result?.motif]?result.motif:'tile';
 $('answer').textContent=cfg.cloud?'':'当前为离线模式，可继续手工排版。';
 $('inspire').showModal();
}
let inFlight=false;
async function requestAI(){
 if(inFlight||!$('consent').checked||!cfg.cloud)return;
 inFlight=true;$('ask').disabled=true;$('consent').checked=false;aiAnswer=null;
 const kind=document.querySelector('input[name="engine"]:checked').value;
 $('answer').textContent=kind==='image'?'赛方生成图片中，可能需要约 1–3 分钟。':'等待赛方文字提案…';
 try{
  const data=await (await api('/api/inspire',{kind,motif:$('motif').value,consent:true})).json();
  if(!data.ok)throw new Error((data.code==='NO_KEY'?'未找到赛方授权。':'本次灵感请求未完成。')+' '+data.code+' · '+data.ms+' ms。保留本地设计，可手动改题签和配色。');
  aiAnswer=data;
  $('answer').innerHTML='<b><span class="sampleColor" style="background:'+esc(data.color)+'"></span>'+esc(data.title||data.color)+'</b>'+
   (data.preview?'<img alt="AI生成 · 仅作配色参考" src="'+esc(data.preview)+'"><p>AI生成 · 仅作配色参考</p>':'')+
   '<p>'+esc(data.note)+'</p><p>'+esc(data.model)+'　·　'+data.ms+' ms</p><div class="row"><button id="applyColor" class="outline">仅采用配色</button>'+
   (data.title?'<button id="applyBoth" class="primary">采用题签与配色</button>':'')+'</div>';
 }catch(e){$('answer').textContent=e.message}
 finally{inFlight=false}
}
function aiApply(both){
 if(!aiAnswer)return;
 const p=clone(project);p.color=aiAnswer.color;
 if(both)p.title=aiAnswer.title;
 let method=aiAnswer.preview?'image':'text';
 p.credit=(p.credit==='local'||p.credit===method)?method:'both';
 $('inspire').close();apply(p);
}
function interfaces(){
 themes();
 $('swatches').innerHTML=cfg.colors.map(([n,color])=>'<button data-color="'+color+'" style="background:'+color+'" aria-label="'+n+'" title="'+n+' '+color+'"></button>').join('')+
  '<label title="自定义装饰色"><input type="color" id="custom" aria-label="自定义颜色"></label>';
 $('motif').innerHTML=Object.entries(cfg.motifs).map(([id,t])=>'<option value="'+id+'">'+esc(t)+'</option>').join('');
 $('themeForm').onsubmit=e=>{e.preventDefault();useTheme($('theme').value)};
 $('custom').onchange=e=>mutator('color',e.target.value.toUpperCase());
 $('ppi').onchange=e=>mutator('ppi',Number(e.target.value));
 $('consent').onchange=e=>$('ask').disabled=inFlight||!cfg.cloud||!e.target.checked;
 $('ask').onclick=requestAI;
 $('full').onclick=()=>$('full').classList.toggle('actual');
 $('hero').onpointerdown=e=>{if(scale>1){pointer={x:e.clientX,y:e.clientY,ox,oy};$('hero').setPointerCapture(e.pointerId);}};
 $('hero').onpointermove=e=>{
  if(!pointer)return;
  const w=$('hero').clientWidth*(scale-1)/2,h=$('hero').clientHeight*(scale-1)/2;
  ox=Math.min(w,Math.max(-w,pointer.ox+e.clientX-pointer.x));
  oy=Math.min(h,Math.max(-h,pointer.oy+e.clientY-pointer.y));applyZoom();
 };
 $('hero').onpointerup=$('hero').onpointercancel=()=>pointer=null;
 $('hero').onclick=()=>{if(scale===1)magnify($('hero').src,$('hero').alt)};
 $('importFile').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try{
   let n,source='';
   if(/\.zip$/i.test(file.name)){
     if(file.size>96*1024*1024)throw new Error('交付包不能大于 96 MB。');
     const resp=await fetch('/api/delivery',{method:'POST',headers:{'Content-Type':'application/zip','X-Moyi-Local':cfg.local_token},body:file});
     const data=await resp.json();
     if(!resp.ok)throw new Error(data.error||'交付包无法读取。');
     n=data.project;source=data.source||'';
   }else{
     if(file.size>2080000)throw new Error('项目参数过大。');
     n=JSON.parse((await file.text()).replace(/^\uFEFF/,''));
   }
   const r=await (await api('/api/render',{project:n,product,style})).json();
   await apply(r.project);
   flash('已恢复项目 '+r.job+(source?' · '+source:''),5400);
  }catch(e){problem('未导入，当前项目已保留。'+e.message)}
 };
 const fields=['w','h','bleed','safe'];
 function edited(el,final=false){
   const id=el.id;
   if(final&&isValid&&(id==='title'?project.title===el.value:fields.includes(id)?project.products[product][id]===Number(el.value):project[id]===Number(el.value)))return;
   const n=clone(project);
   if(fields.includes(id)){
     n.products[product][id]=el.value===''?null:Number(el.value);
     if(product==='magnet'&&(id==='w'||id==='h')){
       const other=id==='w'?'h':'w';n.products[product][other]=n.products[product][id];
       $(other).value=el.value;
     }
   }else n[id]=id==='title'?el.value:Number(el.value);
   if(!final){
    const out=document.querySelector('output[for="'+id+'"]');if(out)out.value=el.value+'%';
    clearTimeout(editTimeout);latest++;isValid=false;$('workspace').dataset.ready='false';updateTools();
    editTimeout=setTimeout(()=>edited(el,true),id==='title'?480:320);
    return;
   }
   clearTimeout(editTimeout);
   if(JSON.stringify(n)!==JSON.stringify(project)){
     historyStack.push(clone(project));if(historyStack.length>36)historyStack.shift();future=[];
   }
   project=n;
   refresh();
 }
 for(const id of [...fields,'title','x','y','space']){
  $(id).oninput=e=>{if(!e.isComposing)edited(e.target)};
  $(id).onchange=e=>edited(e.target,true);
  $(id).onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
 }
 document.addEventListener('click',e=>{
   const b=e.target.closest('button');
   const id=b?.id;
   if(id!=='formatsBtn')$('formats').hidden=true;
   if(id!=='fileBtn')$('fileMenu').hidden=true;
   if(!b)return;
   const d=b.dataset;
   if(d.mode)return switchMode(d.mode);
   if(d.source!==undefined){sourceGroup=Number(d.source);return sourceView()}
   if(d.prod){product=d.prod;syncInputs();resetZoom();return refresh()}
   if(d.style){style=d.style;resetZoom();return refresh()}
   if(d.edit){[style,product]=d.edit.split('-');syncInputs();return switchMode('sheet')}
   if(d.color)return mutator('color',d.color);
   if(d.theme)return useTheme(d.theme);
   if(d.camera)return sceneMode(d.camera);
   if(d.view)return viewProduct(d.view,d.full,b.querySelector('img').src);
   if(d.pick){manuallyNamed=false;$('concept').value=d.pick;$('concept').oninput();return}
   if(id==='rethink')return promptAI();
   if(d.library)return library(d.library);
   if(d.full)return magnify(b.querySelector('img').src,d.full);
   if(d.close)return $(d.close).close();
   if(d.download)return download(d.download,d.target);
   if(d.zoom){
     if(d.zoom==='reset')return resetZoom();
     scale=Math.min(4,Math.max(.5,scale+(d.zoom==='+'?.25:-.25)));
     if(scale<=1){ox=0;oy=0}applyZoom();return;
   }
   switch(id){
    case 'fileBtn':$('fileMenu').hidden=!$('fileMenu').hidden;break;
    case 'formatsBtn':$('formats').hidden=!$('formats').hidden;break;
    case 'importBtn':$('importFile').click();break;
    case 'variant':mutator('variant',(project.variant+1)%10000);break;
    case 'resetArt':apply({...project,variant:0,x:0,y:0,space:4,title:'',color:cfg.defaults.color,credit:'local'});break;
    case 'resetSpec':{const n=clone(project);n.products[product]=clone(cfg.defaults.products[product]);apply(n);break}
    case 'reset':product='postcard';style='A';mode='sheet';showGuides=false;resetZoom();apply(cfg.defaults);flash('已复位，点撤销可恢复上次项目。');break;
    case 'undo':if(historyStack.length){future.push(clone(project));apply(historyStack.pop(),false)}break;
    case 'redo':if(future.length){historyStack.push(clone(project));apply(future.pop(),false)}break;
    case 'focus':magnify($('hero').src,$('hero').alt);break;
    case 'guides':showGuides=!showGuides;resetZoom();refresh();break;
    case 'tips':case 'help':$('manual').showModal();break;
    case 'ai':openAI();break;
    case 'applyBoth':case 'applyColor':aiApply(id==='applyBoth');break;
   }
 });
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){$('formats').hidden=true;$('fileMenu').hidden=true}
  if(e.ctrlKey&&e.key==='s'&&!document.querySelector('dialog[open]')){e.preventDefault();download('project')}
 });
}
let cameraView='front',creating=false,pendingArt=null,proposalURLs=[],timer=null;
function sceneMode(view){
 cameraView=view;
 return refresh();
}
function renderBrief(){
 const d=result.design,l=$('briefLine');
 const label={mix:'本地组合',ink:'专绘图形',type:'字形海报',ai:'AI 定制'}[d.source];
 l.hidden=false;
 let note=d.source==='ai'?(project.drawing.method+' · '+result.status):
   d.source==='type'?'尚无匹配插画，可用 AI 画出主题主体':d.elements.join('、');
 l.innerHTML='<strong>'+esc(label)+'</strong><span title="'+esc(note)+'">'+esc(note)+'</span>'+
  '<button id="rethink">'+(d.source==='ai'?'重新构图':'AI 画新图')+icon('arrow')+'</button>';
}
function resetProposal(){
 pendingArt=null;proposalURLs.forEach(u=>URL.revokeObjectURL(u));proposalURLs=[];
 $('draftResult').hidden=true;$('draftResult').querySelector('.miniBox').innerHTML='';
}
function suggestCaption(text){
 const s=text.trim();
 if(/机械松鼠/.test(s))return '松鼠唱片';
 if(/橘猫/.test(s)&&/热干面/.test(s))return '橘猫过早';
 if(/喜鹊/.test(s)&&/雪/.test(s))return '喜鹊迎雪';
 if(/江豚/.test(s)&&/银杏/.test(s))return '银杏江潮';
 if(s.length<=10)return '';
 const a=s.split(/[，。！、,.:：!]/,1)[0];
 return a.length>1&&a.length<=8?a:'江岸拾趣';
}
let manuallyNamed=false;
function updatePrompt(){
 $('printName').disabled=creating||!!pendingArt;
 $('drawNew').disabled=creating||!cfg.cloud||!$('createConsent').checked||!$('concept').value.trim();
 $('instant').disabled=creating||!$('concept').value.trim();
 $('createConsent').disabled=creating||!cfg.cloud;$('concept').disabled=creating;
 all('input[name=recipe],button[data-pick]').forEach(el=>el.disabled=creating);
 $('customize').classList.toggle('isDrawing',creating);
 $('customize').innerHTML=icon('sparkle')+(creating?'正在绘制…':pendingArt?'新图已就绪':'AI 画新主题')+icon('arrow');
}
async function showRecent(){
 try{
  const {items}=await (await api('/api/recent',{})).json();
  const list=$('artList');list.replaceChildren();
  for(const row of items){
   const el=document.createElement('button');el.type='button';
   el.textContent=row.generated.slice(5,16).replace('T',' ')+'　'+({print:'版画',blue:'青花',sugar:'彩贴'})[row.recipe]+'　'+row.theme;
   el.onclick=()=>{
    if(creating)return;
    $('concept').value=row.theme;if(!manuallyNamed)$('printName').value=suggestCaption(row.theme);
    const select=Array.from(all('input[name=recipe]')).find(x=>x.value===row.recipe);
    if(select)select.checked=true;
    $('savedArt').open=false;
    publicRequest(row.raw_sha256);
   };
   list.append(el);
  }
  $('savedArt').hidden=items.length===0;
 }catch(_){$('savedArt').hidden=true}
}
function promptAI(){
 if($('catalog').open)$('catalog').close();
 if(!creating&&!pendingArt){
   $('concept').value=$('theme').value.trim();manuallyNamed=false;
   $('printName').value=($('concept').value===project.theme&&project.title)||suggestCaption($('concept').value);$('createConsent').checked=false;
   $('newState').textContent=cfg.cloud?'qwen-image-3.0-pro　·　通常 1–3 分钟，繁忙时约 5 分钟，单次请求。':'当前为离线模式。请用本地出稿，或在题材库选择随包作品。';
 }
 updatePrompt();$('customSheet').showModal();if(!creating)showRecent();
 if(!creating&&!pendingArt){$('concept').focus();$('concept').select()}
}
async function publicRequest(id=''){
 if(creating||(!id&&(!$('createConsent').checked||!cfg.cloud)))return;
 const concept=$('concept').value.trim();if(!concept)return;
 const recipe=document.querySelector('input[name=recipe]:checked').value;
 const start=performance.now();creating=true;resetProposal();$('createConsent').checked=false;updatePrompt();
 const pending=()=>$('newState').textContent=(id?'正在本机回读与排版 · 已用 ':'已向赛方申请绘图 · 已用 ')+Math.floor((performance.now()-start)/1000)+' 秒。可先关闭这个窗口，保留当前网页。';
 pending();timer=setInterval(pending,1000);
 try{
  const created=await (await (id?api('/api/recover',{id}):api('/api/create',{theme:concept,recipe,consent:true}))).json();
  clearInterval(timer);
  $('newState').textContent='已收到模型原图，正在检查矢量轮廓与三稿排版。';
  const next={...clone(cfg.defaults),...created,title:$('printName').value.trim()};
  const rendered=await (await api('/api/render',{project:next,style:'A',product:'postcard',mode:'collection'})).json();
  pendingArt=rendered.project;
  $('draftResult').querySelector('.miniBox').innerHTML=['A','B','C'].map(s=>{
    const t=rendered.layouts[s+'-postcard'];const url=URL.createObjectURL(new Blob([t.svg],{type:'image/svg+xml'}));proposalURLs.push(url);
    return '<div><img src="'+url+'" alt="'+esc(s+t.name)+'"><b>'+s+'　'+esc(t.name)+'</b></div>';
  }).join('');
  $('draftResult').hidden=false;
  const d=pendingArt.drawing;
  $('newState').textContent=(id?'本机重新排版 · 首次生成使用 ':'')+d.receipt.model+' · '+d.receipt.pixels.join(' × ')+' px · '+d.method+' · '+(d.receipt.duration_ms/1000).toFixed(1)+' 秒。请核对细节。';
  if(!$('customSheet').open)flash('新主题已画好。点击「新图已就绪」选择采用。',7500);
  else $('useNew').scrollIntoView({block:'nearest'});
 }catch(e){
  $('newState').textContent=e.message;if(!$('customSheet').open)problem(e.message);
 }finally{clearInterval(timer);creating=false;updatePrompt();showRecent()}
}
async function useNewArt(proposal){
 const p={...clone(proposal),products:clone(project.products),ppi:project.ppi};
 product='postcard';style='A';mode='collection';showGuides=false;resetZoom();
 if($('customSheet').open)$('customSheet').close();if($('catalog').open)$('catalog').close();
 await apply(p);
 if(!failed){resetProposal();updatePrompt()}
}
async function library(which){
 try{
  const data=await (await api('/api/gallery/'+encodeURIComponent(which))).json();
  await useNewArt(data);
  flash('已打开随包的 AI 定制矢量作品，可继续改字、调色和导出。',4000);
 }catch(e){problem(e.message)}
}
function themes(){
 const list=['巴公房子','黎黄陂路','橘猫吃热干面','江豚与大桥樱花','老街夜雨','梧桐咖啡','荷塘锦鲤','黄鹤楼与白鹤','月兔与桂花','熊猫与竹子','江岸落日归帆','春日银杏'];
 $('catalog').querySelector('.localLinks').innerHTML=list.map(t=>'<button data-theme="'+esc(t)+'">'+esc(t)+'</button>').join('');
 $('customize').onclick=promptAI;$('another').onclick=promptAI;
 $('browse').onclick=()=>$('catalog').showModal();
 $('drawNew').onclick=()=>publicRequest();
 $('printName').oninput=()=>{manuallyNamed=true};
 $('concept').oninput=()=>{if(pendingArt)resetProposal();if(!manuallyNamed)$('printName').value=suggestCaption($('concept').value);$('createConsent').checked=false;updatePrompt()};
 $('instant').onclick=()=>{if(creating)return;$('customSheet').close();mode='sheet';useTheme($('concept').value,$('printName').value.trim())};
 $('createConsent').onchange=updatePrompt;
 all('input[name=recipe]').forEach(el=>el.onchange=()=>{$('createConsent').checked=false;resetProposal();updatePrompt()});
 $('leaveNew').onclick=()=>{resetProposal();$('newState').textContent='已保留现有设计。可以修改主题或改用本地出稿。';updatePrompt()};
 $('useNew').onclick=()=>{if(pendingArt)return useNewArt(pendingArt)};
}
async function viewProduct(target,title,src){
 const [s,p]=target.split('-');
 magnify(src,title+'　·　正在加载原尺寸');
 const view=cameraView==='front'?'preview':'detail';
 try{
  const r=await api('/api/export',{project,style:s,product:p,kind:view});
  const blob=await r.blob();
  if(!$('large').open||$('full').src!==src)return;
  const u=URL.createObjectURL(blob);artSrc.push(u);$('full').src=u;$('largeTitle').textContent=title+'　·　点图再放大';
 }catch(e){$('largeTitle').textContent=title+'　·　'+e.message}
}


async function run(){
 try{
  cfg=await (await api('/api/config')).json();project=clone(cfg.defaults);
  interfaces();
  try{
   const saved=demo?null:JSON.parse(localStorage.getItem(storageKey)||'null');
   if(saved&&titles[saved.product]&&['A','B','C'].includes(saved.style)){
    product=saved.product;style=saved.style;project=saved.project;
   }
   syncInputs();
  }catch(_){project=clone(cfg.defaults);syncInputs()}
  await refresh();
  if(failed&&project.theme!==cfg.defaults.theme){
   project=clone(cfg.defaults);syncInputs();await refresh();flash('本地草稿不可用，已打开默认示例。');
  }
 }catch(e){problem(e.message+' 请刷新。')}
}
run();
