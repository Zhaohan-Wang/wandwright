// One checked payload per printer and feed choice. No URL, account or remembered default.
(function(){
 const menu=window.PRINTERS, machine=one('#machine'),save=one('#download'),detail=one('#more');
 function download(ids,name,type){
  const bytes=[].concat(ids).map(id=>{
   const raw=atob(one('#'+id).textContent.trim()),out=new Uint8Array(raw.length);
   for(let i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);
   return out;
  });
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob(bytes,{type}));a.download=name;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 }
 if(!Object.keys(menu).length){
  save.onclick=()=>download('project','Wandwright-design.json','application/json');
  return;
 }
 const buttons=all('[data-feed]');
 let feed='',job;
 for(const [id,row] of Object.entries(menu))machine.add(new Option(row.display,id));
 const time=x=>{const m=Math.round(x/60);return Math.floor(m/60)+' h '+String(m%60).padStart(2,'0')+' min'};
 function update(){
  const text=(zh,en)=>lang?zh:en;
  const key=machine.value,row=menu[key],l=lang?'zh':'en',d=words[lang];
  machine.options[0].text=text('选择打印机','Choose printer');
  machine.setAttribute('aria-label',text('打印机型号','Printer model'));
  one('.feed').setAttribute('aria-label',text('供料方式','Filament setup'));
  const mono=d.filaments.length===1;
  if(feed&&row&&!row[feed]&&!mono)feed='';
  buttons.forEach(b=>{
   const v=b.dataset.feed;
   b.disabled=!mono&&!(row?row[v]:Object.values(menu).some(item=>item[v]));
   b.textContent=v==='manual'?text('不用 AMS','No AMS'):text('使用 AMS','Use AMS');
   b.setAttribute('aria-pressed',String(feed===v));
  });
  const manual=!mono&&feed==='manual';
  job=row?.[mono&&feed?'ams':feed];
  const format=mono?text('单色整杖','Single colour'):manual?text('分色榫接','Keyed parts'):text('整杖打印','One piece');
  one('#plateLabel').textContent=text('打印盘数','Plates');
  one('#plates').textContent=job?(job.files?.length||1):'—';
  one('#duration').textContent=job?time(job.seconds):'—';
  one('#weight').textContent=job?job.grams.toFixed(1)+' g':'—';
  one('#jobdesc').textContent=(!row?text('先选择打印机','Choose a printer'):!feed?text('选择供料方式','Select a filament setup'):format)+'   ·   0.4 mm';
  one('#caption').textContent=manual?text('尾印、握柄、杖颈与杖身，依次对齐榫口。','Align the pommel, grip, collar and shaft.'):d.caption;
  save.disabled=detail.disabled=!job;
  put(save,manual?text('下载拼装包','Download ZIP'):ui.save[lang]);
  put(detail,manual?text('装配说明','Assembly'):ui.info[lang]);
  one('#details h2').textContent=(row?row.display+' · ':'')+(manual?text('分色装配','Assembly'):ui.info[lang]);
  const list=one('#plateList');list.replaceChildren();
  if(job){
   for(const part of (job.files||[])){
    const li=document.createElement('li');
    li.textContent=d.filaments[part.color]+' · '+part.parts[l]+' · '+time(part.seconds)+' · '+part.grams.toFixed(1)+' g';
    list.append(li);
   }
   one('#instructions').textContent=job.description?.[l]||d.instructions;
   one('#notice').textContent=d.notice+(job.codes.length?text(' 原厂预设解析提示 ',' Stock preset CLI diagnostics ')+job.codes.join(', ')+text('。','.'): '');
  }
  window.refreshContours?.();
  window.wandAssembly?.(manual);
 }
 buttons.forEach(b=>b.onclick=()=>{feed=b.dataset.feed;update()});
 machine.onchange=update;
 save.onclick=()=>{
  if(!job)return;
  download(job.id,job.name,job.files?'application/zip':'model/3mf');
 };
 window.refreshPrint=update;update();
})();
