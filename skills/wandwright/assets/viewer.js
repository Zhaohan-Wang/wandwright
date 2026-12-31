/* Stand-alone mesh viewer. Geometry is in model coordinates, millimetres. */
(function () {
  'use strict';
  const el = document.getElementById('wand3d'), model = window.WAND;
  const root = document.documentElement;
  if (!el || !model) return;
  const clamp = (v,lo,hi) => Math.min(hi,Math.max(lo,v));
  const pi = Math.PI, rad = pi/180;
  function decode(str, Type) {
    const raw = atob(str), bytes = new Uint8Array(raw.length);
    for(let i=0;i<raw.length;i++) bytes[i]=raw.charCodeAt(i);
    return new Type(bytes.buffer);
  }
  function prepare() {
    const skin=decode(model.positions,Float32Array),faces=decode(model.indices,Uint32Array);
    const colors=decode(model.colors,Uint8Array),cap=model.caps;
    const join=(a,b)=>{
      const c=new a.constructor(a.length+b.length);
      c.set(a);c.set(b,a.length);return c;
    };
    const tip=cap?decode(cap.faces,Uint32Array):null;
    const tags=cap?decode(cap.colors,Uint8Array):null;
    const p=cap?join(skin,decode(cap.vertices,Float32Array)):skin;
    const f=cap?join(faces,tip):faces;
    const ids=cap?join(colors,tags):colors;
    const count=p.length/3,n=new Float32Array(p.length),occ=new Float32Array(count);
    if(!count||f.length!==ids.length*3||!f.length)throw Error('Empty mesh');
    const palette=model.palette.map(hex=>[1,3,5].map(j=>Math.pow(parseInt(hex.slice(j,j+2),16)/255,2.2)));
    // Draw the four physical pieces independently. The new faces are just
    // the real keyed interfaces. All visible skin uses the original vertices.
    function batches(tris,paint,offset){
      const sections=cap?[1,0,palette.length-1,0]:palette.map((_,i)=>i);
      const groups=sections.map((id,part)=>({part,color:palette[id],size:0,at:0}));
      const part=new Uint8Array(paint.length);
      for(let j=0;j<paint.length;j++){
        const k=j*3,c=paint[j];
        let section=c;
        if(cap){
          const x=p[3*Math.min(tris[k],tris[k+1],tris[k+2])],s=model.seams;
          section=c===0?(x<(s[1]+s[2])*.5?1:3):(x<(s[0]+s[1])*.5?0:2);
        }
        part[j]=section;groups[section].size+=3;
      }
      let start=offset;
      for(const g of groups){g.first=start;start+=g.size}
      const idx=new Uint32Array(tris.length);
      for(let j=0;j<tris.length;j+=3){
        const g=groups[part[j/3]],k=g.first+g.at-offset;g.at+=3;
        idx[k]=tris[j];idx[k+1]=tris[j+1];idx[k+2]=tris[j+2];
      }
      return {idx,groups};
    }
    const full=batches(faces,colors,0);
    let idx=full.idx,lite=full.groups,ends=[];
    if(model.lite){
      const lower=batches(decode(model.lite,Uint32Array),decode(model.paints,Uint8Array),idx.length);
      idx=join(idx,lower.idx);lite=lower.groups;
    }
    if(cap){
      const last=batches(tip,tags,idx.length);
      idx=join(idx,last.idx);ends=last.groups;
    }
    const paints=new Uint8Array(count);
    for(let i=0;i<f.length;i+=3){
      const a=f[i]*3,b=f[i+1]*3,c=f[i+2]*3,id=ids[i/3];
      paints[f[i]]|=1<<id;paints[f[i+1]]|=1<<id;paints[f[i+2]]|=1<<id;
      const x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2];
      const u=p[c]-p[a],v=p[c+1]-p[a+1],w=p[c+2]-p[a+2];
      const nx=y*w-z*v, ny=z*u-x*w, nz=x*v-y*u;
      for(let j=i;j<i+3;j++) {
        const h=f[j]*3;
        n[h]+=nx; n[h+1]+=ny; n[h+2]+=nz;
      }
    }
    for(let i=0;i<n.length;i+=3) {
      const inv=1/(Math.hypot(n[i],n[i+1],n[i+2])||1);
      n[i]*=inv;n[i+1]*=inv;n[i+2]*=inv;
    }
    // Diffuse neighbouring positions over the indexed mesh to estimate local
    // concavity. Smoothed normals and cavity shading cross paint boundaries.
    const deg=new Uint16Array(count), next=new Float32Array(p.length), cur=p.slice();
    for(let i=0;i<f.length;i++) deg[f[i]]++;
    for(let pass=0;pass<9;pass++) {
      next.fill(0);
      for(let i=0;i<f.length;i+=3) {
        const a=f[i]*3,b=f[i+1]*3,c=f[i+2]*3;
        for(let j=0;j<3;j++) {
          next[a+j]+=cur[b+j];
          next[b+j]+=cur[c+j];
          next[c+j]+=cur[a+j];
        }
      }
      for(let v=0;v<count;v++) {
        let h=3*v,d=1/deg[v];
        for(let i=h;i<h+3;i++) cur[i]=.5*(cur[i]+next[i]*d);
        if(pass===2||pass===8) {
          const depth=(cur[h]-p[h])*n[h]+(cur[h+1]-p[h+1])*n[h+1]+(cur[h+2]-p[h+2])*n[h+2];
          occ[v]+=clamp(depth*(pass===2?3.6:1.8),-.038,.36);
        }
      }
    }
    const packed=new Float32Array(count*7);
    // The shoulder can be a single boundary or a double band with a separate cuff.
    let cuts=0,sum=0,lo=Infinity,hi=0;
    // A half-millimetre radial envelope fits all roll angles, including the
    // hidden side of an asymmetric handle. No vertex scans during animation.
    const profile=new Float32Array(Math.ceil(model.length*2)+1);
    for(let i=0;i<count;i++) {
      for(let k=0;k<3;k++) {
        packed[i*7+k]=p[i*3+k];packed[i*7+3+k]=n[i*3+k];
      }
      packed[i*7+6]=1-occ[i];
      if(i*3>=skin.length)continue;
      const x=p[3*i];
      const slot=clamp(Math.round(x*2),0,profile.length-1);
      profile[slot]=Math.max(profile[slot],Math.hypot(p[3*i+1],p[3*i+2]));
      if((paints[i] & (paints[i]-1)) && x>model.length*.20 && x<model.length*.56) {
        sum+=x;cuts++;lo=Math.min(lo,x);hi=Math.max(hi,x);
      }
    }
    const neck=cuts?sum/cuts:model.length*.35;
    return {packed,idx,groups:full.groups,lite,ends,neck,lo:cuts?lo:neck-22,hi:cuts?hi:neck+22,
      profile,pierced:skin.length*2===faces.length};
  }
  const vsrc=`
    attribute vec3 aP, aN;
    attribute float aAO;
    uniform mat3 uR;
    uniform vec3 uCenter;
    uniform vec2 uScale,uOrigin;
    varying vec3 N,P;
    varying float ao;
    void main(){
      vec3 pt=uR*(aP-uCenter);
      gl_Position=vec4(uOrigin+uScale*pt.xy,-pt.z/440.0,1.0);
      N=uR*aN;
      P=aP;
      ao=aAO;
    }`;
  const fsrc=`
    #ifdef GL_FRAGMENT_PRECISION_HIGH
      precision highp float;
    #else
      precision mediump float;
    #endif
    uniform vec3 uPaint;
    uniform float uDetail,uGlow;
    uniform vec4 uCrop;
    uniform vec3 uEdges;
    uniform vec2 uAxis;
    varying vec3 N,P;
    varying float ao;
    float hash(vec3 p){
      p=fract(p*vec3(.1031,.1030,.0973));
      p+=dot(p,p.yxz+33.33);
      return fract((p.x+p.y)*p.z);
    }
    float panel(vec3 r,vec3 c,vec3 a,float width,float lengthwise){
      vec3 v=r-normalize(c);
      float x=dot(v,normalize(a));
      return exp(-max(0.,dot(v,v)-x*x)/width-x*x/lengthwise);
    }
    void main(){
      // Keep the strip lights parallel to the wand as the layout changes.
      vec3 n=normalize(vec3(dot(N.xy,uAxis),dot(N.xy,vec2(-uAxis.y,uAxis.x)),N.z));
      vec3 view=vec3(0.,0.,1.);
      vec3 refl=reflect(-view,n);
      float fres=pow(1.-clamp(n.z,0.,1.),3.);
      // Broad warm softbox, cool return, and two narrow silk highlights.
      float key=max(0.,dot(n,normalize(vec3(-.40,.81,.50))));
      float bounce=max(0.,dot(n,normalize(vec3(.5,-.72,.15))));
      float rear=max(0.,dot(n,normalize(vec3(.35,.66,-.68))));
      float side=panel(refl,vec3(-.25,.91,.42),vec3(.97,.25,0.),.115,1.34);
      float line=panel(refl,vec3(-.26,.86,.47),vec3(.96,.28,0.),.013,1.15);
      float fill=panel(refl,vec3(.24,-.97,-.24),vec3(.97,.24,0.),.070,1.3);
      float front=panel(refl,vec3(-.58,.36,.76),vec3(.72,.42,.40),.23,.84);
      vec3 base=uPaint;
      vec3 tint=mix(vec3(1.),sqrt(base),.55);
      vec3 diff=vec3(.151,.137,.223)+vec3(1.14,1.05,.96)*key+
          vec3(.24,.22,.42)*bounce+vec3(.69,.63,.82)*rear+
          vec3(.20,.21,.23)*max(n.z,0.);
      vec3 spec=tint*(vec3(1.,.946,.81)*(.179*side+.12*line+.047*front)+
          vec3(.72,.63,1.)*(.142*fill+.15*fres)+vec3(1.,.83,.56)*rear*rear*.32);
      vec3 rgb=(base*diff+spec)*ao;
      // Roll bright edges off gradually, preserving the colour of pale inlays.
      float value=max(max(rgb.r,rgb.g),rgb.b);
      if(value>.68)rgb*=(1.-.32*exp(-3.125*(value-.68)))/value;
      // A restrained surface grain only resolves at high magnification.
      rgb*=1.+uDetail*(hash(floor(P*15.))-.5)*.064;
      rgb+=.002*hash(gl_FragCoord.xyz);
      vec2 lo=gl_FragCoord.xy-uCrop.xy,hi=uCrop.zw-gl_FragCoord.xy;
      float a=smoothstep(0.,uEdges.x,lo.x)*smoothstep(0.,uEdges.y,min(lo.y,hi.y))*smoothstep(0.,uEdges.z,hi.x);
      gl_FragColor=vec4(a*min(vec3(1.),uGlow*pow(clamp(rgb,0.,1.),vec3(.454545))),a);
    }`;
  let gl, mesh, draw, stopped=false, frame=0, spin=false;
  const L=Number(model.length);
  const state={x:L/2,y:0,z:0,yaw:0,roll:0,angle:0,scale:1};
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  let mode='full',frames,flight=null,drift=null,last=0;
  let w=1,h=1;
  function initGPU() {
    gl=el.getContext('webgl',{alpha:true,antialias:true,depth:true,premultipliedAlpha:true});
    if(!gl) throw Error('WebGL unavailable');
    if(!mesh) mesh=prepare();
    const program=gl.createProgram();
    for(const [type,source] of [[gl.VERTEX_SHADER,vsrc],[gl.FRAGMENT_SHADER,fsrc]]) {
      const shader=gl.createShader(type);
      gl.shaderSource(shader,source);gl.compileShader(shader);
      if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program,shader);gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const uniforms={};
    for(const name of ['uR','uCenter','uScale','uOrigin','uCrop','uEdges','uGlow','uDetail','uPaint','uAxis']) uniforms[name]=gl.getUniformLocation(program,name);
    const indexed=!!gl.getExtension('OES_element_index_uint');
    function buffer(target,data) {
      gl.bindBuffer(target,gl.createBuffer());
      gl.bufferData(target,data,gl.STATIC_DRAW);
    }
    if(indexed) {
      buffer(gl.ARRAY_BUFFER,mesh.packed);
      buffer(gl.ELEMENT_ARRAY_BUFFER,mesh.idx);
    } else {
      const expanded=new Float32Array(mesh.idx.length*7);
      for(let i=0;i<mesh.idx.length;i++)
        for(let j=0;j<7;j++) expanded[7*i+j]=mesh.packed[7*mesh.idx[i]+j];
      buffer(gl.ARRAY_BUFFER,expanded);
    }
    for(const [name,size,offset] of [['aP',3,0],['aN',3,12],['aAO',1,24]]) {
      const loc=gl.getAttribLocation(program,name);
      gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,size,gl.FLOAT,false,28,offset);
    }
    gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.clearColor(0,0,0,0);
    draw=(p,box)=>{
      const {r,scale}=camera(p);
      const sx=el.width/box.width,sy=el.height/box.height;
      const x=(p.cx-box.left)/box.width,y=(p.cy-box.top)/box.height;
      const dx=(p.left-box.left)*sx,dy=(p.top-box.top)*sy;
      gl.uniform2f(uniforms.uOrigin,2*x-1,1-2*y);
      gl.uniform4f(uniforms.uCrop,dx,el.height-dy-p.height*sy,dx+p.width*sx,el.height-dy);
      gl.uniform3f(uniforms.uEdges,Math.max(.1,p.edgeX*sx),Math.max(.1,p.edgeY*sy),Math.max(.1,p.edgeR*sx));
      gl.uniform1f(uniforms.uGlow,p.glow);
      gl.viewport(0,0,el.width,el.height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniformMatrix3fv(uniforms.uR,false,r);
      gl.uniform2f(uniforms.uAxis,Math.cos(p.angle),Math.sin(p.angle));

      gl.uniform2f(uniforms.uScale,scale*2/box.width,scale*2/box.height);
      gl.uniform1f(uniforms.uDetail,clamp((scale-5)/20,0,1));
      const moving=trip||flight||spin||drift;
      const groups=moving?mesh.lite:mesh.groups;
      for(const g of (p.gap>0?groups.concat(mesh.ends):groups)){
        gl.uniform3f(uniforms.uCenter,p.x-g.part*(p.gap||0),p.y,p.z);
        gl.uniform3fv(uniforms.uPaint,g.color);
        if(indexed) gl.drawElements(gl.TRIANGLES,g.size,gl.UNSIGNED_INT,g.first*4);
        else gl.drawArrays(gl.TRIANGLES,g.first,g.size);
      }
    };
  }
  function camera(p=state){
    const ca=Math.cos(p.angle),sa=Math.sin(p.angle);
    const cy=Math.cos(p.yaw),sy=Math.sin(p.yaw);
    const cr=Math.cos(p.roll),sr=Math.sin(p.roll);
    const r=[ca*cy,sa*cy,-sy, -sa*cr+ca*sy*sr,ca*cr+sa*sy*sr,cy*sr,
      sa*sr+ca*sy*cr,-ca*sr+sa*sy*cr,cy*cr];
    return {r,scale:p.scale};
  }
  // Project each slice of the envelope onto both screen axes. Previewing a
  // collar or handle deliberately allows the rest of the shaft to continue
  // past the frame. The complete feature, including its underside, fits.
  function compose(start,end,yaw,roll,diagonal){
    const x=(start+end)/2;
    const angle=Math.atan2(h*diagonal,w);
    const cx=Math.cos(angle)*Math.cos(yaw*rad);
    const cy=Math.sin(angle)*Math.cos(yaw*rad);
    const rx=Math.sqrt(1-cx*cx),ry=Math.sqrt(1-cy*cy);
    let mx=0,my=0;
    for(let j=0;j<mesh.profile.length;j++){
      const at=j/2;
      if(at<start-.25||at>end+.25||!mesh.profile[j])continue;
      const distance=Math.abs(at-x)+.25,radius=mesh.profile[j];
      mx=Math.max(mx,cx*distance+rx*radius);
      my=Math.max(my,cy*distance+ry*radius);
    }
    return {x,y:0,z:0,angle,yaw:yaw*rad,roll:roll*rad,scale:Math.min(.465*w/mx,.455*h/my)};
  }
  function layouts(){
    const vertical=clamp((h/w-.43)/.61,0,1);
    return {
      full:compose(0,L,4,mesh.pierced?-87:-58,.72+.26*vertical),
      grip:compose(0,mesh.hi+2,3,mesh.pierced?-92:-45,.46+.54*vertical),
      joint:compose(mesh.lo-3,mesh.hi+3,8,-73,.43+.57*vertical),
      seal:{x:6,y:0,z:0,angle:18*rad,yaw:76*rad,roll:-18*rad,scale:Math.min(w,h)/27}
    };
  }
  // One live mesh, three compositions. Keep the inspection camera separate:
  // framing the cover or the print detail must never erase a visitor's pose.
  const page=document.body, pages=Array.from(document.querySelectorAll('main>.leaf'));
  const anchors=[document.querySelector('.medallion'),document.querySelector('.scene'),document.querySelector('#printing figure img')];
  const depth=document.querySelector('#depth');
  const mix=(a,b,t)=>a+(b-a)*t;
  const smooth=x=>{const t=clamp(x,0,1);return t*t*t*(10+t*(6*t-15))};
  const short=a=>Math.atan2(Math.sin(a),Math.cos(a));
  let active=+page.dataset.index, trip=null, current=null, bounds=null, clearTouches=()=>{};
  let exploded=false;
  let alpha=pages.map((_,i)=>+(i===active));
  const stage=()=>({left:0,top:0,width:page.clientWidth,height:page.clientHeight});
  function placeCanvas(box,travelling){
    bounds=box;
    const {left,top,width,height}=box;
    Object.assign(el.style,{left:left+'px',top:top+'px',width:width+'px',height:height+'px'});
    const density=travelling?Math.min(1.6,devicePixelRatio||1):active===0?3:Math.min(2.5,Math.max(1.25,devicePixelRatio||1));
    const dpr=Math.min(density,Math.sqrt((travelling?2400000:4400000)/(width*height)),4096/width,4096/height);
    const x=Math.max(1,Math.round(width*dpr)),y=Math.max(1,Math.round(height*dpr));
    if(el.width!==x)el.width=x;
    if(el.height!==y)el.height=y;
  }
  function sizeCamera(box){
    const before=frames;
    if(before&&w===box.width&&h===box.height)return;
    w=box.width;h=box.height;
    frames=layouts();
    if(!before||flight){
      flight=null;Object.assign(state,frames[mode]);
    }else{
      state.scale*=frames[mode].scale/before[mode].scale;
      state.angle=frames[mode].angle;
    }
  }
  // Orthographic views match the focus, span and optical axis in studio_render.py.
  function target(i){
    const box=anchors[i].getBoundingClientRect();
    const cx=box.left+box.width/2,cy=box.top+box.height/2;
    if(i===1)sizeCamera(box);
    const grip=i===2,hero=i===0;
    const span=grip?Math.min(box.width,box.height*4.1):hero?box.width*1.11:box.width;
    const beta=grip?.10:.18;
    const pose=i===1?{...state}:{
      x:L*(grip?.203:.5),y:0,z:0,
      angle:grip?0:-54*rad,roll:Math.atan2(-1,beta),
      yaw:Math.atan2(grip?.19:.10,Math.hypot(1,beta)),scale:span/(L*(grip?.452:1.045))
    };
    pose.gap=0;
    if(grip&&exploded){
      pose.gap=30;
      // Keep all three keyed ends in view and let the long tip run off the right edge.
      const spanMM=model.seams[2]+3*pose.gap+30;
      pose.x=spanMM/2-5;pose.scale=span/spanMM;
      pose.yaw=-8*rad;pose.roll=-75*rad;
    }
    const width=hero?box.width*1.29:grip?span:box.width;
    const height=hero?width:box.height;
    const crop=i===1&&mode!=='full';
    return {...pose,cx,cy,width,height,left:cx-width/2,top:cy-height/2,
      edgeX:crop?width*.04:0,edgeY:crop?height*.05:0,edgeR:grip?width*.07:crop?width*.04:0,
      glow:hero?1.16:1,depth:+(i===1)};
  }
  function paint(p){
    current=p;
    draw(p,bounds);
  }
  function still(){
    if(active===1)Object.assign(current,state);
    paint(current);
  }
  function settle(){
    trip=null;
    delete page.dataset.moving;
    pages.forEach((node,i)=>{
      node.removeAttribute('data-leaving');node.removeAttribute('inert');
      node.style.opacity='';node.style.removeProperty('--lift');alpha[i]=+(active===i);
    });
    el.tabIndex=active===1?0:-1;
    el.setAttribute('aria-hidden',String(active!==1));
    depth.style.opacity=String(+(active===1));
    if(stopped)return;
    const pose=target(active);
    if(pose.width<1||pose.height<1)return;
    placeCanvas(pose,false);paint(pose);
  }
  function resize(){
    if(stopped)return;
    if(!trip){settle();return}
    const screen=stage();
    placeCanvas(screen,true);
    trip.to=target(active);
    paint(current);
  }
  // Cubic Bezier camera keys, expressed as fractions of the distance
  // between the measured source and destination. The apex adds a small
  // barrel roll so that highlights move independently of the silhouette.
  function travel(now){
    const {from:a,to:b,start,duration,bend,lift,bank,alpha:was,dir}=trip;
    const t=clamp((now-start)/duration,0,1);
    if(t>=1||reduced.matches){settle();return}
    const u=t*t*(3-2*t), arc=4*u*(1-u), lerp=k=>mix(a[k],b[k],u);
    const scale=a.scale*Math.pow(b.scale/a.scale,u);
    // Perspective-free screen pan: do not catapult a magnified pommel
    // through the frame when the camera changes its pivot.
    const q=u*b.scale/scale;
    const ratio=Math.abs(b.scale-a.scale)<.0001?u:
      (1-a.scale/scale)/(1-a.scale/b.scale);
    const pivot=k=>mix(a[k],b[k],Number.isFinite(ratio)?ratio:q);
    const turn=k=>a[k]+short(b[k]-a[k])*u;
    const p={cx:lerp('cx')+bend*arc,cy:lerp('cy')-lift*arc,
      scale,x:pivot('x'),y:pivot('y'),z:pivot('z'),
      angle:turn('angle'),roll:turn('roll')+bank*arc,yaw:turn('yaw')+arc*rad*5,
      width:lerp('width'),height:lerp('height'),edgeX:lerp('edgeX'),edgeR:lerp('edgeR'),edgeY:lerp('edgeY'),
      gap:lerp('gap'),glow:lerp('glow'),depth:lerp('depth')};
    // Open up the crop in transit. A phone is narrower than the rod halfway
    // through its turn. Keep the pommel in shot while the shaft swings by.
    if(!trip.fit)p.width+=arc*bounds.width*.85;p.height+=arc*bounds.height*.34;
    if(trip.whole){
      const need=L*(Math.abs(Math.cos(p.angle)*Math.cos(p.yaw))+.04);
      const available=Math.min(p.cx,bounds.width-p.cx)*1.88;
      p.scale=Math.min(p.scale,Math.max(.15,available/need));
    }else if(!trip.fit && p.x<=L*.51&&p.y===0&&p.z===0){
      const margin=14-Math.min(14,p.cx-p.x*p.scale*Math.cos(p.angle)*Math.cos(p.yaw));
      p.cx+=Math.min(bounds.width*.065,margin)*arc;
    }
    if(trip.fit){
      p.x=lerp('x');p.scale=lerp('scale');
    }
    p.left=p.cx-p.width/2;p.top=p.cy-p.height/2;
    paint(p);
    if(trip.fit)return;
    depth.style.opacity=String(p.depth);
    for(const [i,node] of pages.entries()){
      if(i!==active&&!was[i])continue;
      alpha[i]=i===active?mix(was[i],1,smooth((t-.44)/.52)):was[i]*(1-smooth(t/.37));
      node.style.opacity=String(alpha[i]);
      node.style.setProperty('--lift',((i===active?1:-1)*dir*9*(1-alpha[i]))+'px');
    }
  }
  function turnPage(i){
    const prev=active;
    active=i;
    if(stopped||!current||i===prev){
      if(!stopped)resize();
      return;
    }
    clearTouches();interrupt();last=0;
    const dir=Math.sign(i-prev);
    if(document.activeElement===el)el.blur();
    if(reduced.matches||document.hidden){settle();return}
    const a={...current},b=target(i),screen=stage();
    const stride=Math.min(screen.width,screen.height),long=Math.abs(i-prev)===2;
    const duration=long?900:prev===0||i===0?790:720;
    const distance=Math.max(Math.abs(Math.log(b.scale/a.scale)),Math.hypot(b.cx-a.cx,b.cy-a.cy)/stride,Math.abs(short(b.angle-a.angle)));
    const k=trip?clamp(Math.sqrt(distance/1.2),.38,1):1;
    trip={from:a,to:b,alpha:alpha.slice(),dir,start:performance.now(),duration:duration*k,
      bend:stride*(long?.032:.018)*k,lift:stride*(long?-.12:.033)*k,
      bank:rad*(long?27:16)*k};
    trip.whole=Math.abs(a.x-L/2)<.01&&Math.abs(b.x-L/2)<.01&&a.scale*L<screen.height*1.65+screen.width&&b.scale*L<screen.height*1.65+screen.width;
    el.tabIndex=-1;
    page.dataset.moving='1';
    pages.forEach((node,j)=>{
      node.toggleAttribute('data-leaving',j!==i&&alpha[j]>.0001);
      node.toggleAttribute('inert',j!==i);node.style.opacity=String(alpha[j]);
    });
    placeCanvas(screen,true);
    travel(trip.start);schedule();
  }

  window.wandAssembly=on=>{
    if(!model.caps||on===exploded||stopped)return;
    exploded=on;
    if(active!==2||!current)return;
    if(trip&&!trip.fit){trip.to=target(2);return}
    if(reduced.matches){settle();return}
    trip={from:current,to:target(2),alpha:alpha.slice(),fit:true,start:performance.now(),
          duration:610,bend:0,lift:0,bank:0,dir:0};
    page.dataset.moving='1';
    placeCanvas(stage(),true);travel(trip.start);schedule();
  };
  function glide(to,ms){
    drift=null;
    if(!ms||reduced.matches){flight=null;Object.assign(state,to);}
    else flight={from:{...state},to,start:performance.now(),duration:ms};
    schedule();
  }
  function animate(now){
    frame=0;
    if(stopped)return;
    if(trip){
      travel(now);
      if(trip)schedule();
      return;
    }
    if(active!==1||!current)return;
    const dt=last?clamp(now-last,0,60):0;last=now;
    if(flight){
      const {from,to,start,duration}=flight;
      const t=reduced.matches?1:clamp((now-start)/duration,0,1);
      const u=t*t*t*(10+t*(6*t-15));
      // Interpolate magnification logarithmically and pan in projected space.
      state.scale=from.scale*Math.pow(to.scale/from.scale,u);
      const q=Math.abs(to.scale-from.scale)<.0001?u:
        (1-from.scale/state.scale)/(1-from.scale/to.scale);
      for(const k of ['x','y','z'])state[k]=from[k]+q*(to[k]-from[k]);
      for(const k of ['angle','yaw','roll'])state[k]=from[k]+u*short(to[k]-from[k]);
      if(t>=1){Object.assign(state,to);flight=null;}
    }else if(drift&&!reduced.matches){
      // Integrate exponential decay exactly, independent of refresh rate.
      const decay=Math.exp(-dt/163),step=163*(1-decay);
      drift.apply(drift.x*step,drift.y*step);
      drift.x*=decay;drift.y*=decay;
      if(Math.hypot(drift.x,drift.y)<.012)drift=null;
    }else if(spin){
      state.roll=short(state.roll+dt*.00063);
    }else drift=null;
    still();
    if(spin||flight||drift)schedule();
  }
  function schedule(){if(!frame&&!stopped)frame=requestAnimationFrame(animate);}
  function setSpin(on){
    if(spin===on)return spin;
    drift=null;spin=on;last=0;
    el.dispatchEvent(new CustomEvent('wandspin',{detail:spin,bubbles:true}));
    schedule();return spin;
  }
  function preset(next){
    if(active!==1||stopped)return false;
    if(trip)settle();
    if(next==='spin')return setSpin(!spin);
    if(next==='reset')next='full';
    if(next==='zoomIn'||next==='zoomOut'){
      if(!frames)return false;
      setSpin(false);
      const target=flight?flight.to:state;
      const scale=clampScale(target.scale*(next==='zoomIn'?1.38:1/1.38));
      glide({...target,scale},flight?240:165);return true;
    }
    if(!['full','grip','seal','joint'].includes(next))return false;
    setSpin(false);mode=next;
    if(frames)glide(frames[mode],mode==='seal'?490:420);
    el.dispatchEvent(new CustomEvent('wandview',{detail:mode,bubbles:true}));
    return true;
  }
  function move(dx,dy){
    const {r,scale}=camera();
    const shift=j=>(dx*r[j]-dy*r[j+1])/scale;
    state.x=clamp(state.x-shift(0),-.25,L+.25);
    state.y-=shift(3);state.z-=shift(6);
    const f=Math.max(1,Math.hypot(state.y,state.z)/Math.min(8,.375*Math.min(w,h)/scale));
    state.y/=f;state.z/=f;
  }
  function orbit(dx,dy){
    const c=Math.cos(state.angle),s=Math.sin(state.angle);
    const along=dx*c-dy*s,across=dx*s+dy*c;
    state.yaw=short(state.yaw+along*pi/Math.max(245,Math.hypot(w,h)*.87));
    state.roll=short(state.roll+across*2*pi/Math.max(235,Math.min(w,h)*1.26));
  }
  function clampScale(k){
    return clamp(k,frames.full.scale*.72,Math.min(w,h)/6);
  }
  function zoom(x,y,factor){
    const before=state.scale,box=el.getBoundingClientRect();
    state.scale=clampScale(before*factor);
    const k=1-state.scale/before;
    move((x-box.left-w/2)*k,(y-box.top-h/2)*k);
  }
  function interrupt(){flight=drift=null;setSpin(false);}
  function bind(){
    const points=new Map();
    clearTouches=()=>{
      for(const id of points.keys())if(el.hasPointerCapture(id))el.releasePointerCapture(id);
      points.clear();tap=velocity=null;canTap=false;
    };
    const pair=()=>{
      const [u,v]=points.values();
      return [(u.x+v.x)/2,(u.y+v.y)/2,Math.max(1,Math.hypot(u.x-v.x,u.y-v.y))];
    };
    let tap=null,canTap=false,tapX=0,tapY=0,velocity=null;
    el.style.touchAction='none';
    el.addEventListener('pointerdown',ev=>{
      if(!frames||(ev.button!==0&&ev.button!==1))return;
      interrupt();velocity=null;el.setPointerCapture(ev.pointerId);
      points.set(ev.pointerId,{x:ev.clientX,y:ev.clientY,t:ev.timeStamp});
      canTap=points.size===1;tapX=ev.clientX;tapY=ev.clientY;
      if(!canTap)tap=null;
    });
    el.addEventListener('pointermove',ev=>{
      const p=points.get(ev.pointerId);if(!p)return;
      const a=points.size>=2?pair():null;
      const dx=ev.clientX-p.x,dy=ev.clientY-p.y,dt=clamp(ev.timeStamp-p.t,6,72);
      p.x=ev.clientX;p.y=ev.clientY;p.t=ev.timeStamp;
      if(Math.hypot(tapX-ev.clientX,tapY-ev.clientY)>6)canTap=false;
      if(a) {
        const b=pair();zoom(a[0],a[1],b[2]/a[2]);move(b[0]-a[0],b[1]-a[1]);
        velocity=null;
      }else{
        const apply=ev.shiftKey||ev.buttons===4?move:orbit;
        apply(dx,dy);
        if(!velocity||apply!==velocity.apply)velocity={apply,x:0,y:0};
        const m=1-Math.exp(-dt/31);
        velocity.x+=(clamp(dx/dt,-1.4,1.4)-velocity.x)*m;
        velocity.y+=(clamp(dy/dt,-1.4,1.4)-velocity.y)*m;
      }
      schedule();
    });
    function end(ev){
      const p=points.get(ev.pointerId);
      if(!p||!points.delete(ev.pointerId))return;
      if(canTap&&ev.pointerType==='touch'&&ev.type==='pointerup'){
        if(tap&&ev.timeStamp-tap.t<330&&Math.hypot(tap.x-ev.clientX,tap.y-ev.clientY)<32){
          preset('reset');tap=null;
        }else tap={t:ev.timeStamp,x:ev.clientX,y:ev.clientY};
      }
      if(!canTap&&!points.size&&!reduced.matches&&velocity&&ev.type==='pointerup'&&ev.timeStamp-p.t<65){
        drift=velocity;last=performance.now();schedule();
      }
      canTap=false;velocity=null;
    }
    for(const type of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(type,end);
    el.addEventListener('dblclick',ev=>{if(ev.sourceCapabilities?.firesTouchEvents!==true)preset('reset')});
    el.addEventListener('wheel',ev=>{
      if(!ev.ctrlKey||!frames)return;
      ev.preventDefault();interrupt();
      const k=ev.deltaMode===1?15:ev.deltaMode===2?h:1;
      zoom(ev.clientX,ev.clientY,Math.exp(clamp(-ev.deltaY*k*.008,-.5,.5)));
      schedule();
    },{passive:false});
    el.addEventListener('keydown',ev=>{
      if(ev.ctrlKey||ev.metaKey||ev.altKey)return;
      const command=({'+':'zoomIn','=':'zoomIn','-':'zoomOut','0':'reset'})[ev.key];
      const delta=({ArrowLeft:[-15,0],ArrowRight:[15,0],ArrowUp:[0,-15],ArrowDown:[0,15]})[ev.key];
      if(command){ev.preventDefault();preset(command);}
      else if(delta){ev.preventDefault();interrupt();(ev.shiftKey?move:orbit)(...delta);schedule();}
    });
    if('ResizeObserver' in window){
      const observer=new ResizeObserver(changes=>{
        if(changes.some(c=>c.target===anchors[active]||c.target===pages[active].firstElementChild))resize();
      });
      for(const box of [...anchors,...pages.map(n=>n.firstElementChild)])observer.observe(box);
    }
    window.addEventListener('resize',resize);
    document.fonts.ready.then(resize);
    for(const node of pages)node.addEventListener('scroll',()=>{if(node===pages[active])resize()},{passive:true});
    document.addEventListener('visibilitychange',()=>{if(document.hidden&&trip)settle()});
  }
  function fail(err){
    stopped=true;settle();depth.style.opacity='';root.classList.remove('webgl');
    if(err)console.warn('Wand preview:',err.message);
  }
  function start(){
    initGPU();stopped=false;
    if(!window.wandView){
      window.wandView=preset;window.turnWand=turnPage;bind();
      el.dispatchEvent(new CustomEvent('wandview',{detail:mode,bubbles:true}));
    }
    root.classList.add('webgl');
    resize();
    if(gl.getError()!==gl.NO_ERROR||gl.isContextLost())throw Error('WebGL initialization failed');
    schedule();
  }
  el.addEventListener('webglcontextlost',ev=>{ev.preventDefault();fail();});
  el.addEventListener('webglcontextrestored',()=>{try{start();}catch(err){fail(err);}});
  try { start(); } catch(err) { fail(err); }
})();
