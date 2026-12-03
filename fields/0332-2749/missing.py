import json
import numpy as np
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from scipy.signal import fftconvolve
P=json.load(open('positional-shortlist.json'))
D=json.load(open('geometry.json'))
out={}
for field,pair,fg in (('a16743','16743-16977','17007'),('a16743','16743-16977','17010'),('a24726','24726-24219','24524')):
 t=P[field][pair][fg]
 root=Path(field)
 for b in ('F200W','F356W','F444W'):
  p=next(root.glob('*'+b+'_drz_sci.fits')); a=fits.getdata(p);w=WCS(fits.getheader(p));pix=np.linalg.norm(w.pixel_scale_matrix[:,0])*3600
  d=D[field]['neighbors']
  wl=np.array([j['coordinates'] for j in d]); X,Y=np.meshgrid(np.arange(a.shape[1]),np.arange(a.shape[0]))
  x,y=w.world_to_pixel_values(*wl.T);th=np.arange(-22,23)*pix;r=np.hypot(th[:,None],th[None,:])
  ap=r<.18;ann=(r>.32)&(r<.46)
  ok=np.isfinite(a)&(a!=0);res=fftconvolve(np.where(ok,a,0),ap.astype(float)-ann*ap.sum()/ann.sum(),mode='same')
  excl=fftconvolve(~ok,ap|ann,mode='same')>.1
  valid=~(np.any(np.hypot(X[None]-x[:,None,None],Y[None]-y[:,None,None])*pix<.52,axis=0)|excl)&(X>18)&(Y>18)&(X<a.shape[1]-18)&(Y<a.shape[0]-18)
  ga=np.rint(w.world_to_pixel_values(*d[0]['coordinates'])).astype(int)
  fgpos=SkyCoord(*t['foreground']['coordinates'],unit='deg')
  for j,m in enumerate(t['trial']['best_conditional_models']):
   for k,r in enumerate(m['roots']):
    if r['min_offset_to_catalog_anchors']<.20 or r['abs_point_amplification_ratio_to_A']<.40:continue
    pos=fgpos.spherical_offsets_by(*[s/3600 for s in r['xy_arcsec']]) if False else fgpos.spherical_offsets_by(*[s*__import__('astropy').units.arcsec for s in r['xy_arcsec']])
    rx,ry=np.rint(w.world_to_pixel_values(pos.ra.deg,pos.dec.deg)).astype(int)
    s=(pair,fg,j,k)
    R=out.setdefault('/'.join(map(str,s)),dict(ra=pos.ra.deg,dec=pos.dec.deg,ratio=r['abs_point_amplification_ratio_to_A'],dist_to_anchor=r['min_offset_to_catalog_anchors'],flux={}))
    if not(18<rx<a.shape[1]-18 and 18<ry<a.shape[0]-18) or excl[ry,rx]:continue
    ss=res[valid&(np.hypot(X-rx,Y-ry)*pix<1.7)]
    if ss.size<100:continue
    med=np.median(ss);sd=1.4826*np.median(abs(ss-med))
    R['flux'][b]=dict(native=float((res[ry,rx]-med)/sd),predicted=float((res[ga[1],ga[0]]-med)/sd*r['abs_point_amplification_ratio_to_A']))
Path('native-root-check.json').write_text(json.dumps(out,indent=2)+'\n')
for key,v in out.items():
 d=v['flux'].get('F444W')
 print(key,round(v['dist_to_anchor'],3),round(v['ratio'],2),[round(d[k],2) for k in ('native','predicted')] if d else 'uncovered')
