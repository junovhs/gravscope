import csv,hashlib,json
from astropy import units as u
from astropy.coordinates import SkyCoord
from pathlib import Path
d=json.load(open('diagnostic.json'))
out={}
for label,f,ra,dec,name,source in [
 ('AnomalyMatch final table','../gravscope-0015-archive/lenses_confirmed.csv','RA','DEC','our_ID','https://doi.org/10.5281/zenodo.19147582'),
 ('LensCat','../gravscope-0015-archive/LensCat.csv','RA [deg]','DEC [deg]','name','https://lenscat.readthedocs.io/'),
 ('Euclid ECLIPSE DR1','../gravscope-0015-archive/eclipse.csv','RA_obj','DEC_obj','Unique_Identifier','https://zenodo.org/records/19654904')]:
 with open(f) as fp: sha=hashlib.file_digest(open(f,'rb'),'sha256').hexdigest();rows=list(csv.DictReader(fp))
 buf=[]
 for row in rows:
  try:buf.append((float(row[ra]),float(row[dec]),row[name]))
  except (TypeError, ValueError):continue
 sky=SkyCoord([x[0] for x in buf],[x[1] for x in buf],unit='deg')
 res=[]
 for ident,key in [(h,[float(k) for k in v['coords'][2].split()]) for h,v in d.items()]:
  pt=SkyCoord(*key,unit='deg');dist=pt.separation(sky).arcsec;j=int(dist.argmin());res.append(dict(host=ident,ra=key[0],dec=key[1],nearest=buf[j][2],nearest_sep_arcsec=float(dist[j]),within10=int((dist<=10).sum())))
 print(label,len(buf),[(x['host'],round(x['nearest_sep_arcsec'],1),x['within10']) for x in res])
 out[label]=dict(source=source,sha256=sha,rows=len(buf),radius_arcsec=10,matches=res)
Path('candidate-crossmatch.json').write_text(json.dumps(out,indent=2)+'\n')
