class AutumnLeafTransition {
  constructor() {
    this.duration = 2500;
    this.reduced = matchMedia('(prefers-reduced-motion: reduce)');
    this.shapes = [
      'M24 52C3 45 4 19 25 2c8 12 25 35-1 50Z',
      'M24 53 16 42 4 39l5-9-7-11 14 5 2-11 5 6L26 1l7 20 10-10-2 16 13-4-9 13 2 7-15 1Z',
      'M25 52C14 50 4 45 9 39c-12-4-7-14 0-13-7-7 0-13 7-10-3-9 3-15 9-15 7 3 9 10 7 15 9-4 14 2 9 10 11 1 9 9 1 13 4 6-7 12-17 13Z'
    ];
  }
  play() {
    if (this.reduced.matches || !Element.prototype.animate || this.layer) return;
    const layer = document.createElement('div');
    layer.className='autumn-overlay';
    layer.setAttribute('aria-hidden','true');
    document.body.append(layer);
    this.layer=layer;
    const colors=['#d56b27','#efbd48','#9b342e','#925933','#dfa238'];
    const width = window.innerWidth;
    const height = window.innerHeight;
    const count = 150;
    for (let i=0;i<count;i++) {
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('viewBox','0 0 56 62');
      const blade=document.createElementNS(svg.namespaceURI,'path');
      blade.setAttribute('d',this.shapes[i%this.shapes.length]);
      blade.setAttribute('fill',colors[i%colors.length]);
      const vein=document.createElementNS(svg.namespaceURI,'path');
      vein.setAttribute('d','M24 59Q24 36 26 11 M25 35 14 24 M25 31 35 20');
      vein.setAttribute('fill','none');vein.setAttribute('stroke','#733d27');vein.setAttribute('stroke-width','1.4');
      svg.append(blade,vein);layer.append(svg);
      const size = 20 + Math.random() * 35;
      const startX = -size * 1.5 - Math.random() * width * 0.65;
      const endX = width + size + Math.random() * width * 0.65;
      const lane = (i + Math.random()) / count;
      const startY = lane * (height + size) - size;
      const sway = (Math.random() - 0.5) * Math.min(height * 0.18, 110);
      const angle = Math.random() * 360;
      const turn = (Math.random() < 0.5 ? -1 : 1) * (100 + Math.random() * 190);
      svg.style.left = '0';
      svg.style.width = size + 'px';
      const frames = [0, 0.25, 0.5, 0.75, 1].map(progress => {
        const x = startX + (endX - startX) * progress;
        const y = startY + sway * Math.sin(progress * Math.PI * 2);
        const rotation = angle + turn * progress;
        return {
          offset: progress,
          transform: 'translate3d(' + x + 'px,' + y + 'px,0) rotate(' + rotation + 'deg)',
          opacity: progress === 0 || progress === 1 ? 0 : 0.95
        };
      });
      svg.animate(frames, {duration: this.duration, easing: 'ease-in-out', fill: 'both'});
    }
    this.timer=setTimeout(()=>this.clear(),this.duration);
  }
  clear() {
    clearTimeout(this.timer);
    this.layer?.remove();
    this.layer=null;
  }
}

(() => {
  if (window.top!==window.self) return;
  const transition=new AutumnLeafTransition();
  // Native navigation and form validation stay in charge. Animate once when the destination is ready.
  addEventListener('pageshow', event => {
    const navigation=performance.getEntriesByType('navigation')[0];
    if (navigation?.type==='reload') return;
    const internal=document.referrer && new URL(document.referrer).origin===location.origin;
    if (internal || event.persisted || navigation?.type==='back_forward') transition.play();
  });
  addEventListener('pagehide',()=>transition.clear());
})();
