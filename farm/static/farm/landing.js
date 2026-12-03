(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const menu = document.querySelector('.menu');
  const links = document.querySelector('#toplinks');
  function showMenu(open) {
    links.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', open);
  }
  menu.addEventListener('click', () => showMenu(!links.classList.contains('open')));
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) showMenu(false);
    document.querySelectorAll('.lang-menu[open]').forEach(detail => {
      if (!detail.contains(event.target)) detail.open = false;
    });
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (links.classList.contains('open')) { showMenu(false); menu.focus(); }
    document.querySelectorAll('details[open]').forEach(detail => {
      detail.open = false;
      detail.querySelector('summary').focus();
    });
  });

  const landscape = document.querySelector('.landscape');
  let queued = false;
  function scrollFrame() {
    document.body.classList.toggle('scrolled', scrollY > 30);
    if (!reduced.matches && scrollY < innerHeight)
      landscape.style.setProperty('--shift', Math.min(25, scrollY * .06) + 'px');
    queued = false;
  }
  addEventListener('scroll', () => {
    if (!queued) { queued = true; requestAnimationFrame(scrollFrame); }
  }, {passive:true});
  scrollFrame();

  const iframe = document.querySelector('iframe');
  function syncPreview() {
    if (iframe.contentDocument)
      iframe.contentDocument.documentElement.dataset.theme = document.documentElement.dataset.theme;
  }
  iframe.addEventListener('load', syncPreview);
  new MutationObserver(syncPreview).observe(document.documentElement, {attributes:true,attributeFilter:['data-theme']});
  document.querySelectorAll('[data-screen]').forEach(button => button.addEventListener('click', () => {
    iframe.src = button.dataset.screen;
    document.querySelectorAll('[data-screen]').forEach(tab => tab.setAttribute('aria-pressed', tab === button));
  }));

  const sim = document.querySelector('#sim');
  const liters = document.querySelector('#liters');
  let pending;
  sim.querySelectorAll('input').forEach(input => input.addEventListener('input', () => {
    sim.querySelector('output[for="' + input.id + '"]').value = input.value + (input.name === 'moisture' ? '%' : ' °C');
  }));
  sim.addEventListener('submit', async event => {
    event.preventDefault();
    pending?.abort();
    const controller = new AbortController();
    pending = controller;
    const url = new URL(location.href);
    url.search = new URLSearchParams(new FormData(sim));
    url.hash = 'irrigation';
    liters.setAttribute('aria-busy','true');
    try {
      const response = await fetch(url, {signal:controller.signal});
      if (!response.ok) throw new Error();
      const page = new DOMParser().parseFromString(await response.text(), 'text/html');
      liters.textContent = page.querySelector('#liters').textContent;
    } catch (error) {
      if (error.name !== 'AbortError') location.assign(url);
    } finally {
      if (controller === pending) liters.removeAttribute('aria-busy');
    }
  });

  if (!reduced.matches && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      const el = entry.target;
      el.classList.add('enter');
      if (el.hasAttribute('data-count')) {
        const target = Number(el.dataset.count);
        const fmt = new Intl.NumberFormat(document.documentElement.lang);
        const start = performance.now();
        function frame(now) {
          const t = Math.min(1, Math.max(0, (now-start)/800));
          el.textContent = fmt.format(Math.round(target * (1 - (1-t)**3)));
          if (t < 1) requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
      }
      observer.unobserve(el);
    }), {threshold:.12});
    document.querySelectorAll('.feature,.steps li,[data-count],.fieldviz').forEach((el,i) => {
      el.style.setProperty('--delay', (i % 4)*.05+'s');
      observer.observe(el);
    });
  }
  if (!reduced.matches && matchMedia('(pointer:fine)').matches) {
    document.querySelectorAll('.feature,.primary').forEach(el => {
      el.addEventListener('pointermove', event => {
        const r = el.getBoundingClientRect();
        const x = (event.clientX-r.left)/r.width-.5;
        const y = (event.clientY-r.top)/r.height-.5;
        if (el.classList.contains('feature')) {
          el.style.setProperty('--rx', -y*5+'deg');
          el.style.setProperty('--ry', x*5+'deg');
        } else el.style.translate = x*5+'px '+y*5+'px';
      });
      el.addEventListener('pointerleave', () => { el.style.translate = ''; el.style.removeProperty('--rx'); el.style.removeProperty('--ry'); });
    });
  }
})();
