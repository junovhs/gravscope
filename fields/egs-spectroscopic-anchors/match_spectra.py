import csv,sys,math,json
names=['7298','7386','105']
coords=[(215.038239,52.877132),(215.037430,52.877472),(214.861679,52.861858)]
r=csv.DictReader(sys.stdin)
s=[[] for _ in coords]
count=0
for a in r:
 try:x,y=float(a['ra']),float(a['dec'])
 except (KeyError,ValueError,TypeError):continue
 count+=1
 if not (214.8<x<215.1 and 52.8<y<52.95):continue
 for j,(ra,dec) in enumerate(coords):
  d=3600*math.hypot((x-ra)*math.cos(math.radians(dec)),y-dec)
  if d<20:
   keep={k:v for k,v in a.items() if k.lower() in ('ra','dec','root','file','source_id','z','zfit','zspec','z_grade','grade','mode','grating','filter','id','pid','z_best','zfit_med','zfit_logpdf','nexp','exptime') or k.startswith('z_')}
   keep['separation_arcsec']=d
   s[j].append(keep)
print(json.dumps(dict(rows_read=count,columns=r.fieldnames[:100],matched={k:sorted(t,key=lambda l:l['separation_arcsec']) for k,t in zip(names,s)}),indent=2))
