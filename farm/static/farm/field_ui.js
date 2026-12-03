(() => {
  const metrics = document.querySelector('[data-metrics]');
  if (!metrics) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const colors = ['#258764','#edab45','#639bc0','#a66494','#9baf47','#ba7856','#567a69'];
  function draw() {
    const areas = [...metrics.querySelectorAll('[data-area]')];
    const total = areas.reduce((sum,node) => sum+Number(node.dataset.area),0);
    let start = 0;
    const stops = areas.map((node,i) => {
      const end = start+100*Number(node.dataset.area)/total;
      node.style.borderInlineStart = '4px solid '+colors[i%colors.length];
      node.style.paddingInlineStart = '.65em';
      const stop = colors[i%colors.length]+' '+start+'% '+end+'%';
      start=end;
      return stop;
    });
    if (total) metrics.querySelector('.crop-ring').style.background='conic-gradient('+stops.join(',')+')';
    const values = [...metrics.querySelectorAll('[data-reading]')].map(n=>Number(n.dataset.reading));
    const peak = Math.max(1,...values);
    const line = document.createElementNS('http://www.w3.org/2000/svg','polyline');
    line.setAttribute('points',values.map((y,i)=> (4+i*232/Math.max(1,values.length-1))+','+(60-y*54/peak)).join(' '));
    metrics.querySelector('.water-line').append(line);
    if (!reduced.matches) metrics.querySelectorAll('[data-count]').forEach(n => {
      const start = performance.now();
      function frame(t) {
        const progress = Math.min(1,(t-start)/450);
        n.textContent = Math.round(progress*Number(n.dataset.count)).toLocaleString(document.documentElement.lang);
        if (progress<1) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    });
  }
  let busy=false, previous='';
  async function refresh() {
    if (busy || document.hidden) return;
    busy=true;
    try {
      const r=await fetch(metrics.dataset.metrics,{headers:{'X-Requested-With':'XMLHttpRequest'}});
      if (!r.ok || r.redirected) return;
      const html=await r.text();
      if (html !== previous) {metrics.innerHTML=html; previous=html; draw();}
    } catch { /* Keep the last successful reading. */ }
    finally {busy=false;}
  }
  refresh();
  setInterval(refresh,60000);
  document.addEventListener('visibilitychange',refresh);
})();

const forecastSection=document.querySelector('[data-update-weather]');
if (forecastSection) {
  let pending=false;
  setInterval(async()=>{
    if(document.hidden || pending) return;
    pending=true;
    try {
      const response=await fetch(location.href);
      if(!response.ok || response.redirected) return;
      const doc=new DOMParser().parseFromString(await response.text(),'text/html');
      const fresh=doc.querySelector('[data-update-weather]');
      if(fresh) forecastSection.replaceChildren(...fresh.childNodes);
    } catch { /* Keep the dated forecast available while offline. */ }
    finally {pending=false;}
  },900000);
}
