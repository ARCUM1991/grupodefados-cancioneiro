(() => {
  if (window.__audioCD) return;
  window.__audioCD = true;
  let anteriores = [];
  const tempo = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
  const nearest = (points,t) => {
    if (!points.length) return null;
    let low=0, high=points.length-1;
    while(low<high) { const m=Math.floor((low+high)/2); if(points[m].time<t) low=m+1; else high=m; }
    return low && Math.abs(points[low-1].time-t)<Math.abs(points[low].time-t) ? points[low-1] : points[low];
  };
  function iniciar() {
    anteriores = anteriores.filter(({audio,observer}) => {
      if(audio.isConnected) return true;
      audio.pause(); observer.disconnect(); return false;
    });
    document.querySelectorAll('.audio-cd').forEach(el => {
      if (el.dataset.iniciado) return;
      el.dataset.iniciado = 'true';
      const audio = el.querySelector('audio');
      const play = el.querySelector('.audio-cd__play');
      const range = el.querySelector('input');
      const clock = el.querySelector('.audio-cd__relogio');
      const escala = el.querySelector('.audio-cd__escala');
      const status = el.querySelector('.audio-cd__estado');
      const panels = Array.from(el.querySelectorAll('.audio-cd__modelo'), panel => ({
        id:panel.dataset.modelo, panel, svg:panel.querySelector('svg'),
        output:panel.querySelector('output'), points:[], cursor:null, width:0
      }));
      let duration=0, bottom=50, top=180, loaded=false, pendingSeek=null;
      el.querySelector('.audio-cd__interface').hidden=false;
      audio.controls=false;
      function update() {
        const t=audio.currentTime;
        range.value=t;
        range.setAttribute('aria-valuetext', `${tempo(t)} de ${tempo(duration)}`);
        clock.textContent=`${tempo(t)} / ${tempo(duration)}`;
        panels.forEach(p => {
          const point=nearest(p.points,t);
          let text='Sem pulsação detectável';
          if (point?.bpm) {
            text=`≈ ${Math.round(point.bpm*audio.playbackRate)} BPM`;
            const before=nearest(p.points,t-3), after=nearest(p.points,t+3);
            if (t>=3 && t<=duration-3 && before?.bpm && after?.bpm) {
              const delta=after.bpm-before.bpm;
              text+=delta>1.5?' · ↗ A acelerar':delta< -1.5?' · ↘ A abrandar':' · Estável';
            }
            if(point.estimated) text+=' · estimativa';
          }
          p.output.textContent=text;
          if (p.cursor && duration) {
            p.cursor.setAttribute('x1',t/duration*p.width);
            p.cursor.setAttribute('x2',t/duration*p.width);
          }
        });
      }
      function seek(t) {
        if(!Number.isFinite(t) || !duration) return;
        t=Math.max(0,Math.min(duration,t));
        if(audio.readyState) { audio.currentTime=t; update(); }
        else { pendingSeek=t; audio.load(); }
      }
      play.addEventListener('click',async()=>{
        if(!audio.paused) {audio.pause();return;}
        document.querySelectorAll('.audio-cd audio').forEach(a=>{if(a!==audio)a.pause();});
        try {await audio.play();} catch {status.textContent='Não foi possível reproduzir. Tenta novamente ou descarrega o MP3.';}
      });
      audio.addEventListener('play',()=>{play.textContent='Pausar';});
      audio.addEventListener('pause',()=>{play.textContent='Reproduzir';});
      audio.addEventListener('error',()=>{status.textContent='Não foi possível carregar o áudio. Tenta descarregar o MP3.';});
      audio.addEventListener('timeupdate',update);
      audio.addEventListener('ratechange',update);
      audio.addEventListener('loadedmetadata',()=>{
        if(Number.isFinite(audio.duration)) {duration=audio.duration;range.max=duration;}
        if(pendingSeek!==null) {audio.currentTime=pendingSeek;pendingSeek=null;}
        update();
      });
      range.addEventListener('input',()=>seek(Number(range.value)));
      function draw(p) {
        p.width=p.svg.getBoundingClientRect().width;
        if(!p.width) return;
        p.svg.replaceChildren();
        const ns='http://www.w3.org/2000/svg';
        function shape(name,attrs,text) {
          const n=document.createElementNS(ns,name);
          Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));
          if(text!==undefined)n.textContent=text;
          p.svg.append(n);return n;
        }
        const y=v=>130-(v-bottom)/(top-bottom)*110;
        const x=t=>t/duration*p.width;
        [bottom,(bottom+top)/2,top].forEach(v=>{
          shape('line',{x1:0,x2:p.width,y1:y(v),y2:y(v),class:'audio-cd__grelha'});
          shape('text',{x:3,y:y(v)-4},`${Math.round(v)} BPM`);
        });
        let path='',supported='',connected=false,hasPoint=false;
        p.points.forEach(point=>{
          if(point.bpm==null){connected=false;hasPoint=false;return;}
          const coord=`${x(point.time)},${y(point.bpm)}`;
          path+=`${hasPoint?'L':'M'}${coord} `;hasPoint=true;
          if(point.estimated){connected=false;return;}
          supported+=`${connected?'L':'M'}${coord} `;connected=true;
        });
        if(path) {
          shape('path',{d:`${path} L${p.width},130 L0,130 Z`,class:'audio-cd__area'});
          shape('path',{d:path,class:'audio-cd__curva audio-cd__curva--estimada',fill:'none'});
          shape('path',{d:supported,class:'audio-cd__curva',fill:'none'});
        } else shape('text',{x:p.width/2,y:80,'text-anchor':'middle'},'Sem pulsação detectável');
        const step=p.width<450?60:30;
        for(let t=0;t<duration-10;t+=step) shape('text',{x:x(t),y:155,'text-anchor':t===0?'start':'middle'},tempo(t));
        shape('text',{x:p.width,y:155,'text-anchor':'end'},tempo(duration));
        p.cursor=shape('line',{x1:0,x2:0,y1:5,y2:140,class:'audio-cd__cursor'});
      }
      panels.forEach(p=>p.svg.addEventListener('click',e=>{
        const r=p.svg.getBoundingClientRect();seek((e.clientX-r.left)/r.width*duration);
      }));
      const observer=new ResizeObserver(()=>{if(loaded){panels.forEach(draw);update();}});
      observer.observe(el);
      anteriores.push({audio,observer});
      fetch(el.dataset.analise,{cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
        if(!el.isConnected)return;
        duration=data.duration;range.max=duration;
        panels.forEach(p=>{p.points=data.models?.find(m=>m.id===p.id)?.points || [];});
        const values=panels.flatMap(p=>p.points.filter(v=>v.bpm!=null).map(v=>v.bpm));
        const low=values.length?Math.min(...values):50, high=values.length?Math.max(...values):180;
        const middle=(low+high)/2,span=Math.max(20,high-low+10);
        bottom=Math.max(0,Math.floor((middle-span/2)/5)*5);top=Math.ceil((middle+span/2)/5)*5;
        escala.textContent=`Escala comum: ${bottom}–${top} BPM · curvas da gravação original`;
        loaded=true;panels.forEach(draw);update();
        status.textContent=panels.some(p=>!p.points.length)?'Um dos modelos não encontrou pulsação suficiente para desenhar uma curva.':'';
      }).catch(()=>{
        status.textContent='Não foi possível carregar a comparação. Podes continuar a ouvir a gravação.';
        panels.forEach(p=>{p.output.textContent='Análise indisponível';});
      });
    });
  }
  if(typeof document$!=='undefined') document$.subscribe(iniciar);
  else if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',iniciar);
  else iniciar();
})();
