"""Audit raw aperture matches against fixed-positions local foreground/sky nulls."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from PIL import Image,ImageDraw
from scipy.optimize import least_squares
from scipy import ndimage
p=argparse.ArgumentParser();p.add_argument('survey',type=Path);a=p.parse_args();D=a.survey
bands=['f090w','f150w','f200w','f277w','f356w','f444w']
T=json.loads((D/'two-image-grid.json').read_text())
R={(r['i']+1,r['band']):r for r in json.loads((D/'cutout-receipts.json').read_text())}
C=json.loads((D/'selection.json').read_text())['selected']
opts={}
for p in T:
 take=[]
 for b in bands[2:]:
  take.append({i for i,t in enumerate(p['filter'][b]['trials']) if t.get('aperture_BA') is not None and t['measurement']['diagnostic_snr']>=5 and .5<t['aperture_BA']/t['expected_sis_BA']<2})
 cand=set.intersection(*take)
 if cand:opts[p['case']]=[dict(idx=i,icrs=p['filter']['f277w']['trials'][i]['coord'],q=p['filter']['f277w']['trials'][i]['expected_sis_BA']) for i in sorted(cand)]
fig=Image.new('RGB',(6*112,len(opts)*139+23),'#080f18');pen=ImageDraw.Draw(fig)
for i,b in enumerate(bands):pen.text((i*112+7,4),b,fill='white')
out=[];arrays={}
for m,(case, candidates) in enumerate(opts.items()):
 h=C[case-1]['deflector']; s=C[case-1]['src']; channels=[]
 def sky(o,w):return np.array(w.world_to_pixel_values(o['ra'],o['dec']),float)
 for j,b in enumerate(bands):
  data=D/'native'/f'S{case:02d}-{b}.fits';meta=R[case,b]
  assert hashlib.sha256(data.read_bytes()).hexdigest()==meta['sha256']
  with fits.open(data,memmap=True) as f:
   I=f[0].data.astype(float); mask=np.isfinite(I)&np.isfinite(f[1].data)&(f[1].data>0); w=WCS(f[0].header).celestial
  F,S=[sky(q,w) for q in (h,s)];B=[np.array(w.world_to_pixel_values(*q['icrs']),float) for q in candidates]
  sc=meta['scale']; xx,yy=np.meshgrid(np.arange(I.shape[1]),np.arange(I.shape[0]))
  x=xx-F[0];y=yy-F[1]; Rf=np.hypot(x,y)
  dist=[np.hypot(xx-q[0],yy-q[1]) for q in [S]+B]
  cut=Rf<max(14,min(28,np.linalg.norm(S-F)*1.2+5))
  learn=mask&cut
  for v in dist:learn&=v>4.
  if learn.sum()<80:
   channels.append(dict(filter=b,status='cannot isolate foreground from masked locations'));continue
  sky0=float(np.median(I[learn]));noise=float(1.4826*np.median(abs(I[learn]-sky0)))
  max0=float(np.clip(float(I[round(F[1]),round(F[0])])-sky0,noise,np.inf))
  if noise<=0:
   channels.append(dict(filter=b,status='no measurable local noise'));continue
  def model(z):
   dx,dy,angle,ell,siz,amp,amp2,base,tx,ty=z
   u=np.cos(angle)*(x-dx)+np.sin(angle)*(y-dy);v=-np.sin(angle)*(x-dx)+np.cos(angle)*(y-dy)
   q=u*u+(v/ell)**2
   return amp*np.exp(-.5*q/siz**2)+amp2*np.exp(-.5*q/(2.35*siz)**2)+base+tx*x/14+ty*y/14
  rr=[]
  for s0 in [.85,1.35,1.8]:
   g=least_squares(lambda p:((model(p)-I)[learn]/noise),[0,0,0,.85,max(s0+.1,1.9),max0*.7,max0*.2,sky0,0,0],
       bounds=([-2,-2,-np.pi,.3,s0,0,0,sky0-6*noise,-max0,-max0],
               [2,2,np.pi,1,7,max0*7,max0*7,sky0+6*noise,max0,max0]),loss='soft_l1',max_nfev=100)
   M=model(g.x);E=I-M;med=float(np.median(E[learn]));rn=float(1.4826*np.median(abs(E[learn]-med)))
   ff=[];ns=[];offset=[]
   for q in dist:
    k=(q<=3)&mask
    if not k.any():ff.append(None);ns.append(None);offset.append(None);continue
    ff.append(float((E[k]-med).sum()));ns.append(float((E[k]-med).sum()/(max(rn,np.finfo(float).eps)*np.sqrt(k.sum()))))
    idx=np.unravel_index(np.argmax(np.where(k,E,-np.inf)),E.shape);offset.append(float(q[idx]*sc))
   rr.append(dict(width_floor_px=s0,optimizer_success=bool(g.success),f=ff,diagnostic_snr=ns,peak_offsets_arcsec=offset,
     fit_pixels=int(learn.sum()),BA=[f/ff[0] if f is not None and ff[0] and ff[0]>0 else None for f in ff[1:]],
     parameters=g.x.tolist()))
   if s0==1.35 and b in ['f150w','f444w']:
    y0,x0=round(F[1]),round(F[0]);t=np.s_[y0-48:y0+49,x0-48:x0+49]
    arrays.update({f'S{case:02d}-{b}-{n}':p[t].astype(np.float32) for n,p in [('observed',I),('smooth-model',M),('residual',E),('fit-mask',learn)]})
  channels.append(dict(filter=b,trials=rr,arcsec_per_pixel=sc,source_to_centroid_arcsec=float(np.linalg.norm(S-F)*sc),
             b_to_centroid_arcsec=[float(np.linalg.norm(q-F)*sc) for q in B]))
  size=110;cx,cy=map(lambda q:int(round(q)),F); q=48;sp=np.s_[cy-q:cy+q+1,cx-q:cx+q+1]
  Z=I[sp];valid=mask[sp]; med=np.median(Z[valid]); n=1.4826*np.median(abs(Z[valid]-med)); pic=np.where(valid,np.arcsinh(np.clip((Z-med)/(3*n),0,20))/np.arcsinh(20),0.)
  tile=Image.fromarray((np.flipud(pic)*255).astype(np.uint8)).convert('RGB').resize((size,size),Image.Resampling.BILINEAR)
  x0=j*112;y0=m*139+24;fig.paste(tile,(x0,y0))
  paint=ImageDraw.Draw(fig); scale=size/(q*2+1)
  for xy,col in [(F,'#ffb71b'),(S,'#56d7ff')]+[(q,'#ff6fbc') for q in B]:
   xx0=x0+(xy[0]-cx+q+.5)*scale;yy0=y0+(cy+q-xy[1]+.5)*scale
   paint.ellipse((xx0-3,yy0-3,xx0+3,yy0+3),outline=col)
  if j==0:paint.text((x0+4,y0+114),f'S{case:02} L/A/B',fill='#ffffff')
 out.append(dict(case=case,positions=candidates,filters=channels))
fig.save(D/'aperture-passed-neighborhoods.jpg',quality=90,optimize=True)
(D/'aperture-pass-foreground-null.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
np.savez_compressed(D/'local-null-model-residuals.npz',**arrays)
