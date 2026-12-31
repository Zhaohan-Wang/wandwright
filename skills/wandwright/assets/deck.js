const aisle=document.getElementById('backdrop').cloneNode(false);
aisle.id='portraitShop';
document.getElementById('depth').prepend(aisle);
const ui={
 album:['Gallery','图集'],one:['Wand','魔杖'],two:['3D','三维'],three:['Print','打印'],
 journal:['Wand notes','制杖手记'],whyTitle:['Why this wand?','为什么是这根魔杖？'],viewQuote:['Quote','原著引文'],
 model:['Wand in 3D','三维赏杖'],make:['Print the wand','打印这根魔杖'],
 save:['Download 3MF','下载 3MF'],info:['Print details','打印详情'],close:['Close','关闭'],png:['Save image','保存图片'],
 estimate:['Estimated time','预计用时'],total:['PLA with supports','耗材含支撑'],
 test:['Sliced locally. No test print yet.','已完成本地切片，尚未实机试打。'],
 noWebGL:['Static preview · WebGL unavailable','当前浏览器未启用 WebGL，显示模型渲染图。'],
 disclaimer:['Unofficial wand design. Original illustrations and 3D geometry. Generated shop scene. Noto Serif SC and Noto Sans SC subsets are included under the SIL Open Font License.','非官方个人设计。杖盒、图标和魔杖造型为本项目绘制与建模，背景为生成的魔杖店走廊。中文字体采用 Noto Serif SC 和 Noto Sans SC 子集，随附 SIL 开放字体许可。'],
 hint:['Drag to turn · Pinch or Ctrl + wheel to zoom · Double-click to reset','拖动旋转　双指或 Ctrl 加滚轮缩放　双击复位'],
 touch:['Drag to turn · Pinch to zoom · Double tap to reset','拖动旋转　双指缩放或平移　轻点两次复位'],
 full:['Full wand','整杖'],grip:['Grip','握柄'],joint:['Collar','杖颈'],seal:['Seal','尾印'],spin:['Rotate','自转'],
 zoomOut:['Zoom out','缩小'],zoomIn:['Zoom in','放大'],reset:['Reset','复位']
};
if(!Object.keys(window.PRINTERS).length)Object.assign(ui,{
 three:['Design','造型'],make:['Details & colours','造型与配色'],save:['Save design','保存造型参数'],
 info:['How to print','如何打印'],lengthMM:['Length','全长'],tipMM:['Tip diameter','杖尖直径'],
 colourCount:['Colours','配色数'],test:['3D preview · Not yet sliced','三维预览 · 尚未切片']
});
const all=q=>Array.from(document.querySelectorAll(q)),one=q=>document.querySelector(q);
const tabs=all('[role=tab]'),views=all('[data-view]'),leaves=all('.leaf'),controls=all('[data-page]'),canvas=one('#wand3d');
let selected=0,lang=1,index=0,mode='full';
function writeEntry(container,text){
 container.replaceChildren();
 for(const para of text.split('\n\n')){
  if(container.childNodes.length)container.append('\n\n');
  const part=document.createElement('span');part.textContent=para;container.append(part)
 }
}
function select(i){
 selected=i;
 tabs.forEach((b,k)=>{b.setAttribute('aria-selected',k===i);b.tabIndex=i===k?0:-1});
 const a=one('#story');a.setAttribute('aria-labelledby','attr'+i);writeEntry(a,words[lang].story[i]);
 const ref=words[lang].links[i],link=one('#archive');
 if(ref){link.href=ref.url;link.textContent=ref.inspiration?(lang?'选材灵感 · 个人演绎 ↗':'Inspiration · Personal interpretation ↗'):(lang?'J.K. 罗琳《'+ref.zh+'》':'J.K. Rowling · '+ref.en)+'  ↗'}
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&a.animate)a.animate([{opacity:.25},{opacity:1}],{duration:150});
 syncLocation();
}
function fit(){
 const s=one('#story');if(!s.offsetWidth)return;
 const tmp=document.createElement('div');tmp.className='reading';tmp.setAttribute('aria-hidden','true');
 Object.assign(tmp.style,{position:'absolute',visibility:'hidden',pointerEvents:'none',top:'0',width:s.getBoundingClientRect().width+'px'});
 s.after(tmp);
 let h=0;for(const v of words[lang].story){writeEntry(tmp,v);h=Math.max(h,tmp.getBoundingClientRect().height)}
 tmp.remove();s.style.minHeight=Math.ceil(h)+'px';
 fitQuote();
}
const quote=one('.quotation'),quoteSlot=one('.quoteSlot'),openQuote=one('#viewQuote');
function fitQuote(){
 if(one('#original').open||index!==0||!one('#wand').clientHeight)return;
 const cover=one('.cover'),page=one('#wand');
 openQuote.hidden=true;quoteSlot.hidden=false;
 const tight=innerHeight<=500||cover.offsetHeight>page.clientHeight;
 quoteSlot.hidden=tight;openQuote.hidden=!tight;
}
openQuote.onclick=()=>{
 one('#quoteSpace').append(quote);dialog(one('#original'));
};
one('#original').addEventListener('close',()=>{quoteSlot.append(quote);fitQuote()});
one('#why').onclick=()=>{
 const journal=one('#journal');
 dialog(journal);journal.scrollTop=0
};
const aspects=['wood','core','length','flexibility'];
let routing=true;
function syncLocation(){
 if(routing)return;
 const next='#'+(index===0?aspects[selected]:leaves[index].id);
 if(location.hash!==next)history.pushState(null,'',next);
}
function route(){
 routing=true;
 const k=location.hash.slice(1),a=aspects.indexOf(k);
 select(a>=0?a:(k?selected:0));
 show(k==='model'?1:k==='printing'?2:0);
 routing=false;
}
function show(i){
 if(i<0||i>2)return;
 index=i;document.body.dataset.index=i;
 leaves.forEach((s,k)=>s.hidden=i!==k);
 controls.forEach((b,k)=>i===k?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));
 if(i===0)fit();syncLocation();
 window.refreshContours?.();
 window.turnWand?.(i);
}
function put(el,text){(el.querySelector('.innerText')||el).textContent=text}
function title(el,d){
 el.replaceChildren();
 if(lang){el.textContent=d.wood;return}
 d.wood.split(' ').forEach((v,i)=>{if(i)el.append(' ');let b=document.createElement('b');b.textContent=v.slice(0,1);el.append(b,v.slice(1))});
}
function language(l){
 lang=l;const d=words[l];
 document.documentElement.lang=l?'zh-CN':'en';one('#language').lang=l?'en':'zh-CN';put(one('#language'),l?'EN':'中文');
 const touch=matchMedia('(pointer:coarse)').matches;
 all('[data-copy]').forEach(e=>e.textContent=ui[e.dataset.copy==='hint'&&touch?'touch':e.dataset.copy][l]);
 title(one('h1'),d);title(one('#title3d'),d);
 const [material,measure]=d.head;
 one('.subheading').replaceChildren(material,document.createElement('br'),(l?'':' ')+measure);
 one('#details .note').textContent=ui.disclaimer[l]+(d.custom?(l?'选材含个人演绎，详见选材参考。':' Materials include a personal interpretation.'):(l?'四项参考官方制杖资料，搭配解读为个人推演。':' The pairing is a personal interpretation of published wandlore.'));
 one('#why').hidden=!d.notes?.length;
 one('#observations').replaceChildren();
 for(const [i,text] of (d.notes||[]).entries()){
  const dt=document.createElement('dt'),dd=document.createElement('dd');
  dt.textContent=d.labels[i];dd.textContent=text;one('#observations').append(dt,dd)
 }
 one('#poster').alt=l?'竖版图集':'Portrait gallery';
 all('[data-slide]').forEach((b,i)=>b.setAttribute('aria-label',l?['上一张','下一张'][i]:['Previous image','Next image'][i]));

 tabs.forEach((b,k)=>b.querySelector('span').textContent=d.labels[k]);
 all('.swatch em').forEach((v,i)=>v.textContent=d.filaments[i]);
 for(const k of ['instructions','notice','credit','caption'])one('#'+k).textContent=d[k];
 one('.medallion').setAttribute('aria-label',ui.model[l]);
 one('.tabs').setAttribute('aria-label',l?'魔杖属性':'Wand properties');
 one('.pager').setAttribute('aria-label',l?'翻页':'Pages');
 all('[data-opt]').forEach(b=>{b.title=ui[b.dataset.opt][l];b.setAttribute('aria-label',b.title)});
 canvas.setAttribute('aria-label',ui.model[l]+'. '+ui[touch?'touch':'hint'][l]);
 document.title=d.head.join(l?'':' ');window.refreshPrint?.();const was=routing;routing=true;select(selected);show(index);routing=was;
}
tabs.forEach((b,i)=>{
 b.onclick=()=>select(i);
 b.onkeydown=e=>{const j=({ArrowRight:(i+1)%4,ArrowLeft:(i+3)%4,End:3,Home:0})[e.key];if(j!==undefined){e.preventDefault();select(j);tabs[j].focus()}};
});
one('#language').onclick=()=>language(1-lang);
controls.forEach((b,i)=>b.onclick=()=>show(i));
all('[data-goto]').forEach(b=>b.onclick=()=>show(+b.dataset.goto));
document.fonts.ready.then(fit);document.fonts.addEventListener('loadingdone',fit);
if(window.ResizeObserver)new ResizeObserver(fit).observe(one('.tabs'));
addEventListener('resize',fit);
for(const b of views.concat(all('[data-opt]')))b.onclick=()=>window.wandView?.(b.dataset.view||b.dataset.opt);
canvas.addEventListener('wandspin',e=>one('[data-view=spin]').setAttribute('aria-pressed',e.detail));
canvas.addEventListener('wandview',e=>{
 mode=e.detail;canvas.dataset.mode=mode;views.filter(b=>b.dataset.view!=='spin').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===mode));
});
function dialog(d){d.showModal();window.refreshContours?.()}
one('#more').onclick=()=>dialog(one('#details'));
all('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
all('dialog').forEach(d=>d.onclick=e=>{if(e.target===d)d.close()});
let wheelUntil=0,distance=0,lastWheel=0;
document.addEventListener('wheel',e=>{
 if(e.ctrlKey||e.defaultPrevented||one('dialog[open]'))return;
 const s=leaves[index],next=Math.sign(e.deltaY);
 if((next>0&&s.scrollHeight-s.clientHeight-s.scrollTop>2)||(next<0&&s.scrollTop>2))return;
 const now=performance.now();
 if(now-lastWheel>180)distance=0;
 lastWheel=now;
 if(now<wheelUntil){wheelUntil=Math.max(wheelUntil,now+115);return}
 distance+=e.deltaY*(e.deltaMode===1?16:1);
 if(Math.abs(distance)>38){show(index+next);wheelUntil=now+440;distance=0}
},{passive:true});
let start;
document.addEventListener('touchstart',e=>{
 start=null;
 if(e.touches.length!==1||e.target.closest('canvas,dialog'))return;
 const t=e.touches[0];start={x:t.clientX,y:t.clientY,idx:index,scroll:leaves[index].scrollTop};
},{passive:true});
document.addEventListener('touchend',e=>{
 if(!start||e.touches.length||one('dialog[open]'))return;
 const p=start;start=null;const t=e.changedTouches[0];
 if(p.idx!==index||Math.abs(leaves[index].scrollTop-p.scroll)>2)return;
 const x=p.x-t.clientX,y=p.y-t.clientY;
 if(Math.max(Math.abs(x),Math.abs(y))>55)show(index+Math.sign(Math.abs(x)>Math.abs(y)?x:y));
},{passive:true});
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.altKey||e.metaKey||e.ctrlKey||one('dialog[open]'))return;
 if(index===1&&['1','2','3','4','Home'].includes(e.key)){
  e.preventDefault();window.wandView?.(({1:'full',2:'grip',3:'joint',4:'seal',Home:'reset'})[e.key]);return;
 }
 const step=({ArrowRight:1,ArrowDown:1,PageDown:1,ArrowLeft:-1,ArrowUp:-1,PageUp:-1})[e.key];
 if(step){e.preventDefault();show(index+step)}
});
language(1);route();addEventListener('hashchange',route);
