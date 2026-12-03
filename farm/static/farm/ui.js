const toggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('.sidebar');
if (toggle && nav) {
  const close = () => { nav.classList.remove('open'); toggle.setAttribute('aria-expanded', 'false'); };
  toggle.addEventListener('click', () => { const open = nav.classList.toggle('open'); toggle.setAttribute('aria-expanded', String(open)); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && nav.classList.contains('open')) { close(); toggle.focus(); } });
  nav.querySelectorAll('a').forEach(link => link.addEventListener('click', close));
}

const languageMenu = document.querySelector('.lang-menu');
if (languageMenu) {
  document.addEventListener('click', event => {
    if (!languageMenu.contains(event.target)) languageMenu.open = false;
  });
  languageMenu.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.stopPropagation();
      languageMenu.open = false;
      languageMenu.querySelector('summary').focus();
    }
  });
}

const root = document.documentElement;
const themeButtons = document.querySelectorAll('[data-mode]');
function setTheme(mode) {
  root.dataset.theme = mode;
  themeButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
}
setTheme(root.dataset.theme || 'dark');
themeButtons.forEach(button => button.addEventListener('click', () => {
  setTheme(button.dataset.mode);
  try { localStorage.setItem('smartfarm.theme', button.dataset.mode); } catch {}
}));

const motion = matchMedia('(prefers-reduced-motion: reduce)');
window.addEventListener('pageshow', () => {
  root.classList.remove('departing');
  try {
    const saved = localStorage.getItem('smartfarm.theme');
    if (saved === 'light' || saved === 'dark') setTheme(saved);
  } catch {}
});

document.querySelectorAll('.dial').forEach(dial => {
  const target = Number(dial.dataset.percent);
  const arc = dial.querySelector('.arc');
  const number = dial.querySelector('b');
  const start = performance.now();
  function frame(now) {
    const t = motion.matches ? 1 : Math.min(1, Math.max(0, (now - start) / 900));
    const value = target * (1 - (1 - t) ** 3);
    arc.style.strokeDasharray = value + ' 100';
    number.textContent = Math.round(value) + '%';
    if (t < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
});
