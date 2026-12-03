import numpy as np, json, sys
from astropy.io import fits,ascii
from astropy.coordinates import SkyCoord
sys.path.insert(0,'/tmp/lens/gravscope/src')
from highz_pair_test import test_geometry
C=fits.getdata('beacon0959-master.fits',1)
Z=ascii.read('beacon0959.zout')
idx={int(a):i for i,a in enumerate(C['id'])}
zidx={int(a):i for i,a in enumerate(Z['id'])}
B=('F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W')
stamps=[(4145,4289,4226),(4145,4289,4266),(3005,3012,3144),(3005,3114,3144),(3005,3150,3184),(3175,3230,3211),(3175,3230,3235)]
def one(case):
 wh=np.array([idx[i] for i in case]); ra=np.asarray(C['ra'][wh],float);dec=np.asarray(C['dec'][wh],float)
 a=SkyCoord(ra=ra,dec=dec,unit='deg')
 dx,dy=a[0].spherical_offsets_to(a[1:]); X=np.array([dx.arcsec,dy.arcsec]).T
 r=np.sqrt((X*X).sum(axis=1));opening=float(np.degrees(np.arccos(np.clip(X[0]@X[1]/np.prod(r),-1,1))))
 flux={}
 for b in B:
  tag='JWST_NIRCAM_MULTIPLE_'+b
  v,e=np.asarray(C['f_'+tag][wh],float),np.asarray(C['e_'+tag][wh],float)
  flux[b]=dict(flux=v.tolist(),err=e.tolist())
  if min(e[1:])>0 and v[1]>e[1]*2:
   ratio=v[2]/v[1]; flux[b]['B_over_A_diagnostic']=[ratio,np.hypot(e[2]/v[1],ratio*e[1]/v[1])]
  else: flux[b]['B_over_A_diagnostic']=None
 m=test_geometry(ra[[1,2,0]],dec[[1,2,0]],n=12000)
 return dict(host=case[0],A=case[1],B=case[2],offsets=X.tolist(),radii=r.tolist(),opening=opening,source_z_peak=[float(Z[zidx[q]]['z_peak']) for q in case],flux_catalog=flux,results=m)
rows=[]
def sanitize(a):
 if isinstance(a,dict):return {k:sanitize(v) for k,v in a.items()}
 if isinstance(a,(tuple,list)):return [sanitize(x) for x in a]
 if isinstance(a,(float,np.floating))and not np.isfinite(a):return None
 return a
for c in stamps:
 a=one(c); rows.append(a)
 print(c, a['source_z_peak'], a['opening'],a['results']['n_opposite_parity'],a['results']['min_misalignment'],{b:np.round(t['B_over_A_diagnostic'],2).tolist() for b,t in a['flux_catalog'].items() if t['B_over_A_diagnostic']},flush=True)
open('geometry-decisions.json','w').write(json.dumps(sanitize(rows),indent=2,default=float,allow_nan=False)+'\n')
