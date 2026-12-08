'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
  GSLive.on((s) => {
    const st = GSLive.state(s);
    $('home-state').textContent = st.word; $('home-state').className = 'chip ' + st.cls;
    if (!s) { $('home-latest').textContent = 'The status feed could not be reached right now.'; return; }
    const r = (s.results || [])[0];
    if (r) $('home-latest').textContent = r.title;
    $('home-when').textContent = GSLive.ago(s.observed_at);
    $('home-when').dateTime = s.observed_at;
  });
  const grid = $('home-spots');
  if (grid) {
    const limit = Number(grid.dataset.max) || 9;
    fetch('case-studies.html').then((r) => (r.ok ? r.text() : '')).then((html) => {
      if (!html) return;
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const cards = [...doc.querySelectorAll('#collection .work')].slice(0, limit);
      if (!cards.length) return;
      const nodes = cards.map((card) => {
        const clone = document.importNode(card, true);
        clone.classList.remove('wide');
        return clone;
      });
      grid.replaceChildren(...nodes);
    }).catch(() => {});
  }
})();
