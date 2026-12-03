import csv, math, json, collections
from pathlib import Path
def sep(a,b,c,d):
 a,b,c,d=map(math.radians,[a,b,c,d])
 u=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
 return math.degrees(2*math.asin(math.sqrt(u)))*3600
A=list(csv.DictReader(open('in/anchors.csv')))
N=[]; J=[]
for a in A:
 p=Path('in/'+a['id']+'-spec.csv')
 if not (p.exists() and p.read_text().startswith('root,file,ra,dec,')): continue
 rr=[]
 for r in csv.DictReader(p.read_text().splitlines()):
  r['sep']=sep(float(a['ra']),float(a['dec']),float(r['ra']),float(r['dec']))
  r['anchor']=a['id']
  r['anchor_z']=float(a['z'])
  r['z']=float(r['z']) if r['z'] else None
  r['grade']=int(r['grade']) if r['grade'] else None
  N.append(r);rr.append(r)
 seen=[]
 for r in sorted(rr,key=lambda r:(r['sep'], -(r['grade'] or 0))):
  if r['sep']<0.25:continue
  if r['z'] is None or r['grade'] not in [3,4,9] or not (0<r['z']<float(a['z'])-0.15):continue
  match=next((q for q in seen if sep(float(q['ra']),float(q['dec']),float(r['ra']),float(r['dec']))<0.2),None)
  if match:
   match['files'].append(r['file'])
   match['zs'].append(r['z'])
   match['grades'].append(r['grade'])
   continue
  r2={k:r[k] for k in ['anchor','anchor_z','srcid','ra','dec','sep','z','grade','root','comment']};r2.update(files=[r['file']],zs=[r['z']],grades=[r['grade']]);seen.append(r2);J.append(r2)
for p,ret in [('raw-extraction-rows.json',N),('foreground-joins.json',J)]: Path('out',p).write_text(json.dumps(ret,indent=2)+'\n')
for aid in [r['id'] for r in A]:
 rows=[j for j in N if j['anchor']==aid]
 fore=sorted([j for j in J if j['anchor']==aid],key=lambda q:q['sep'])
 print(aid, len(rows),[(round(j['sep'],3),j['z'],j['srcid'],j['grade']) for j in fore[:5]])
print('anchors',len(set(j['anchor'] for j in N)), 'extraction_rows',len(N))
for lim in [0.5,1,2,3,4,6,10]: print(lim, len([j for j in J if j['sep']<=lim and j['anchor']!='DIMA-49028']))
