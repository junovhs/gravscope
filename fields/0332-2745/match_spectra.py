import csv,sys,math,json
names=['17578','17579','8569','8698','8900']
coords=[(53.037659,-27.711735),(53.037807,-27.711599),(53.053482,-27.765987),(53.053013,-27.765186),(53.053425,-27.765003)]
r=csv.DictReader(sys.stdin)
s=[[] for _ in coords]
count=0
for a in r:
 try:x,y=float(a['ra']),float(a['dec'])
 except (KeyError,ValueError,TypeError):continue
 count+=1
 if not (53.02<x<53.08 and -27.79<y<-27.69):continue
 for j,(ra,dec) in enumerate(coords):
  d=3600*math.hypot((x-ra)*math.cos(math.radians(dec)),y-dec)
  if d<20:
   keep={k:v for k,v in a.items() if k.lower() in ('ra','dec','root','file','source_id','z','zfit','zspec','z_grade','grade','mode','grating','filter','id','pid','z_best','zfit_med','zfit_logpdf','nexp','exptime') or k.startswith('z_')}
   keep['separation_arcsec']=d
   s[j].append(keep)
print(json.dumps(dict(rows_read=count,columns=r.fieldnames[:100],matched={k:sorted(t,key=lambda l:l['separation_arcsec']) for k,t in zip(names,s)}),indent=2))
