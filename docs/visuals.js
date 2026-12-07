'use strict';
(() => {
 const ROOT='https://raw.githubusercontent.com/junovhs/gravscope/';
 const REPORT='https://github.com/junovhs/gravscope/blob/main/';
 const seed=[{"source":"fields/0240-0253/17606-multiband.jpg","report":"fields/0240-0253/README.md","field":"0240-0253","title":"Six views of a distant-looking red source","caption":"JWST/BEACON 0240−0253 · six-band display montage; the red source is a watchlist object, not a confirmed lens.","type":"observation"},{"source":"results/euclid-overlap/native-science-tiles.jpg","report":"docs/euclid-jwst-first-pilot.md","title":"Three patches of sky through Euclid’s eyes","caption":"Euclid DR1 VIS and near-infrared science cutouts. Archive access test, not resolved lensing.","type":"observation"},{"source":"docs/beacon-native-overlap/coverage.svg","report":"docs/beacon-native-overlap/README.md","title":"Where Webb’s views really overlap","caption":"Native two-band coverage map: exclusive and shared searchable sky. Not an image of a lens.","type":"analysis"},{"source":"docs/5872-withheld-residuals.jpg","report":"docs/beacon-1138-5872.md","field":"1138+5748","title":"Testing whether a possible lens holds up","caption":"BEACON 5872 model and residual comparison. Candidate parked; no lens confirmed.","type":"analysis"},{"source":"results/ab-independent/narrow-residuals.jpg","report":"docs/5872-independent-tests.md","field":"1138+5748","title":"A closer test of a possible lens","caption":"Independent model/residual analysis of BEACON 5872. Not a detection.","type":"analysis"}].map(x=>({...x,src:ROOT+'main/'+x.source}));
 let items=seed, snapshot=null, lastKey='', ready=false;
 const byId=id=>document.getElementById(id);
 const fieldKey=x=>String(x||'').replace(/[−–]/g,'-');
 const fields=x=>[...fieldKey(x).matchAll(/(?:^|[^0-9])(\d{4}[+-]\d{4})(?!\d)/g)].map(m=>m[1]);
 const reportPath=href=>{try{const u=new URL(href);if(u.origin==='https://github.com'&&u.pathname.startsWith('/junovhs/gravscope/blob/main/'))return decodeURIComponent(u.pathname.slice('/junovhs/gravscope/blob/main/'.length));}catch{}return '';};
 function match(entry){
  const path=reportPath(entry.href), exact=path&&path!=='RESEARCH_LEDGER.md'&&items.find(i=>i.report===path&&i.type!=='field');
  if(exact)return {item:exact,label:'Evidence figure'};
  const keys=fields(entry.title+' '+(path||'')+' '+(entry.desc||''));
  if(new Set(keys).size!==1)return null;
  const item=items.find(i=>i.type==='field'&&fieldKey(i.field)===keys[0]);
  return item?{item,label:'Field context · not candidate evidence'}:null;
 }
 function safePath(s){return typeof s==='string'&&/^[a-zA-Z0-9_./+ -]+$/.test(s)&&!s.split('/').includes('..')&&!s.startsWith('/');}
 function safeGenerated(x){return x&&safePath(x.source)&&safePath(x.report)&&typeof x.title==='string'&&typeof x.caption==='string'&&['observation','analysis','field'].includes(x.type)&&/^images\/[a-f0-9]{20}\.webp$/.test(x.asset);}
 function picture(item,lazy=true){const img=document.createElement('img');img.src=item.src;img.alt=item.title;if(lazy)img.loading='lazy';img.decoding='async';return img;}
 function reportHref(item){return REPORT+item.report.split('/').map(encodeURIComponent).join('/');}
 function link(item){const a=document.createElement('a');a.href=reportHref(item);return a;}
 function text(tag,value,cls){const el=document.createElement(tag);el.textContent=value;if(cls)el.className=cls;return el;}
 const kindLabel=i=>i.type==='field'?'False-colour field preview':i.type==='analysis'?'Research figure':'Observed data';

 /* ---------- In-page viewer: research figures open here, not on GitHub ---------- */
 let box=null,list=[],at=0;
 function viewer(){
  if(box)return box;
  box=document.createElement('dialog');box.className='lightbox fig-lightbox';box.setAttribute('aria-label','Research figure');
  box.innerHTML='<div class="lb-stage"><button class="lb-close" type="button" aria-label="Close">×</button><button class="lb-nav prev" type="button" aria-label="Previous figure">‹</button><img alt=""><button class="lb-nav next" type="button" aria-label="Next figure">›</button></div><div class="lb-bar"><div><span class="kicker"></span><h2></h2><p class="lb-desc"></p></div><div class="lb-sizes"><a class="pill" data-open target="_blank" rel="noopener">Full size ↗</a><a class="pill" data-report target="_blank" rel="noopener">Evidence report ↗</a></div></div>';
  document.body.append(box);
  box.querySelector('.lb-close').onclick=()=>box.close();
  box.querySelector('.prev').onclick=()=>show(at-1);
  box.querySelector('.next').onclick=()=>show(at+1);
  box.addEventListener('click',e=>{if(e.target===box)box.close();});
  box.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')show(at-1);if(e.key==='ArrowRight')show(at+1);});
  return box;
 }
 function show(i){
  at=(i+list.length)%list.length;const it=list[at],b=viewer();
  const img=b.querySelector('.lb-stage img');img.src=it.src;img.alt=it.title;
  b.querySelector('.kicker').textContent=kindLabel(it)+(it.field?' · '+it.field:'');
  b.querySelector('h2').textContent=it.title;b.querySelector('.lb-desc').textContent=it.caption;
  b.querySelector('[data-open]').href=it.src;b.querySelector('[data-report]').href=reportHref(it);
  b.querySelectorAll('.lb-nav').forEach(n=>n.hidden=list.length<2);
 }
 function open(items,i){list=items;show(i);const b=viewer();if(!b.open)b.showModal();}
 function opener(items,i){const btn=document.createElement('button');btn.type='button';btn.className='fig-open';btn.setAttribute('aria-label','View '+items[i].title+' larger');btn.addEventListener('click',()=>open(items,i));return btn;}

 function attach(container,entry){
  if(!entry.href&&!['running','finished','coordinator','queued','live'].includes(entry.kind))return;
  if(entry.kind==='started'||entry.state==='Finished')return;
  const m=match(entry);if(!m)return;
  const f=document.createElement('figure');f.className='entry-visual';const b=opener([m.item],0),img=picture(m.item);b.append(img);f.append(b);
  const cap=document.createElement('figcaption');cap.append(text('strong',m.label),document.createTextNode(m.item.caption));f.append(cap);
  img.addEventListener('error',()=>f.remove(),{once:true});container.append(f);
 }
 function card(items,i,matches,compact){
  const it=items[i],f=document.createElement('figure');f.className='visual-card'+(compact?' compact':'');
  const b=opener(items,i),img=picture(it);b.append(img);f.append(b);img.addEventListener('error',()=>f.remove(),{once:true});
  if(compact){const c=document.createElement('figcaption');c.append(text('strong',it.title));f.append(c);return f;}
  const c=document.createElement('figcaption'),m=matches.find(m=>m.item.source===it.source);
  c.append(text('span',kindLabel(it)+(m?' · current':''),'visual-kicker'),text('strong',it.title),text('p',it.caption));
  const ev=link(it);ev.textContent='Evidence report ↗';c.append(ev);f.append(c);return f;
 }
 function render(s){
  snapshot=s||snapshot;
  const recent=(snapshot?.results||[]).map(r=>match({title:r.title,desc:r.detail,href:r.href})).filter(Boolean);
  const current=[...(snapshot?.agents||[]),...(snapshot?.workstreams||[])].map(r=>match({title:r.title,desc:r.assignment||r.detail})).filter(Boolean);
  const matches=[...recent,...current];
  const ranked=[...new Map([...matches.map(m=>m.item),...items].map(i=>[i.source,i])).values()];
  const key=JSON.stringify([ranked.map(i=>i.src),matches.map(m=>m.item.source),ready]);
  if(key===lastKey)return;lastKey=key;
  document.querySelectorAll('[data-visuals]').forEach(g=>{
   const types=(g.dataset.types||'').split(',').filter(Boolean);
   const pool=types.length?ranked.filter(i=>types.includes(i.type)):ranked;
   const compact='compact' in g.dataset;
   let limit=parseInt(g.dataset.limit||'0',10)||pool.length;
   const draw=()=>{const shown=pool.slice(0,limit);g.replaceChildren(...shown.map((_,i)=>card(shown,i,matches,compact)));
    const more=g.dataset.more&&byId(g.dataset.more);
    if(more){more.hidden=limit>=pool.length;more.textContent='Show all '+pool.length+' figures';}};
   const more=g.dataset.more&&byId(g.dataset.more);
   if(more)more.onclick=()=>{limit=pool.length;draw();};
   draw();
  });
  const st=byId('visual-status');
  if(st)st.textContent=ready?'Prepared automatically from published research files. Display stretches are for viewing, not measurement.':'Showing archived figures while the automated image feed is unavailable.';
 }
 async function refreshVisuals(){
  try{
   const r=await fetch(ROOT+'site-visuals/manifest.json?t='+Math.floor(Date.now()/60000),{cache:'no-store',signal:AbortSignal.timeout(8000)});
   if(!r.ok)throw Error('image feed unavailable');const j=await r.json();if(j.version!==1||!Array.isArray(j.items))throw Error('invalid manifest');
   const generated=j.items.filter(safeGenerated).map(i=>({...i,src:ROOT+'site-visuals/'+i.asset}));
   const sources=new Set(generated.map(i=>i.source));items=[...generated,...seed.filter(i=>!sources.has(i.source))];ready=true;render(snapshot);
  }catch{if(!ready)render(snapshot);}
 }
 window.GravscopeVisuals={attach,render};
 refreshVisuals();setInterval(refreshVisuals,60000);
})();
