'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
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
