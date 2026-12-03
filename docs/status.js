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
function line(title,desc,timestamp,href){
 const li=document.createElement('li'), label=document.createElement('strong'), p=document.createElement('p');
 label.textContent=title; li.append(label);
 if(timestamp&&Number.isFinite(Date.parse(timestamp))){const t=document.createElement('time');t.dateTime=timestamp;t.textContent=date(timestamp);li.append(t);}
 p.textContent=desc;li.append(p);
 if(href){try{const url=new URL(href);if(url.protocol==='https:'&&url.hostname==='github.com'&&url.pathname.startsWith('/junovhs/gravscope/')){const a=document.createElement('a');a.href=url;a.textContent='View evidence ↗';li.append(a);}}catch{}}
 return li;
}
function render(){
 $('fetch-status').textContent=fetchNote;
 if(!record){$('freshness').textContent='Unavailable';$('freshness').classList.add('warning');return;}
 const s=record, stale=Date.now()>Date.parse(s.valid_until);
 const c=s.coordinator, cHasExpiry=c&&Number.isFinite(Date.parse(c.valid_until));
 const coordinating=Boolean(!stale&&(cHasExpiry?c.state==='working'&&Date.now()<=Date.parse(c.valid_until):s.coordinator_active===true));
 $('freshness').textContent=stale?'STATUS EXPIRED':(coordinating||s.active_agents>0)?'WORKING':'WORK QUEUED';
 $('freshness').classList.toggle('warning',stale);
 $('snapshot').textContent='Recorded '+date(s.observed_at)+(stale?' · No current activity verified':'');
 $('next-run').textContent=Number.isFinite(Date.parse(s.next_checkpoint_at))?'Next scheduled run: '+date(s.next_checkpoint_at):'';
 $('agents').textContent=stale?'–':String(s.active_agents);
 $('agents-note').textContent=stale?'Last recorded: '+s.active_agents+'. Current activity unknown.':(Number.isInteger(s.completed_agents)?s.completed_agents+' research assignments completed. ':'')+
   (coordinating?'Dot is working separately.':'Only research helpers are counted here.');
 $('coverage').textContent=s.coverage.visual_fields+' / '+s.coverage.published_fields;
 $('coverage-note').textContent=s.coverage.visual_fields+' of '+s.coverage.archive_fields+' including supplementary archive entries.';
 $('confirmed').textContent=String(s.confirmed_lenses);
 const jobs=s.agents??[];
 const working=jobs.filter(j=>j.state==='running');
 const helperCount=working.length;
 $('work-summary').textContent=stale?'Last known assignments. Live activity could not be verified.':
   (coordinating?'Dot is working. ':'')+
   (helperCount?helperCount+' research helper'+(helperCount===1?' is':'s are')+' running.':
     coordinating?'No research helpers are running.':'No current work is verified. Next assignments are listed below.');
 const taskEntries=[...working,...jobs.filter(j=>j.state!=='running')]
   .map(j=>line(j.title+(stale?'':' · '+j.state),j.assignment,j.changed_at));
 const dot=coordinating?[line('Dot · Working',cHasExpiry?c.assignment:'Coordinating the research and verifying results.',cHasExpiry?c.changed_at:s.observed_at)]:[];
 const workstreams=s.workstreams.filter(w=>!jobs.some(j=>j.title===w.title))
   .map(w=>line(w.title+(stale?'':' · '+w.state),w.detail));
 const runningEntries=taskEntries.slice(0,helperCount), pastEntries=taskEntries.slice(helperCount);
 $('work').replaceChildren(...dot,...runningEntries,...workstreams,...pastEntries);
 const events=[...(s.agent_events??[])].reverse();
 $('events').replaceChildren(...(events.length?events.map(e=>line(e.event+' · '+e.agent,e.detail,e.at)):
   [line('No events recorded','Agent starts and stops will appear here as they are logged.')]));

 $('results').replaceChildren(...s.results.map(w=>line(w.title,w.detail,w.at,w.href)));
}
async function refresh(){
 for(const url of [REMOTE,new URL('status.json',location.href).href]){
  try{
   const response=await fetch(url+'?t='+Math.floor(Date.now()/15000),{cache:'no-store',signal:AbortSignal.timeout(8000)});
   if(!response.ok)continue;
   const value=await response.json();
   if(!valid(value))continue;
   if(!record||Date.parse(value.observed_at)>Date.parse(record.observed_at))record=value;
   fetchNote=url===REMOTE?'':'Showing the published snapshot; direct refresh unavailable.';
   render();return;
  }catch{}
 }
 fetchNote='Unable to refresh from GitHub.';render();
}
refresh();
setInterval(refresh,20000);
setInterval(render,15000);
