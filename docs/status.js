'use strict';
const REMOTE='https://raw.githubusercontent.com/junovhs/gravscope/main/docs/status.json';
const $=id=>document.getElementById(id);
const format=new Intl.DateTimeFormat('en-US',{year:'numeric',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZone:'America/Los_Angeles',timeZoneName:'short'});
let record=null, fetchNote='';
function date(value){return format.format(new Date(value));}
function valid(s){
 return s&&s.version===1&&Number.isFinite(Date.parse(s.observed_at))&&Number.isFinite(Date.parse(s.valid_until))&&
   Number.isInteger(s.active_agents)&&s.active_agents>=0&&Array.isArray(s.workstreams)&&Array.isArray(s.results)&&
   s.coverage&&Number.isInteger(s.coverage.visual_fields)&&Number.isInteger(s.confirmed_lenses);
}
// Presentation-only SVG helpers; no network dependency.
function icon(name){
 const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg'), use=document.createElementNS(ns,'use');
 svg.setAttribute('class','icon');svg.setAttribute('aria-hidden','true');
 use.setAttribute('href','#icon-'+name);svg.append(use);return svg;
}
function line(title,desc,timestamp,href,kind='',state=''){
 const li=document.createElement('li'), label=document.createElement('strong'), p=document.createElement('p');
 li.className='entry';
 const styles={running:'radar',coordinator:'activity',started:'play',finished:'check',checkpoint:'file',live:'activity'};
 const type=Object.hasOwn(styles,kind)?kind:'';
 if(type)li.classList.add(type);
 const marker=document.createElement('span');marker.className='entry-icon';
 marker.append(icon(type?styles[type]:'circle'));li.append(marker);
 const content=document.createElement('div');content.className='entry-content';li.append(content);
 const heading=document.createElement('div');heading.className='entry-title';
 label.textContent=title;heading.append(label);
 if(state){const chip=document.createElement('span');chip.className='entry-state';chip.textContent=state;heading.append(chip);}
 content.append(heading);
 if(timestamp&&Number.isFinite(Date.parse(timestamp))){const t=document.createElement('time');t.dateTime=timestamp;t.textContent=date(timestamp);content.append(t);}
 p.textContent=desc;content.append(p);
 if(href){try{const url=new URL(href);if(url.protocol==='https:'&&url.hostname==='github.com'&&url.pathname.startsWith('/junovhs/gravscope/')){const a=document.createElement('a');a.href=url;a.textContent='View evidence';a.append(icon('external'));content.append(a);}}catch{}}
 window.GravscopeVisuals?.attach(content,{title,desc,href,kind,state});
 return li;
}
function render(){
 if(!$('fetch-status')){window.GravscopeVisuals?.render(record);return;}
 $('fetch-status').textContent=fetchNote;
 if(!record){$('freshness').textContent='Unavailable';$('freshness').classList.add('warning');return;}
 const s=record, stale=Date.now()>Date.parse(s.valid_until);
 const c=s.coordinator, cHasExpiry=c&&Number.isFinite(Date.parse(c.valid_until));
 const coordinating=Boolean(!stale&&(cHasExpiry?c.state==='working'&&Date.now()<=Date.parse(c.valid_until):s.coordinator_active===true));
 $('freshness').textContent=stale?'STATUS EXPIRED':(coordinating||s.active_agents>0)?'WORKING':'WORK QUEUED';
 $('freshness').classList.toggle('warning',stale);
 $('freshness').classList.toggle('queued',!stale&&!coordinating&&s.active_agents===0);
 $('snapshot').textContent='Recorded '+date(s.observed_at)+(stale?' · No current activity verified':'');
 $('next-run').textContent=Number.isFinite(Date.parse(s.next_checkpoint_at))?'Next scheduled run: '+date(s.next_checkpoint_at):'';
 $('agents').textContent=stale?'–':String(s.active_agents);
 $('agents-note').textContent=stale?'Last recorded: '+s.active_agents+'. Current activity unknown.':(Number.isInteger(s.completed_agents)?s.completed_agents+' research assignments completed. ':'')+
   (coordinating?'Dot is working separately.':'Only research helpers are counted here.');
 $('coverage').textContent=s.coverage.visual_fields+' / '+s.coverage.published_fields;
 const progress=$('coverage-progress'), total=s.coverage.published_fields;
 if(progress){
  progress.hidden=!(Number.isFinite(total)&&total>0&&s.coverage.visual_fields>=0&&s.coverage.visual_fields<=total);
  if(!progress.hidden){progress.max=total;progress.value=s.coverage.visual_fields;}
 }
 $('coverage-note').textContent=s.coverage.visual_fields+' of '+s.coverage.archive_fields+' including supplementary archive entries.';
 $('confirmed').textContent=String(s.confirmed_lenses);
 const jobs=s.agents??[];
 const helperRunning=j=>j.state==='running'||j.state==='working';
 const working=jobs.filter(helperRunning);
 const helperCount=working.length;
 $('work-summary').textContent=stale?'Last known assignments. Live activity could not be verified.':
   (coordinating?'Dot is working. ':'')+
   (helperCount?helperCount+' research helper'+(helperCount===1?' is':'s are')+' running.':
     coordinating?'No research helpers are running.':'No current work is verified. Next assignments are listed below.');
 const taskEntries=[...working,...jobs.filter(j=>!helperRunning(j))]
   .map(j=>{const state=helperRunning(j)?'running':j.state;return line(j.title,j.assignment,j.changed_at,null,stale?'':state,stale?'':state);});
 const dot=coordinating?[line('Dot',cHasExpiry?c.assignment:'Coordinating the research and verifying results.',cHasExpiry?c.changed_at:s.observed_at,null,'coordinator','Working')]:[];
 const workstreams=s.workstreams.filter(w=>!jobs.some(j=>j.title===w.title))
   .map(w=>line(w.title,w.detail,null,null,stale?'':w.state,stale?'':w.state));
 const runningEntries=taskEntries.slice(0,helperCount), pastEntries=taskEntries.slice(helperCount);
 $('work').replaceChildren(...dot,...runningEntries,...workstreams,...pastEntries);
 const events=[...(s.agent_events??[])].reverse();
 // Keep the full log available; only the first six entries are expanded initially.
 const eventLine=e=>line(e.agent,e.detail,e.at,null,String(e.event).toLowerCase(),e.event);
 const recent=$('older-events')?events.slice(0,6):events, older=events.slice(recent.length);
 $('events').replaceChildren(...(recent.length?recent.map(eventLine):
   [line('No events recorded','Agent starts and stops will appear here as they are logged.')]));
 $('older-events')?.replaceChildren(...older.map(eventLine));
 if($('older-activity'))$('older-activity').hidden=older.length===0;
 if($('older-label'))$('older-label').textContent='Earlier activity ('+older.length+')';

 $('results').replaceChildren(...s.results.map(w=>line(w.title,w.detail,w.at,w.href,'checkpoint')));
 window.GravscopeVisuals?.render(s);
}
async function refresh(){
 const stamp='?t='+Math.floor(Date.now()/15000);
 const choices=[REMOTE,new URL('status.json',location.href).href];
 // GitHub Raw and the Pages build are cached independently. Render the first
 // valid response, then replace it if the other endpoint has a newer snapshot.
 const results=await Promise.allSettled(choices.map(async url=>{
   const response=await fetch(url+stamp,{cache:'no-store',signal:AbortSignal.timeout(8000)});
   if(!response.ok)throw Error('status '+response.status);
   const value=await response.json();
   if(!valid(value))throw Error('invalid status');
   if(!record||Date.parse(value.observed_at)>Date.parse(record.observed_at)){
     record=value;
     fetchNote=url===REMOTE?'':'Showing the newer published snapshot.';
   }else if(Date.parse(value.observed_at)===Date.parse(record.observed_at)&&url===REMOTE){
     fetchNote='';
   }
   render();
 }));
 if(results.every(x=>x.status==='rejected')){fetchNote='Unable to refresh from GitHub.';render();}
}
refresh();
setInterval(refresh,20000);
setInterval(render,15000);
