'use strict';
const data=window.BIRD_DATA;
const KEY=`bird-study-${data.guideId}-progress-v1`;
let marks={},area='全部',status='all',query='',newOnly=true;
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let storageOK=true;
try{const saved=JSON.parse(localStorage.getItem(KEY)||'{}');if(saved&&typeof saved==='object'&&!Array.isArray(saved))marks=saved;}catch{storageOK=false;}
function toast(msg){$('toast').textContent=msg;$('toast').style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').style.display='none',3500);}
function save(){try{localStorage.setItem(KEY,JSON.stringify(marks));return true;}catch{storageOK=false;toast('浏览器无法保存进度，请导出文件备份。');return false;}}
function render(){
 const pool=data.birds.filter(b=>!newOnly||b.isNew);
 const learned=pool.filter(b=>marks[b.code]?.learned).length;
 $('summary').innerHTML=`<strong>${pool.length}</strong> 个${newOnly?'待预习':'图鉴'}条目 · 含 ${pool.filter(b=>b.supplement).length} 个观鸟记录中心补充 <span style="float:right">已熟悉 <strong>${learned}</strong> / ${pool.length}</span>`;
 $('progressbar').style.width=`${learned/(pool.length||1)*100}%`;
 const filtered=pool.filter(b=>(area==='全部'||b.areas.includes(area))&&(!query||`${b.name} ${b.scientific}`.toLowerCase().includes(query))&&(status==='all'||(status==='learned'&&marks[b.code]?.learned)||(status==='unlearned'&&!marks[b.code]?.learned)||(status==='starred'&&marks[b.code]?.starred)));
 $('count').textContent=`${filtered.length} 个条目`;$('empty').hidden=filtered.length>0;
 $('birds').innerHTML=filtered.map(b=>{
 const m=marks[b.code]||{};const recent=[...b.records].sort((a,b)=>b.date.localeCompare(a.date));
 return `<article class="card"><a class="photo" href="${esc(b.url)}" target="_blank" rel="noopener noreferrer" aria-label="在 eBird 查看${esc(b.name)}">${b.photo?`<img src="${esc(b.photo.url)}" alt="${esc(b.name)}的外形参考照片" loading="lazy" decoding="async" referrerpolicy="no-referrer">`:'<span class="missing">暂无可用照片<br>点击查看 eBird 图鉴 ↗</span>'}</a><div class="info"><a class="name" href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">${esc(b.name)} ↗</a><p class="scientific">${esc(b.scientific)}</p><div>${(b.source?[b.source]:b.areas).map(a=>`<span class="tag ${a==='洱海'?'lake':''}">${a}</span>`).join('')}</div>${recent.length?`<div class="record">最近记录 ${esc(recent[0].date.slice(0,10))}<details><summary>${recent.length} 个记录鸟点</summary><ul>${recent.map(r=>`<li><a href="https://ebird.org/hotspot/${esc(r.locId)}" target="_blank" rel="noopener noreferrer">${esc(r.site.split(' (')[0])}</a> · ${esc(r.date.slice(0,10))}</li>`).join('')}</ul></details></div>`:''}${b.taxonomyNote?`<p class="record">${esc(b.taxonomyNote)}</p>`:''}<div class="marks"><button data-code="${esc(b.code)}" data-mark="learned" aria-label="${esc(b.name)}：已熟悉" aria-pressed="${!!m.learned}">${m.learned?'✓ 已熟悉':'已熟悉'}</button><button class="star" data-code="${esc(b.code)}" data-mark="starred" aria-label="${esc(b.name)}：重点看" aria-pressed="${!!m.starred}">${m.starred?'★ 重点看':'☆ 重点看'}</button></div>${b.photo?`<a class="credit" href="${esc(b.photo.source)}" target="_blank" rel="noopener noreferrer" title="${esc(b.photo.author)} · ${esc(b.photo.license.toUpperCase())}">照片 © ${esc(b.photo.author)} · ${esc(b.photo.license.toUpperCase())}</a>`:''}</div></article>`;
 }).join('');
 $('birds').querySelectorAll('img').forEach(img=>img.addEventListener('error',()=>{img.outerHTML='<span class="missing">照片暂时无法加载<br>点击进入 eBird 查看 ↗</span>';},{once:true}));
}
$('new-only').addEventListener('change',e=>{newOnly=e.target.checked;render();});
$('areas').addEventListener('click',e=>{const btn=e.target.closest('[data-area]');if(!btn)return;area=btn.dataset.area;$('areas').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));render();});
$('search').addEventListener('input',e=>{query=e.target.value.trim().toLowerCase();render();});
$('status').addEventListener('change',e=>{status=e.target.value;render();});
$('birds').addEventListener('click',e=>{const btn=e.target.closest('[data-mark]');if(!btn)return;const code=btn.dataset.code,mark=btn.dataset.mark;marks[code]={...marks[code],[mark]:!marks[code]?.[mark],updatedAt:new Date().toISOString()};const ok=save();render();if(ok)toast('预习标记已保存在此浏览器');});
$('export').addEventListener('click',()=>{const blob=new Blob([JSON.stringify({app:'bird-study-guide',guideId:data.guideId,version:1,exportedAt:new Date().toISOString(),marks},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`${data.place}预习进度-${new Date().toISOString().slice(0,10)}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('已导出进度，可在另一设备导入');});
$('import').addEventListener('click',()=>$('file').click());
$('file').addEventListener('change',async e=>{try{const file=e.target.files[0];if(!file)return;if(file.size>2_000_000)throw Error('进度文件过大');const input=JSON.parse(await file.text());if(input.app!=='bird-study-guide'||input.guideId!==data.guideId||input.version!==1||!input.marks||typeof input.marks!=='object'||Array.isArray(input.marks))throw Error('请选择此页面导出的进度文件');const clean={};for(const [code,m]of Object.entries(input.marks)){if(!/^[a-z0-9]{1,30}$/.test(code)||!m||typeof m!=='object'||typeof m.learned!=='boolean'&&typeof m.starred!=='boolean')throw Error('进度文件中的标记格式不正确');clean[code]={learned:m.learned===true,starred:m.starred===true};}marks={...marks,...clean};const ok=save();render();if(ok)toast('进度已合并并保存');}catch(err){toast(`无法导入：${err.message}`);}finally{e.target.value='';}});
window.addEventListener('storage',e=>{if(e.key===KEY){try{marks=JSON.parse(e.newValue||'{}');render();}catch{}}});
$('source').textContent=data.sourceNote;
$('areas').innerHTML=(data.regions.length?['全部',...data.regions]:[]).map(a=>`<button data-area="${esc(a)}" aria-pressed="${a==='全部'}">${esc(a)}</button>`).join('');
render();if(!storageOK)toast('无法读取浏览器存储，建议导出进度备份。');
