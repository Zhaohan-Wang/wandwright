'use strict';
const $=id=>document.getElementById(id), D=JSON.parse($('data').textContent), list=Object.keys(D).sort();
const pi=Math.PI, tau=pi*2, {sin,cos,min,max,abs}=Math;
const clip=(u,lo,hi)=>max(lo,min(u,hi)), ease=t=>(t=clip(t,0,1),t*t*(3-2*t));
const isLoft=n=>+n<=40, cache=new Map();
function unpack(key){
 if(cache.has(key))return cache.get(key);
 const b=atob(D[key].mesh),bytes=Uint8Array.from(b,c=>c.charCodeAt(0)),raw=bytes.buffer;
 const [nv,nf]=new Uint32Array(raw,0,2), coords=new Float32Array(raw,8,nv*3),
 faces=new Uint16Array(raw,8+nv*12,nf*3), tags=new Uint8Array(raw,8+nv*12+nf*6,nf);
 const bins=Array.from({length:81},()=>[Infinity,-Infinity,Infinity,-Infinity]);
 for(let i=0;i<coords.length;i+=3){
   const box=bins[clip(Math.round(80*coords[i]/D[key].length),0,80)],y=coords[i+1],z=coords[i+2];
   box[0]=min(box[0],y);box[1]=max(box[1],y);box[2]=min(box[2],z);box[3]=max(box[3],z);
 }
 let last=[0,0,5,5];
 const path=bins.map(([a,b,c,d])=>isFinite(a)?last=[(a+b)/2,(c+d)/2,max((b-a)/2,.7),max((d-c)/2,.7)]:last);
 const m={coords,faces,tags,path,nf,nv};
 if(cache.size>5)cache.delete(cache.keys().next().value);
 cache.set(key,m);return m;
}
// Each bit belongs to a part of the base mesh. Use those same triangles after
// grip, crest and axis edits; the donor shaft only affects the shape.
function partNames(base){
 return base.paint.style==='rings'?['实体接缝']:base.parts
}
function partTitle(base,mask=3){
 return partNames(base).filter((_,i)=>mask&(1<<i)).join('、')
}
function chooseParts(base){
 const names=partNames(base), box=$('paint');
 partMask=(1<<names.length)-1;
 box.replaceChildren();
 if(names.length===1){
   const label=document.createElement('span');label.textContent=names[0];box.append(label);
 }else{
   for(const [bit,name] of [[1,names[0]],[2,names[1]],[3,'两处']]){
     const b=document.createElement('button');
     b.textContent=name;b.dataset.mask=bit;b.setAttribute('aria-pressed',String(partMask===bit));
     b.onclick=()=>{
       partMask=bit;
       for(const item of box.children)item.setAttribute('aria-pressed',String(item===b));
       update()
     };
     box.append(b)
   }
 }
}
let key,partMask=1,mono=false,spin=false,zoom=1,angle=0,detail=false,frame=0,grab=null,lean=0;
const canvas=$('canvas'),gl=canvas.getContext('webgl',{antialias:true,alpha:true,premultipliedAlpha:false});
let gpu=null;
function prepare(){
 if(!gl)return;
 const vert=`attribute vec3 pos,norm;attribute float tag;uniform vec4 pose;uniform vec3 view;
 varying vec3 N;varying float t;
 vec3 turn(vec3 p){
 float c=cos(pose.x),s=sin(pose.x);float x=p.x,z=p.z*c+p.y*s,y=p.y*c-p.z*s;
 float a=sin(pose.y),b=cos(pose.y);return vec3(x*b-z*a,x*a+z*b,y);}
 void main(){vec3 q=turn(pos-vec3(pose.z,0.,0.));gl_Position=vec4(q.x*view.x,q.y*view.y+pose.w,q.z/350.,1.);N=turn(norm);t=tag;}`;
 const frag=`precision highp float;varying vec3 N;varying float t;uniform vec3 body,accent;uniform float chroma;
 void main(){vec3 n=normalize(N);vec3 c=mix(body,accent,t);
 vec3 light=normalize(vec3(-.4,.7,-.7));float key=max(dot(n,light),0.);
 float b=max(0.,dot(n,normalize(vec3(.25,-.92,-.26))));
 float sheen=pow(max(0.,dot(n,normalize(vec3(-.08,.46,-.95)))),32.);
 float rim=pow(1.-clamp(-n.z,0.,1.),3.);
 vec3 rgb=c*(.44+.78*key+.27*b)+mix(vec3(.23,.22,.2),vec3(.43,.39,.32),t*chroma)*sheen+vec3(.17,.21,.3)*rim+vec3(.29,.23,.16)*pow(b,19.);
 gl_FragColor=vec4(rgb,1.);}`;
 let prog=gl.createProgram();
 for(const [kind,source] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
  const sh=gl.createShader(kind);gl.shaderSource(sh,source);gl.compileShader(sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(prog,sh)
 }
 gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);gl.enable(gl.DEPTH_TEST);gl.clearColor(0,0,0,0);
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
 for(const [name,n,off] of [['pos',3,0],['norm',3,12],['tag',1,24]]){
  const i=gl.getAttribLocation(prog,name);gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,28,off);
 }
 gpu=Object.fromEntries(['body','accent','pose','view','chroma'].map(n=>[n,gl.getUniformLocation(prog,n)]));
}
function offset(mode,amplitude,x,start,end,phase){
 if(amplitude===0||x<=start||x>=end)return [0,0];
 const u=(x-start)/(end-start),w=amplitude*sin(pi*u)**2;
 switch(mode){
 case 'wave':return [0,amplitude*sin(tau*u)*sin(pi*u)];
 case 'crook':return [0,-w*3.15*u*u];
 case 'helix':return [w*cos(tau*u+phase),w*sin(tau*u+phase)];
 case 'arc':return [0,w];
 default:return [0,0];
 }
}
function rebuild(){
 const source=D[key], dest=D[$('shaft').value],p=recipe();
 if(!gl){$('poster').hidden=false;$('poster').src=source.wand;return}
 const {coords:v,faces:f,nf,path,tags}=unpack(key),other=unpack(p.shaft);
 const same=p.shaft===key;
 const xyz=new Float32Array(v),N=new Float32Array(v.length);
 const aspect=p.length/source.length;
 const changed=p.bend!==dest.bend||p.curve!==dest.curve;
 const onset=base=>base.shoulder*base.length+max(33,base.crown/2+22);
 const phase=source.phase*pi/180;
 const start=source.shoulder*p.length+max(33,source.crown/2+22);
 for(let i=0;i<xyz.length;i+=3){
   let x=v[i],u=x/source.length,y=v[i+1],z=v[i+2];
   if(u>.43&&!same){
     const j=min(79,Math.floor(80*u)),r=clip(80*u-j,0,1),fade=ease((u-.43)/.07);
     const interp=(a,k)=>a[j][k]*(1-r)+a[j+1][k]*r;
     const adjust=(z,k)=>z+fade*(interp(other.path,k)+(z-interp(path,k))*clip(interp(other.path,k+2)/interp(path,k+2),.55,1.65)-z);
     y=adjust(y,0);z=adjust(z,1)
   }
   if(x<28&&z>9.5&&p.crest)z=9.5+(z-9.5)*p.crest/source.crest;
   const a=source.band+14.5,b=source.shoulder*source.length-source.crown*.5-4;
   if(x>a&&x<b){let m=1+(p.grip-1)*ease((x-a)/7.5)*ease((b-x)/8);y*=m;z*=m}
   if(changed){
     const [oy,oz]=offset(dest.curve,dest.bend,u*dest.length,onset(dest),dest.length-dest.tip/2-2,dest.phase*pi/180);
     const [ny,nz]=offset(p.curve,p.bend,u*p.length,start,p.length-dest.tip/2-2,phase);
     y+=ny-oy;z+=nz-oz
   }
   xyz[i]=x*aspect;xyz[i+1]=y;xyz[i+2]=z
 }
 const data=new Float32Array(nf*21);
 for(let t=0;t<f.length;t+=3){
  let i=3*f[t],j=3*f[t+1],k=3*f[t+2],a=xyz[j]-xyz[i],b=xyz[j+1]-xyz[i+1],c=xyz[j+2]-xyz[i+2],d=xyz[k]-xyz[i],e=xyz[k+1]-xyz[i+1],g=xyz[k+2]-xyz[i+2];
  const x=b*g-c*e,y=c*d-a*g,z=a*e-b*d;
  for(let r=t;r<t+3;r++){let m=f[r]*3;N[m]+=x;N[m+1]+=y;N[m+2]+=z}
 }
 for(let i=0;i<N.length;i+=3){let n=Math.hypot(N[i],N[i+1],N[i+2])||1;N[i]/=n;N[i+1]/=n;N[i+2]/=n}
 for(let t=0;t<f.length;t+=3){
  const col=(tags[t/3]&partMask)?1:0;
  for(let r=t;r<t+3;r++){const o=r*7,i=3*f[r];data[o]=xyz[i];data[o+1]=xyz[i+1];data[o+2]=xyz[i+2];data[o+3]=N[i];data[o+4]=N[i+1];data[o+5]=N[i+2];data[o+6]=col}
 }
 gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);gpu.count=f.length;render();
}
function rgb(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)}
function render(){
 if(!gpu||!key)return;
 const rect=canvas.getBoundingClientRect(),w=rect.width,h=rect.height,ratio=min(2,devicePixelRatio);
 const px=Math.round(w*ratio),py=Math.round(h*ratio);
 if(canvas.width!==px||canvas.height!==py){canvas.width=px;canvas.height=py}
 gl.viewport(0,0,px,py);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const l=+$('length').value, phi=(detail?.22:.4)*min(1.2,h/w*1.6)+lean;
 const scale=(detail?1.97:1)*zoom*min(w*.95/((Math.cos(phi)*.99+.08)*l),h*.72/((abs(sin(phi))+.16)*l));
 gl.uniform3f(gpu.view,2*scale/w,2*scale/h,1);
 gl.uniform4f(gpu.pose,angle,phi,l*(detail?.222:.50),-.03);
 gl.uniform1f(gpu.chroma,mono?0:1);
 gl.uniform3fv(gpu.body,rgb(mono?'#B5B3AA':$('body').value));gl.uniform3fv(gpu.accent,rgb(mono?'#B5B3AA':$('accent').value));
 gl.drawArrays(gl.TRIANGLES,0,gpu.count);
}
function loop(){if(spin){angle+=.009;render();frame=requestAnimationFrame(loop)}}
function pressed(id,on){$(id).setAttribute('aria-pressed',String(on))}
function view(z){detail=z;zoom=1;lean=0;angle=.04;pressed('gripView',z);pressed('full',!z);render()}
canvas.onpointerdown=e=>{grab=[e.clientX,e.clientY,angle,lean];canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{if(!grab)return;angle=grab[2]+(e.clientY-grab[1])*.021;lean=clip(grab[3]+(e.clientX-grab[0])*.005,-.58,.7);render()};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>grab=null;
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=clip(zoom*Math.exp(-.0015*e.deltaY),.59,2.15);render()},{passive:false});
canvas.ondblclick=()=>view(!detail);
$('full').onclick=()=>view(false);$('gripView').onclick=()=>view(true);
$('spin').onclick=()=>{spin=!spin;pressed('spin',spin);cancelAnimationFrame(frame);loop()};
$('mono').onclick=()=>{mono=!mono;pressed('mono',mono);render()};
function recipe(){
 let p={base:key,shaft:$('shaft').value,length:+$('length').value,grip:+$('grip').value,curve:$('curve').value,bend:+$('bend').value,
         colors:[$('body').value.toUpperCase(),$('accent').value.toUpperCase()],paint:{...D[key].paint}};
 if(Math.abs(p.bend-D[p.shaft].bend)<1e-8)p.bend=D[p.shaft].bend;
 if(!isLoft(key))p.crest=+$('crest').value;
 if(p.paint.style==='structure')p.paint.features=p.paint.features.filter((_,i)=>partMask&(1<<i));
 return p
}
function showReason(changed){
 const panel=$('reason'),state=changed?'modified':'original';
 if(panel.dataset.state===state&&panel.dataset.id===key)return;
 panel.dataset.state=state;
 panel.dataset.id=key;
 $('reasonDetail').open=false;
 $('reasonOriginal').hidden=changed;
 $('reasonChanged').hidden=!changed;
 for(const field of ['habit','form','accent','contrast']){
   const id='reason'+field[0].toUpperCase()+field.slice(1);
   $(id).textContent=changed?'':D[key].reason[field]
 }
}
let pending=0;
function update(){
 const p=recipe(),base=D[key],k=p.paint.style;
 const plain=k==='rings',change=p.shaft!==key||p.length!==base.length||p.bend!==base.bend||p.curve!==base.curve||p.grip!==1||(!isLoft(key)&&p.crest!==base.crest)||p.colors.join()!==base.colors.join()||JSON.stringify(p.paint)!==JSON.stringify(base.paint);
 const same=p.colors[0]===p.colors[1];
 showReason(change);
 $('save').disabled=same;
 $('notice').textContent=same?'请选择两种不同的耗材颜色':plain?'实体接缝可拆件 · 需复核榫口':'双色整杖 · 使用 AMS，换料可能较多';
 $('desc').textContent=partTitle(base,partMask)+'　·　'+p.length+' mm　·　'+(change?'组合预览':'原款');
 $('stats').textContent=!gl?'未启用 WebGL，显示原款静态图':change?'调校预览 · 导出配方后需重新建模和切片':base.stats;
 for(const id of ['grip','length','bend','crest']){
  const control=$(id),n=+control.value;
  control.parentElement.hidden=id==='crest'&&isLoft(key);
  control.nextElementSibling.textContent=['length','bend'].includes(id)?n+' mm':Math.round(n*1000)/10+'%'
 }
 cancelAnimationFrame(pending);pending=requestAnimationFrame(rebuild)
}
function pick(n){
 key=n;const base=D[n];$('id').textContent='Nº  '+n+'　/　54';$('name').textContent=base.name;
 $('body').value=base.colors[0];$('accent').value=base.colors[1];
 $('shaft').replaceChildren(...list.filter(i=>isLoft(i)===isLoft(n)).map(i=>new Option(i+'　'+D[i].name,i)));$('shaft').value=n;
 for(const [k,v] of Object.entries({grip:1,length:base.length,bend:base.bend,curve:base.curve,crest:base.crest||1}))$(k).value=v;
 chooseParts(base);view(detail);update();
 document.querySelectorAll('.tile').forEach(b=>b.classList.toggle('current',b.dataset.id===n))
}
$('fields').oninput=e=>{
 const id=e.target.id;
 if(id==='shaft')setShaft();
 if(id==='curve'){
   if($('curve').value==='straight')$('bend').value=0;
   else if(+ $('bend').value===0)$('bend').value=3;
 }
 if(id==='bend'){
   if(+$('bend').value===0)$('curve').value='straight';
   else if($('curve').value==='straight')$('curve').value='arc';
 }
 update()
};
function setShaft(){
 const dst=D[$('shaft').value];$('bend').value=dst.bend;$('curve').value=dst.curve
}
function save(){
 const p=recipe(),a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)+'\n'],{type:'application/json'}));
 a.download='Wandwright-'+key+'-'+p.shaft+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
 $('notice').textContent='已导出配方 · 将 JSON 交给 Wandwright 制作'
}
$('save').onclick=save;$('reset').onclick=()=>pick(key);
$('draw').onclick=()=>{
 const sample=v=>v[Math.floor(Math.random()*v.length)],options=list.filter(i=>isLoft(i)===isLoft(key)&&i!==key);
 $('shaft').value=sample(options);setShaft();
 const c=D[sample(list)].colors;$('body').value=c[0];$('accent').value=c[1];update()
};
const filters={'全部':()=>true,'器形':n=>+n<=20,'草木':n=>+n>20&&+n<=40,'立体杖尾':n=>+n>40,'可拆平接':n=>D[n].paint.style==='rings'};
let visible=list;
function grid(f){
 visible=list.filter(filters[f]);$('count').textContent=visible.length;
 $('gallery').replaceChildren(...visible.map(n=>{
   const b=document.createElement('button');b.className='tile'+(n===key?' current':'');b.dataset.id=n;
   b.innerHTML='<img alt="" src="'+D[n].grip+'"><b>'+n+'</b><div>'+D[n].name+'<em>'+partTitle(D[n])+'</em></div>';
   b.onclick=()=>{pick(n);window.scrollTo(0,0)};return b
 }));
 for(const x of $('filters').children)x.setAttribute('aria-pressed',String(x.textContent===f))
}
for(const f of Object.keys(filters)){let b=document.createElement('button');b.textContent=f;b.onclick=()=>grid(f);$('filters').append(b)}
const step=i=>{const at=visible.indexOf(key);pick(visible[((at<0?(i>0?-1:0):at)+visible.length+i)%visible.length])};
$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);$('jump').onclick=()=>$('shelf').scrollIntoView();
$('guide').onclick=()=>$('help').showModal();$('close').onclick=()=>$('help').close();
prepare();grid('全部');pick(list.includes('08')?'08':list[0]);new ResizeObserver(render).observe(canvas);
