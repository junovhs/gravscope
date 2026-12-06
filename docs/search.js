'use strict';
/* Lens Search page: renders docs/status.json (via live.js) into the status
 * line, workstreams, checkpoints, coverage table and the logbook. */
(() => {
  const $ = (id) => document.getElementById(id);
  const NS = 'http://www.w3.org/2000/svg';
  let filter = 'all', lastKey = '';
  function el(tag, text, cls) { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }
  function stamp(iso) { const t = el('time', GSLive.fmt.full.format(Date.parse(iso))); t.dateTime = iso; return t; }

  function work(s) {
    const stale = Date.now() > Date.parse(s.valid_until);
    const running = (s.agents || []).filter((a) => a.state === 'running' || a.state === 'working');
    const rows = [...running.map((a) => ({ title: a.title, detail: a.assignment, state: 'running' })), ...(s.workstreams || [])];
    $('s-work').replaceChildren(...rows.map((w) => {
      const li = el('li'), top = el('div', null, 'top');
      top.append(el('strong', w.title));
      if (!stale && w.state) top.append(el('span', w.state, 'chip ' + w.state));
      li.append(top, el('p', w.detail));
      return li;
    }));
    if (!rows.length) $('s-work').replaceChildren(el('li', 'No workstreams are recorded in the latest checkpoint.', 'muted'));
  }

  function results(s) {
    $('s-results').replaceChildren(...s.results.map((r) => {
      const li = el('li'), top = el('div', null, 'top'), body = el('div');
      top.append(el('strong', r.title), stamp(r.at));
      body.append(el('p', r.detail));
      const href = GSLive.safeEvidence(r.href);
      if (href) { const a = el('a', 'Read the evidence', 'link ext'); a.href = href; body.append(a); }
      li.append(top, body);
      window.GravscopeVisuals?.attach(body, { title: r.title, desc: r.detail, href: r.href, kind: 'checkpoint' });
      return li;
    }));
  }

  /* One chronological list from three sources, de-duplicated. */
  function entries(s) {
    const out = [], seen = new Set();
    const add = (e) => { const k = e.kind + '|' + e.who + '|' + e.at; if (!seen.has(k) && Number.isFinite(Date.parse(e.at))) { seen.add(k); out.push(e); } };
    (s.agent_events || []).forEach((e) => add({ at: e.at, who: e.agent, kind: String(e.event).toLowerCase() === 'started' ? 'started' : 'finished', text: e.detail }));
    const finishedNames = new Set(out.filter((e) => e.kind === 'finished').map((e) => e.who));
    (s.agents || []).forEach((a) => { if (a.state === 'finished' && !finishedNames.has(a.title)) add({ at: a.changed_at, who: a.title, kind: 'finished', text: a.assignment }); });
    (s.results || []).forEach((r) => add({ at: r.at, who: r.title, kind: 'checkpoint', text: r.detail, href: GSLive.safeEvidence(r.href) }));
    return out.sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
  }

  function chart(list) {
    const box = $('log-chart');
    if (!list.length) { box.replaceChildren(); return; }
    const times = list.map((e) => Date.parse(e.at));
    const DAY = 864e5, t0 = Math.min(...times), t1 = Math.max(Math.max(...times), Date.now());
    // Day lines at Pacific midnight, matching the logbook's day groups.
    const off = Date.parse(new Date(t0).toLocaleString('en-US', { timeZone: 'UTC' })) - Date.parse(new Date(t0).toLocaleString('en-US', { timeZone: 'America/Los_Angeles' }));
    const start = Math.floor((t0 - off) / DAY) * DAY + off, end = Math.ceil((t1 - off) / DAY) * DAY + off;
    const W = 1000, H = 92, rows = { checkpoint: 18, finished: 44, started: 66 };
    const x = (t) => ((t - start) / (end - start)) * W;
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H + 18}`);
    const add = (tag, attrs, text) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (text) n.textContent = text; svg.append(n); return n; };
    add('line', { x1: 0, x2: W, y1: H, y2: H, stroke: 'rgba(255,255,255,.25)' });
    for (let d = start; d <= end; d += DAY) {
      add('line', { x1: x(d), x2: x(d), y1: 6, y2: H + 4, stroke: 'rgba(255,255,255,.1)' });
      if (d < end) add('text', { x: x(d) + 4, y: H + 15 }, new Date(d + 36e5).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'America/Los_Angeles' }));
    }
    const colors = { checkpoint: '#7fe0c2', finished: '#f2c879', started: 'rgba(255,255,255,.45)' };
    Object.entries(rows).forEach(([k, y]) => add('text', { x: 4, y: y - 7, opacity: 0.8 }, k === 'checkpoint' ? 'checkpoints' : k));
    list.forEach((e) => add('rect', { x: x(Date.parse(e.at)) - 1, y: rows[e.kind] - 4, width: 2, height: 12, rx: 1, fill: colors[e.kind], opacity: filter === 'all' || filter === e.kind ? 0.95 : 0.15 }));
    const now = x(Date.now());
    if (now <= W) { add('line', { x1: now, x2: now, y1: 4, y2: H, stroke: '#7fe0c2', 'stroke-dasharray': '2 3' }); add('text', { x: now - 4, y: 10, fill: '#7fe0c2', 'text-anchor': 'end' }, 'now'); }
    box.replaceChildren(svg);
  }

  function logbook(list) {
    const shown = list.filter((e) => filter === 'all' || e.kind === filter);
    const days = new Map();
    shown.forEach((e) => { const k = GSLive.fmt.dayKey.format(Date.parse(e.at)); if (!days.has(k)) days.set(k, []); days.get(k).push(e); });
    const label = { checkpoint: 'Checkpoint', finished: 'Finished', started: 'Started' };
    const cls = { checkpoint: 'live', finished: 'finished', started: 'started' };
    let first = true;
    const blocks = [...days.values()].map((items) => {
      const d = el('details', null, 'log-day'); d.open = first; first = false;
      const sum = el('summary');
      sum.append(el('strong', GSLive.fmt.day.format(Date.parse(items[0].at))), el('span', items.length + (items.length === 1 ? ' entry' : ' entries')));
      const ul = el('ul', null, 'log');
      items.forEach((e) => {
        const li = el('li'), det = el('details'), s = el('summary');
        const t = el('time', GSLive.fmt.time.format(Date.parse(e.at))); t.dateTime = e.at;
        s.append(t, el('span', label[e.kind], 'chip ' + cls[e.kind]), el('span', e.who, 'who'), el('span', e.text, 'what'));
        det.append(s);
        if (e.href) { const p = el('p'), a = el('a', 'Read the evidence report ↗'); a.href = e.href; p.append(a); det.append(p); }
        li.append(det); ul.append(li);
      });
      d.append(sum, ul);
      return d;
    });
    $('log-days').replaceChildren(...(blocks.length ? blocks : [el('p', 'No entries match this filter.', 'muted')]));
  }

  let current = null;
  function render(s) {
    if (!s) {
      $('s-state').textContent = 'Unavailable'; $('s-state').className = 'chip expired';
      $('s-observed').textContent = 'The status feed could not be reached. Try the status JSON or the research ledger.';
      return;
    }
    current = s;
    const st = GSLive.state(s), next = Date.parse(s.next_checkpoint_at);
    $('s-state').textContent = st.word; $('s-state').className = 'chip ' + st.cls;
    $('s-observed').textContent = 'Last checkpoint ' + GSLive.ago(s.observed_at);
    $('s-next').textContent = Number.isFinite(next) && next > Date.now() ? 'The next run is scheduled for ' + GSLive.fmt.time.format(next) + ' Pacific.' : '';
    if (Number.isInteger(s.completed_agents)) $('s-assignments').textContent = s.completed_agents;
    if ($('s-confirmed')) $('s-confirmed').textContent = s.confirmed_lenses;
    if (s.coverage) document.querySelectorAll('[data-k]').forEach((n) => { const v = s.coverage[n.dataset.k]; if (Number.isInteger(v)) n.textContent = v; });
    const key = s.observed_at;
    if (key === lastKey) return;
    lastKey = key;
    work(s); results(s);
    const list = entries(s); chart(list); logbook(list);
  }

  document.querySelectorAll('.logbook-filters button').forEach((b) => b.addEventListener('click', () => {
    filter = b.dataset.f;
    document.querySelectorAll('.logbook-filters button').forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
    if (current) { const list = entries(current); chart(list); logbook(list); }
  }));
  GSLive.on(render);
})();
