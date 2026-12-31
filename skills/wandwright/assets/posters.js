// The reading pages and saveable prints share the same art, text and model.
(function(){
 const dlg=one('#photos'),poster=one('#poster'),save=one('#photoSave');
 let photo=0,serial=0,prev='';
 const W=1440,H=1920,paper='#faf7f1',gold='#dfcba9',mist='#d6d6e2';
 const scene=one('#portraitShop'),wand=one('.personal'),box=one('.case'),grip=one('figure img');
 async function compose(i,l){
  await Promise.all([scene,wand,box,grip].map(im=>im.decode()));
  await Promise.all([document.fonts.load('48px ZhTitle'),document.fonts.load('48px ZhBody')]);
  const cv=document.createElement('canvas');cv.width=W;cv.height=H;
  const c=cv.getContext('2d');if(!c)throw Error('2D canvas unavailable');
  c.imageSmoothingQuality='high';c.textAlign='center';c.textBaseline='middle';
  const d=words[l],en=words[0],serif='ZhTitle, Georgia, serif',body='ZhBody, Arial, sans-serif';
  function image(im,x,y,width,angle=0,shadow=true){
   c.save();c.translate(x,y);c.rotate(angle*Math.PI/180);
   if(shadow){c.shadowColor='rgba(3,2,9,.87)';c.shadowBlur=28;c.shadowOffsetY=22}
   const h=width*im.naturalHeight/im.naturalWidth;
   c.drawImage(im,-width/2,-h/2,width,h);c.restore()
  }
  function line(str,y,size,color=paper,tracking=0,face=serif,max=1210){
   c.save();c.fillStyle=color;
   const fit=()=>{c.font='400 '+size+'px '+face;c.letterSpacing=tracking+'px'};
   fit();if(c.measureText(str).width>max){size*=max/c.measureText(str).width;tracking*=.8;fit()}
   c.shadowColor='#08091399';c.shadowOffsetY=3;c.shadowBlur=16;
   c.fillText(str,W/2+tracking/2,y,max);c.restore();
  }
  function passage(str,mid,fs,dy){
   const lines=str.split('\n');let size=fs;
   c.save();c.font='400 '+fs+'px '+serif;c.letterSpacing='2px';
   for(const v of lines)size=Math.min(size,1200/Math.max(1,c.measureText(v).width)*fs);
   c.restore();
   lines.forEach((v,j)=>line(v,mid+(j-(lines.length-1)*.5)*dy,size,paper,2));
  }
  // A portrait study of the reference shop fades into the same dark ink as the site.
  c.fillStyle='#0c1017';c.fillRect(0,0,W,H);
  const height=[1270,1360,1640][i];
  c.drawImage(scene,0,0,W,H);
  const fade=c.createLinearGradient(0,0,0,height);
  fade.addColorStop(0,i===0?'#0c101714':'#0c101787');
  fade.addColorStop(.42,i===0?'#0c101764':'#0c10178c');
  fade.addColorStop(.93,'#0c1017');c.fillStyle=fade;c.fillRect(0,0,W,H);
  const caption=d.labels.slice(1).join('   ·   ');
  function boxArt(x,y,diameter){
   c.save();const disk=c.createRadialGradient(x-.25*diameter,y-.1*diameter,0,x,y,.5*diameter);
   disk.addColorStop(0,'#74529b');disk.addColorStop(.65,'#55377f');disk.addColorStop(1,'#42327e');
   c.fillStyle=disk;c.beginPath();c.arc(x,y,.5*diameter,0,Math.PI*2);c.fill();c.restore();
   image(box,x,y,diameter*1.28);image(wand,x,y,diameter*1.45,54);
  }
  if(i===0){
   boxArt(720,552,680);
   if(l)line(en.wood.toUpperCase(),1085,34,gold,9,'Georgia,serif');
   line(d.wood,1238,l?158:132,paper,l?22:5);
   line(caption,1426,l?56:50,mist,2,body);
   line(d.tagline,d.custom?1649:1614,66,paper,3);
   if(!d.custom)line(l?'奥利凡德先生':'Mr Ollivander',1718,34,gold,4,body);
  }else if(i===1){
   if(l)line(en.labels[1].toUpperCase(),215,32,gold,9,'Georgia,serif');
   line(d.labels[1],348,l?114:98,paper,8);
   image(grip,881,858,1690,-19);
   passage(d.cardCore,1438,64,114);
  }else{
   image(wand,718,715,1524,-39);
   passage(d.cardWood,1477,64,119);
  }
  line('0'+(i+1)+'  /  03',1810,32,gold,5,'Georgia,serif');
  return await new Promise((yes,no)=>cv.toBlob(b=>b?yes(b):no(Error('PNG export')),'image/png'));
 }
 async function display(i){
  const ticket=++serial;photo=(i+3)%3;
  save.removeAttribute('href');save.setAttribute('aria-disabled','true');
  one('#number').textContent=(photo+1)+' / 3';
  const blob=await compose(photo,lang);
  if(ticket!==serial)return;
  const url=URL.createObjectURL(blob);poster.src=url;
  if(prev)URL.revokeObjectURL(prev);prev=url;
  save.href=url;save.download=projectName.replace(/\.3mf$/i,'')+'-0'+(photo+1)+'.png';save.removeAttribute('aria-disabled');
 }
 function change(i){display(i).catch(()=>{one('#number').textContent=lang?'请用浏览器打开此页':'Open in a browser'})}
 one('#album').onclick=()=>{dialog(dlg);change(0)};
 all('[data-slide]').forEach(b=>b.onclick=()=>change(photo+Number(b.dataset.slide)));
 dlg.addEventListener('keydown',e=>{if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();change(photo+(e.key==='ArrowRight'?1:-1))}});
 let x=null;
 poster.ontouchstart=e=>x=e.touches[0].clientX;
 poster.ontouchend=e=>{let delta=x-e.changedTouches[0].clientX;if(Math.abs(delta)>55)change(photo+Math.sign(delta))};
})();
