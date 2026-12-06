'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
  GSLive.on((s) => {
    if (!s) { $('home-state-line').textContent = 'The status feed could not be reached right now.'; return; }
    $('home-lens-pill').textContent = 'Live · updated ' + GSLive.ago(s.observed_at);
    $('home-state-line').textContent = 'Last checkpoint ' + GSLive.fmt.full.format(Date.parse(s.observed_at)) + '.';
    const items = (s.results || []).slice(0, 3).map((r) => {
      const li = el('li'), t = el('time', GSLive.fmt.full.format(Date.parse(r.at)));
      t.dateTime = r.at;
      li.append(t, el('strong', r.title), el('p', r.detail));
      const href = GSLive.safeEvidence(r.href);
      if (href) { const a = el('a', 'Read the evidence', 'link ext'); a.href = href; li.append(a); }
      return li;
    });
    if (items.length) $('home-dispatches').replaceChildren(...items);
  });
})();
