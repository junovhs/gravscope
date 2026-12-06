'use strict';
/* Shared loader for the research status feed (docs/status.json).
 * GitHub Raw and the Pages build are cached independently, so both are read
 * and the newer valid snapshot wins. Pages subscribe with GSLive.on(fn).
 */
(() => {
  const REMOTE = 'https://raw.githubusercontent.com/junovhs/gravscope/main/docs/status.json';
  const subs = [];
  let record = null, source = '';
  const tz = { timeZone: 'America/Los_Angeles' };
  const fmt = {
    full: new Intl.DateTimeFormat('en-US', { ...tz, month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }),
    time: new Intl.DateTimeFormat('en-US', { ...tz, hour: 'numeric', minute: '2-digit' }),
    day: new Intl.DateTimeFormat('en-US', { ...tz, weekday: 'long', month: 'long', day: 'numeric' }),
    dayKey: new Intl.DateTimeFormat('en-CA', { ...tz, year: 'numeric', month: '2-digit', day: '2-digit' }),
  };
  function valid(s) {
    return s && s.version === 1 && Number.isFinite(Date.parse(s.observed_at)) && Number.isFinite(Date.parse(s.valid_until)) &&
      Array.isArray(s.workstreams) && Array.isArray(s.results) && Number.isInteger(s.confirmed_lenses);
  }
  function ago(iso) {
    const m = Math.round((Date.now() - Date.parse(iso)) / 60000);
    if (!Number.isFinite(m)) return '';
    if (m < 1) return 'just now';
    if (m < 60) return m + ' min ago';
    const h = Math.round(m / 60);
    if (h < 36) return h + (h === 1 ? ' hour ago' : ' hours ago');
    return Math.round(h / 24) + ' days ago';
  }
  /* Derive one honest state word from the feed. */
  function state(s) {
    if (!s) return { word: 'Unavailable', cls: 'expired' };
    if (Date.now() > Date.parse(s.valid_until)) return { word: 'Status expired', cls: 'expired' };
    const c = s.coordinator;
    const coordinating = c && Number.isFinite(Date.parse(c.valid_until)) ? c.state === 'working' && Date.now() <= Date.parse(c.valid_until) : s.coordinator_active === true;
    if (coordinating || s.active_agents > 0) return { word: 'Working', cls: 'working' };
    return { word: 'Between checkpoints', cls: 'queued' };
  }
  function safeEvidence(href) {
    try {
      const u = new URL(href);
      return u.protocol === 'https:' && u.hostname === 'github.com' && u.pathname.startsWith('/junovhs/gravscope/') ? u.href : '';
    } catch { return ''; }
  }
  async function refresh() {
    const stamp = '?t=' + Math.floor(Date.now() / 15000);
    const urls = [REMOTE, new URL('status.json', document.baseURI).href];
    await Promise.allSettled(urls.map(async (url) => {
      const r = await fetch(url + stamp, { cache: 'no-store', signal: AbortSignal.timeout(8000) });
      if (!r.ok) throw Error('status ' + r.status);
      const v = await r.json();
      if (!valid(v)) throw Error('invalid');
      if (!record || Date.parse(v.observed_at) > Date.parse(record.observed_at)) {
        record = v; source = url === REMOTE ? 'github' : 'pages';
        subs.forEach((fn) => fn(record));
      }
    }));
    if (!record) subs.forEach((fn) => fn(null));
  }
  window.GSLive = {
    on(fn) { subs.push(fn); if (record) fn(record); },
    fmt, ago, state, safeEvidence,
    get source() { return source; },
  };
  refresh();
  setInterval(refresh, 60000);
})();
