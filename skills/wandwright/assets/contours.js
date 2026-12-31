/* Each quarter uses two cubics. Endpoint curvature vanishes and the
   first and second derivatives agree at the mirrored join. */
(function(){
  const ns='http://www.w3.org/2000/svg';
  const items=Array.from(document.querySelectorAll('.round,.modes button'));
  const meta=new Map();
  const ctx=document.createElement('canvas').getContext('2d');
  function contour(w,h,r){
    const inset=.65, R=Math.min(r,w*.5-inset,h*.5-inset), x=inset,y=inset;
    const maxX=w-inset,maxY=h-inset;
    const m=.80, b=2*m-1, a=4*m-3;
    function corner(u,v,U,V){
      function pt(i,j){return (u+R*(U*i-V*j)).toFixed(3)+' '+(v+R*(V*i+U*j)).toFixed(3)}
      return ' L'+pt(0,0)+' C'+pt(a,0)+' '+pt(b,0)+' '+pt(m,1-m)+' C'+pt(1,1-b)+' '+pt(1,1-a)+' '+pt(1,1);
    }
    return 'M'+(x+R)+' '+y+corner(maxX-R,y,1,0)+corner(maxX,maxY-R,0,1)+corner(x+R,maxY,-1,0)+corner(x,y+R,0,-1)+' Z';
  }
  function paint(e){
    const {path,label,base}=meta.get(e),w=e.offsetWidth,h=e.offsetHeight;
    if(w<3||h<3)return;
    path.setAttribute('d',contour(w,h,h/2));
    if(!label||!ctx)return;
    const cs=getComputedStyle(label);
    ctx.font=cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
    const m=ctx.measureText(label.textContent);
    if(Number.isFinite(m.actualBoundingBoxAscent)){
      const y=base.getBoundingClientRect().top-label.getBoundingClientRect().top;
      const c=label.getBoundingClientRect().height/2-y+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2;
      label.style.transform='translateY('+Math.max(-4,Math.min(4,c)).toFixed(2)+'px)';
    }
  }
  const obs=window.ResizeObserver&&new ResizeObserver(entries=>entries.forEach(x=>paint(x.target)));
  for(const e of items){
    const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
    svg.classList.add('outline');svg.setAttribute('aria-hidden','true');
    svg.append(path);
    let label,base;
    if(e.matches('.round,.modes button')){
      const key=e.dataset.copy;label=document.createElement('span');label.className='innerText';
      if(key){label.dataset.copy=key;delete e.dataset.copy}
      label.textContent=e.textContent;
      e.replaceChildren(label);
      base=document.createElement('i');base.className='baseline';label.append(base);
    }
    e.prepend(svg);e.classList.add('curved');meta.set(e,{path,label,base});paint(e);
    if(obs)obs.observe(e)
  }
  function refresh(){
    for(const e of items){
      const {label,base}=meta.get(e);
      if(label&&!base.isConnected)label.append(base);
      paint(e);
    }
  }
  window.refreshContours=refresh;
  document.fonts.ready.then(refresh);
  document.fonts.addEventListener('loadingdone',refresh);
  addEventListener('resize',refresh);
})();
