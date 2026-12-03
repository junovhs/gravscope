import csv,json,hashlib
from pathlib import Path
import numpy as np
from astropy.io import fits,ascii
root=Path('/tmp/lens/agent-euclid-next');base=Path('../gravscope-agent-euclid-rank')
Q=json.loads(Path('sample.json').read_text())
F=fits.getdata('beacon0959-master.fits');Z=ascii.read('beacon0959.zout')
zp={int(a['id']):a for a in Z}
BANDS=['F090W','F115W','F150W','F277W','F356W','F444W']
def dist(r,d,x,y):
 m=np.radians; return np.degrees(2*np.arcsin(np.minimum(1,np.sqrt(np.sin((m(d)-m(y))/2)**2+np.cos(m(d))*np.cos(m(y))*np.sin((m(r)-m(x))/2)**2))))*3600
def sn(a,b):
 c='JWST_NIRCAM_MULTIPLE_'+b; f,e=float(a['f_'+c]),float(a['e_'+c]); return round(f/e,2) if np.isfinite(f+e) and e>0 else None
def f1(v):
 x=float(v);return x if np.isfinite(x) else None
def nearest(x,d):
 rad=dist(x,d,F['ra'],F['dec']);ii=np.argsort(rad)
 def one(i):
  a=F[i]; n=int(a['id']);z=zp[n];return dict(id=n,sep=float(rad[i]),ra=float(a['ra']),dec=float(a['dec']),MAG_AUTO=f1(a['MAG_AUTO']),zphot=f1(z['z_peak']),z68=[f1(z['l68']),f1(z['u68'])],z_spec_source_catalog=f1(z['z_spec']),catalog_SNR={b:sn(a,b) for b in BANDS})
 return [one(i) for i in ii[rad[ii]<4]][:20],one(ii[0])
names=[('ECLIPSE',base/'eclipse.csv','RA_obj','DEC_obj','Unique_Identifier'),('Euclid-Q1',base/'q1_discovery_engine_lens_catalog.csv','right_ascension','declination','id_str'),('COWLS',root/'COWLS-catalogue.csv','ra','dec','code'),('LensCat',root/'LensCat.csv','RA [deg]','DEC [deg]','name')]
catalogs={}
for n,f,c1,c2,cn in names:
 rows=list(csv.DictReader(open(f)))
 rows=[p for p in rows if p[c1] not in ('','-') and p[c2] not in ('','-')]
 catalogs[n]=(np.array([p[cn] for p in rows]),np.array([float(p[c1]) for p in rows]),np.array([float(p[c2]) for p in rows]))
sources=[]
for key in ('red','controls'):
 for k,d in enumerate(Q[key],1):
  j={'sample':key,'index':k}
  for a in ('source','host'):
   x,z=float(d[a]['ra']),float(d[a]['dec']); field,close=nearest(x,z)
   summary={}
   for n,(ids,ra,dec) in catalogs.items():
    r=dist(x,z,ra,dec);i=np.argmin(r)
    summary[n]=dict(within5=int((r<=5).sum()),nearest_sep_arcsec=float(r[i]),nearest_id=str(ids[i]))
   j[a]=dict(Euclid_id=d[a]['object_id'],ra=x,dec=z,nearest=close,beacon_neighborhood_lt4=field,catalog_crossmatches=summary)
  sources.append(j)
sha=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
out={'beacon_n':len(F),'eazy_n':len(Z),'catalog_counts':{k:len(v[0]) for k,v in catalogs.items()},'input_sha256':{n:sha(f) for n,f,*_ in names}|{k:sha(Path(k)) for k in ('beacon0959-master.fits','beacon0959.zout','cosmos-tap.csv')},'sources':sources}
Path('catalog-cross.json').write_text(json.dumps(out,indent=2)+'\n')
