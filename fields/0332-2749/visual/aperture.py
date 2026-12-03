"""Native same-radius local background and blank-azimuth sensitivity diagnostics."""
from pathlib import Path
import numpy as np,json
from scipy.ndimage import gaussian_filter
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from astropy.io import fits
from scipy import stats
X=json.loads(Path('focus-data.json').read_text()); A=np.load('focus-exact.npz')
G=json.loads(Path('geometric-tests.json').read_text())
D=json.loads(Path('headers.json').read_text())
w=WCS(fits.Header.fromstring(D['0332-2749/F356W/sci']['h'],sep='\n')).celestial
D2={int(q['id']):q for r in X.values() for q in [r['center']]+r['neighbors']}
def loc(id):
 return [D2[id][k] for k in ('x','y')]
F={}
for h in (18982,16437,5997,9479,13941,17776,11877,21657):
 a,b,_=G[str(h)]['id_order']; hx,hy=loc(h); ax,ay=loc(a);bx,by=loc(b)
 shape=A[f'{h}_F356W_sci'].shape; N=(shape[0]-1)//2
 X0,Y0=round(hx)-N,round(hy)-N
 yy,xx=np.mgrid[Y0:Y0+shape[0],X0:X0+shape[1]].astype(float)
 ra,rb=(np.hypot(u-hx,v-hy) for u,v in ((ax,ay),(bx,by)))
 rad=np.hypot(xx-hx,yy-hy)
 radi=np.rint(rad).astype(int)
 def d(u,v):return np.hypot(xx-u,yy-v)
 def noise_recipe(res,valid,residual_best,r,u,v,r_0):
  q=d(u,v)<=r
  if np.mean(valid[q])<.92:return None
  value=np.sum(res[q]); blanks=[]
  for th in np.linspace(-np.pi,np.pi,48,endpoint=False):
   bu,bv=(hx+r_0*np.cos(th),hy+r_0*np.sin(th))
   if min(np.hypot(bu-ju,bv-jv) for ju,jv in ((ax,ay),(bx,by)))<2*r+1:continue
   if not (xx[0,0]+r<=bu<=xx[0,-1]-r and yy[0,0]+r<=bv<=yy[-1,0]-r):continue
   mask=d(bu,bv)<=r
   if np.mean(valid[mask])<.98:continue
   blanks.append(float(np.sum(res[mask])))
  if len(blanks)<10:return None
  bl=np.array(blanks); bg=float(np.median(bl)); sig=float(1.4826*np.median(np.abs(bl-bg)))
  return dict(sum=float(value),blank_median=bg,blank_MAD_estimate=sig,contrast=float((value-bg)/sig) if sig>0 else None,blank_azimuth_count=len(blanks))
 F[h]={}
 for band in ['F090W','F115W','F150W','F200W','F277W','F356W','F444W']:
  im=A[f'{h}_{band}_sci'];rms=A[f'{h}_{band}_rms'];good=np.isfinite(im)&(im!=0)&np.isfinite(rms)&(rms>0)
  bg=good&(d(ax,ay)>13)&(d(bx,by)>13); bins=np.arange(int(np.max(radi))+1)
  p=np.full(len(bins),np.nan)
  for i in bins:
   vals=im[bg&(radi==i)]
   if len(vals)>5:p[i]=np.median(vals)
  validbin=np.where(np.isfinite(p))[0]
  prof=np.interp(bins,validbin,p[validbin])
  res=im-prof[radi]
  F[h][band]={}
  for radius in (4,6,8):
   c,d2=(noise_recipe(res,good,False,radius,ux,uy,dist) for ux,uy,dist in ((ax,ay,ra),(bx,by,rb)))
   ratio=(d2['sum']-d2['blank_median'])/(c['sum']-c['blank_median']) if c and d2 and c['sum']>c['blank_median'] else None
   F[h][band][radius]=dict(A=c,B=d2, B_over_A=ratio)
 for b_ in ('F150W','F277W','F356W','F444W'):
  print(h,b_,[None if F[h][b_][i]['B_over_A'] is None else round(F[h][b_][i]['B_over_A'],3) for i in (4,6,8)])
 # Decisive extra-image tests only for covered positive, moderately significant A.
 models=(G[str(h)]['nominal_geometry'] or {}).get('best_conditional_models',[])
 center=SkyCoord(D2[h]['ra'],D2[h]['dec'],unit='deg')
 b_='F356W';im=A[f'{h}_{b_}_sci'];rms=A[f'{h}_{b_}_rms'];good=np.isfinite(im)&(im!=0)&np.isfinite(rms)&(rms>0)
 bg=good&(d(ax,ay)>13)&(d(bx,by)>13)
 bins=np.arange(int(np.max(radi))+1);p=np.full(len(bins),np.nan)
 for i in bins:
  vals=im[bg&(radi==i)]
  if len(vals)>5:p[i]=np.median(vals)
 v=np.where(np.isfinite(p))[0];res=im-np.interp(bins,v,p[v])[radi]
 roots=[]
 for k,m in enumerate(models):
  for root in m['roots']:
   if root['min_offset_to_catalog_anchors']<.18:continue
   sx,sy=root['xy_arcsec']
   from astropy import units as u
   coord=center.spherical_offsets_by(sx*u.arcsec,sy*u.arcsec); px,py=map(float,w.world_to_pixel_values(coord.ra.deg,coord.dec.deg))
   if not (X0+8<=px<=X0+shape[1]-8 and Y0+8<=py<=Y0+shape[0]-8):continue
   aper=noise_recipe(res,good,False,6,px,py,np.hypot(px-hx,py-hy))
   aa=F[h][b_][6]['A']
   if aper is None or aa is None or aper['blank_MAD_estimate']<=0:continue
   sn=(aa['sum']-aa['blank_median'])*root['abs_point_amplification_ratio_to_A']/aper['blank_MAD_estimate']
   roots.append(dict(model=k,xy_arcsec=[sx,sy],ra=float(coord.ra.deg),dec=float(coord.dec.deg),fromA_predicted_contrast=sn,observed_contrast=aper['contrast']))
 F[h]['extra_roots_F356W']=roots
Path('native-apertures.json').write_text(json.dumps(F,indent=2,allow_nan=False)+'\n')
