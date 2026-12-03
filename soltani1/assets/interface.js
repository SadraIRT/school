(() => {
  const root = document.documentElement;
  const key = 'school:arrival';
  try {
    const arrival = JSON.parse(sessionStorage.getItem(key));
    sessionStorage.removeItem(key);
    if (arrival && arrival.url === location.href && Date.now() - arrival.time < 8000) root.dataset.arrival = '';
  } catch {}
  addEventListener('pointerdown', () => root.dataset.pointer = '', true);
  addEventListener('keydown', () => delete root.dataset.pointer, true);
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || event.defaultPrevented || !event.detail || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target || link.download || link.origin !== location.origin || link.pathname === location.pathname || !['/home/','/grades/','/reports/','/incidents/','/exams/','/cards/','/accounts/'].includes(link.pathname)) return;
    try { sessionStorage.setItem(key, JSON.stringify({url:link.href,time:Date.now()})); } catch {}
  });
  addEventListener('pageshow', event => { if (event.persisted) delete root.dataset.arrival; });
  document.addEventListener('DOMContentLoaded', () => {
    const nav = document.querySelector('#side nav');
    if (!nav || !matchMedia('(hover:hover) and (pointer:fine)').matches) return;
    const indicator = document.createElement('span');
    indicator.className = 'nav-glide';
    indicator.setAttribute('aria-hidden','true');
    nav.prepend(indicator);
    let target = null;
    function move(link) {
      if (!link) {indicator.classList.remove('visible');target=null;return;}
      indicator.style.height = link.offsetHeight + 'px';
      indicator.style.transform = 'translateY(' + link.offsetTop + 'px)';
      indicator.classList.add('visible');
      target = link;
    }
    nav.addEventListener('pointerover', event => {
      const link = event.target.closest('a');
      if (link && link !== target) move(link);
    });
    nav.addEventListener('pointerleave', () => move(null));
    nav.addEventListener('keydown', () => move(null));
    new ResizeObserver(() => { if (target) move(target); }).observe(nav);
  });
})();
