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
 function link(item){const a=document.createElement('a');a.href=REPORT+item.report.split('/').map(encodeURIComponent).join('/');return a;}
 function text(tag,value,cls){const el=document.createElement(tag);el.textContent=value;if(cls)el.className=cls;return el;}
 function attach(container,entry){
  if(!entry.href&&!['running','finished','coordinator','queued','live'].includes(entry.kind))return;
  if(entry.kind==='started'||entry.state==='Finished')return;
  const m=match(entry);if(!m)return;
  const f=document.createElement('figure');f.className='entry-visual';const a=link(m.item),img=picture(m.item);a.append(img);f.append(a);
  const cap=document.createElement('figcaption');cap.append(text('strong',m.label),document.createTextNode(m.item.caption));f.append(cap);
  img.addEventListener('error',()=>f.remove(),{once:true});container.append(f);
 }
 function render(s){
  snapshot=s||snapshot;
  const recent=(snapshot?.results||[]).map(r=>match({title:r.title,desc:r.detail,href:r.href})).filter(Boolean);
  const current=[...(snapshot?.agents||[]),...(snapshot?.workstreams||[])].map(r=>match({title:r.title,desc:r.assignment||r.detail})).filter(Boolean);
  const matches=[...recent,...current];
  const ranked=[...new Map([...matches.map(m=>m.item),...items].map(i=>[i.source,i])).values()];
  const hero=matches.find(m=>m.item.type==='field'||m.item.type==='observation')?.item||ranked.find(i=>i.type==='field')||ranked.find(i=>i.type==='observation');
  const top=ranked.slice(0,6), key=JSON.stringify([hero?.src,top.map(i=>[i.src,matches.some(m=>m.item.source===i.source)]),ready]);
  if(key===lastKey)return;lastKey=key;
  if(hero&&byId('hero-image')){
   const img=byId('hero-image');img.onerror=()=>{img.onerror=null;img.src=seed[0].src;img.alt=seed[0].title;byId('hero-image-title').textContent=seed[0].title;byId('hero-image-caption').textContent=seed[0].caption;byId('hero-image-link').href=REPORT+seed[0].report;};
   img.src=hero.src;img.alt=hero.title;byId('hero-image-title').textContent=hero.title;byId('hero-image-caption').textContent=hero.caption;byId('hero-image-link').href=link(hero).href;
  }
  const gallery=byId('visual-gallery');if(!gallery)return;
  gallery.replaceChildren(...top.map(i=>{
   const f=document.createElement('figure');f.className='visual-card';
   const a=link(i),img=picture(i);a.append(img);f.append(a);img.addEventListener('error',()=>f.remove(),{once:true});
   const c=document.createElement('figcaption'),m=matches.find(m=>m.item.source===i.source);
   const label=i.type==='field'?'FALSE-COLOR FIELD PREVIEW':i.type==='analysis'?'RESEARCH FIGURE':'OBSERVED DATA';
   c.append(text('span',label+' · '+(m?(i.type==='field'?'CURRENT FIELD CONTEXT':'CURRENT REPORT MATCH'):'ARCHIVE HIGHLIGHT'),'visual-kicker'),text('strong',i.title),text('p',i.caption));
   const evidence=link(i);evidence.textContent='Read the evidence ↗';c.append(evidence);f.append(c);return f;
  }));
  byId('visual-status').textContent=ready?'Automatically prepared from published research files and original archive receipts. Display stretches are for viewing, not measurement.':'Showing published archive figures while the automated image feed is unavailable.';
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
