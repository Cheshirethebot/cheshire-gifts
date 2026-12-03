{
/* header shadow + mobile menu */
const top = document.querySelector('.top');
const sc = () => top && top.classList.toggle('scrolled', scrollY > 8);
addEventListener('scroll', sc, {passive: true}); sc();
const mb = document.querySelector('.menu'), nav = document.getElementById('nav');
if (mb && nav) {
  mb.addEventListener('click', () => { const o = nav.classList.toggle('open'); mb.setAttribute('aria-expanded', o); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) { nav.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); mb.focus(); } });
}
/* occasions dropdown: click to open on touch, closes on outside click */
document.querySelectorAll('.dd > button').forEach(b => {
  b.addEventListener('click', () => { const o = b.parentElement.classList.toggle('open'); b.setAttribute('aria-expanded', o); });
});
document.addEventListener('click', e => { document.querySelectorAll('.dd.open').forEach(d => { if (!d.contains(e.target)) { d.classList.remove('open'); d.querySelector('button').setAttribute('aria-expanded', 'false'); } }); });

/* product gallery: thumbs, arrows, keyboard, zoom dialog */
const g = document.getElementById('gal');
if (g) {
  const th = [...document.querySelectorAll('.thumbs button')];
  const idx = () => Math.round(g.scrollLeft / g.clientWidth);
  const go = i => { const n = g.children.length; i = (i + n) % n; g.scrollTo({left: g.clientWidth * i, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); };
  th.forEach(x => x.addEventListener('click', () => go(+x.dataset.i)));
  g.addEventListener('scroll', () => { const i = idx(); th.forEach((x, k) => x.setAttribute('aria-current', k === i ? 'true' : 'false')); const c = document.getElementById('gcount'); if (c) c.textContent = (i + 1) + ' / ' + g.children.length; }, {passive: true});
  g.addEventListener('keydown', e => { if (e.key === 'ArrowRight') go(idx() + 1); if (e.key === 'ArrowLeft') go(idx() - 1); });
  document.querySelectorAll('[data-gal]').forEach(b => b.addEventListener('click', () => go(idx() + (+b.dataset.gal))));
  const dlg = document.getElementById('zoom');
  if (dlg && dlg.showModal) {
    g.addEventListener('click', e => { const im = e.target.closest('img'); if (!im) return; const z = dlg.querySelector('img'); z.src = im.currentSrc; z.alt = im.alt; dlg.showModal(); });
    dlg.addEventListener('click', () => dlg.close());
  }
}

/* sticky buy bar: shows once the main Buy button is off screen */
const mbar = document.getElementById('mbar'), buy = document.getElementById('buy');
if (mbar && buy && 'IntersectionObserver' in window) {
  new IntersectionObserver(([e]) => { const show = !e.isIntersecting; mbar.classList.toggle('show', show); mbar.setAttribute('aria-hidden', !show); mbar.querySelector('a').tabIndex = show ? 0 : -1; }).observe(buy);
}

/* Buy-click counter: tells our n8n which product and page sent the visitor to Amazon (no personal data, no cookies) */
const ep = document.body.dataset.track;
document.addEventListener('click', e => {
  const a = e.target.closest('a[data-buy]');
  if (!a || !ep) return;
  const body = JSON.stringify({asin: a.dataset.buy, where: a.dataset.where || '', page: location.pathname});
  try { navigator.sendBeacon(ep, new Blob([body], {type: 'text/plain'})); } catch (x) {}
});

/* gift finder */
const F = document.getElementById('finder');
if (F) {
  const data = JSON.parse(document.getElementById('finder-data').textContent);
  const out = document.getElementById('picks'), st = {who: '', occ: '', max: 0};
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const base = F.dataset.base, img = F.dataset.img;
  const show = () => {
    let r = data.filter(p => p.in);
    if (st.who) r = r.filter(p => p.for.includes(st.who));
    if (st.occ) r = r.filter(p => p.occ.some(o => o.toLowerCase().includes(st.occ.toLowerCase())));
    if (st.max) r = r.filter(p => p.price <= st.max);
    r = r.slice(0, 3);
    out.innerHTML = r.length ? r.map(p => `<article class="card"><a class="ph" href="${base}p/${esc(p.slug)}/${F.dataset.idx}"><img src="${img}p/${esc(p.asin)}-0-320.webp" alt="" width="320" height="320" loading="lazy"></a><div class="bd"><h3><a href="${base}p/${esc(p.slug)}/${F.dataset.idx}">${esc(p.name)}</a></h3><div class="meta"><span class="price">$${p.price.toFixed(2)}</span></div><a class="btn" href="${esc(p.buy)}" rel="noopener" data-buy="${esc(p.asin)}" data-where="finder">Buy on Amazon</a></div></article>`).join('')
      : '<p class="empty">No exact match. Try a different budget or occasion, or <a href="' + base + 'all/' + F.dataset.idx + '">see every gift</a>.</p>';
    out.closest('section').hidden = false;
  };
  F.addEventListener('change', e => { const t = e.target; if (t.name in st) { st[t.name] = t.name === 'max' ? +t.value : t.value; show(); } });
  F.addEventListener('submit', e => { e.preventDefault(); show(); out.scrollIntoView({behavior: 'smooth', block: 'start'}); });
}

/* contact form */
const cf = document.querySelector('form.contact');
if (cf) {
  const m = document.getElementById('msg');
  const ct = document.getElementById('c-t'), cp = document.getElementById('c-page');
  if (ct) ct.value = Date.now(); if (cp) cp.value = location.pathname;
  cf.addEventListener('submit', async e => {
    e.preventDefault();
    const url = cf.dataset.endpoint;
    if (!url) { m.textContent = 'Preview only: the form will send to our inbox once the site is live.'; m.hidden = false; return; }
    try { const r = await fetch(url, {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(Object.fromEntries(new FormData(cf)))}); if (r.ok) cf.reset(); m.textContent = r.ok ? 'Thanks! Your message is on its way, and we will reply by email.' : 'Sorry, that did not send. Please email us instead.'; }
    catch (x) { m.textContent = 'Sorry, that did not send. Please email us instead.'; }
    m.hidden = false;
  });
}
}
