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
})();
