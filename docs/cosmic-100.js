/* Static accessible list; JS only enhances search/navigation. */
(() => {
 const controls=document.getElementById('c100-controls'), search=document.getElementById('c100-search'), expand=document.getElementById('c100-expand'), match=document.getElementById('c100-match');
 const groups=[...document.querySelectorAll('.c100-group')], entries=[...document.querySelectorAll('.c100-entry')];
 if (!controls||!search||!expand||!match||!groups.length) return;
 controls.hidden=false;
 let priorOpen=groups.map(g=>g.open), wasSearching=false;
 function label(){expand.textContent=groups.filter(g=>!g.hidden).every(g=>g.open)?'Collapse all':'Expand all';}
 function filter(){const q=search.value.trim().toLowerCase();if(q&&!wasSearching)priorOpen=groups.map(g=>g.open);let count=0;for(const el of entries){const found=!q||el.textContent.toLowerCase().includes(q);el.hidden=!found;if(found)count++;}groups.forEach((g,i)=>{const shown=[...g.querySelectorAll('.c100-entry')].some(el=>!el.hidden);g.hidden=!shown;if(q&&shown)g.open=true;else if(!q&&wasSearching)g.open=priorOpen[i];});match.textContent=q?count+' of '+entries.length+' matching challenges':entries.length+' challenges';wasSearching=!!q;label();}
 function revealHash(){const id=location.hash.slice(1);if(!/^cosmic-\d{3}$/.test(id))return;const row=document.getElementById(id);if(row){if(row.hidden){search.value='';filter();}const g=row.closest('.c100-group');if(g)g.open=true;row.scrollIntoView({block:'start'});label();}}
 search.addEventListener('input',filter);expand.addEventListener('click',()=>{const visible=groups.filter(g=>!g.hidden),open=!visible.every(g=>g.open);visible.forEach(g=>g.open=open);label();});groups.forEach(g=>g.addEventListener('toggle',label));window.addEventListener('hashchange',revealHash);filter();if(location.hash)requestAnimationFrame(revealHash);
})();
