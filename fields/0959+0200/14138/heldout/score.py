"""Pixel scores for frozen A-only SIE models; individual post-reveal best noted as oracle."""
import json,numpy as np
from pathlib import Path
from scipy.signal import fftconvolve
from scipy.ndimage import gaussian_filter,shift
from astropy.io import fits
from astropy.wcs import WCS
from lenstronomy.LensModel.Profiles.sie import SIE
lens=SIE(NIE=False)
P=Path('/tmp/lens/agent-euclid-next')
data=np.load('F444W-holdout-arrays.npz')
model=json.load(open('host-A-only-fit.json'))['F444W']['main']
prediction=json.load(open('A-blind-predictions.json'))
j=WCS(fits.getheader(P/'stamps/14138-padded/F444W.fits')).celestial.pixel_scale_matrix*3600
bg=data['model_bg']+data['model_A']
Bpix=data['catalog_pixels'][2]; hpix=model['H_pixel']; A=np.array(model['A_sky']); Ac=np.asarray(model['A_cov'])
PSF=data['PSF']; m=data['holdout']; D=data['data']; R=D-bg
Y,X=np.indices(D.shape)
xmin,xmax=max(0,round(Bpix[0])-40),min(D.shape[1],round(Bpix[0])+41)
ymin,ymax=max(0,round(Bpix[1])-40),min(D.shape[0],round(Bpix[1])+41)
cut=np.s_[ymin:ymax,xmin:xmax]
xl=X[cut]; yl=Y[cut]; core=m[cut]; y0=R[cut][core]
def psf_at(p,s):
 buf=np.zeros_like(xl,dtype=float); c=np.stack((xl-p[0],yl-p[1]))
 lo=np.round(p).astype(int); px=(xl-lo[0])+PSF.shape[1]//2; py=(yl-lo[1])+PSF.shape[0]//2
 d=shift(gaussian_filter(PSF,s),[p[1]-lo[1],p[0]-lo[0]],order=3,mode='constant')
 q=(px>=0)&(px<PSF.shape[1])&(py>=0)&(py<PSF.shape[0]);buf[q]=d[py[q],px[q]]
 return buf
catalog_ids=list(dict.fromkeys([14138,13811,14363,14321,14276,14314,14345,14203,14408,14113,14237,14321,14379]))
plane=np.stack([*(psf_at(data['catalog_pixels'][catalog_ids.index(k)],2.0) for k in model['holdout_nuisance_ids']),
    np.ones_like(xl),(xl-Bpix[0])/11,(yl-Bpix[1])/11],axis=-1)[core]
pinv=np.linalg.pinv(plane)
project=lambda a:a-plane@(pinv@a)
y0=project(y0)
def compact(s):
 v=project(psf_at(Bpix,s)[core]); f=np.dot(v,y0)/np.dot(v,v)
 return np.linalg.norm(y0-f*v)**2,f
# Three subpixel samples per axis; source brightness fixed by A-only integrated photometry.
pp=np.array([(x,y) for x in (-1/3,0,1/3) for y in (-1/3,0,1/3)])
xx=j[0,0]*(xl[None]-hpix[0]+pp[:,0,None,None])+j[0,1]*(yl[None]-hpix[1]+pp[:,1,None,None])
yy=j[1,0]*(xl[None]-hpix[0]+pp[:,0,None,None])+j[1,1]*(yl[None]-hpix[1]+pp[:,1,None,None])
detpix=abs(np.linalg.det(j))
def ray(a):
 b,e1,e2,g1,g2=[a[z] for z in ('b','e1','e2','g1','g2')]
 ax,ay=lens.derivatives(*A,b,e1,e2)
 sx=(1-g1)*A[0]-g2*A[1]-ax;sy=(1+g1)*A[1]-g2*A[0]-ay
 H=np.asarray(lens.hessian(*A,b,e1,e2)).reshape(2,2)
 JA=np.array([[1-g1,-g2],[-g2,1+g1]])-H
 cs=JA@Ac@JA.T; w=np.linalg.inv(cs)
 alpha,beta=lens.derivatives(xx,yy,b,e1,e2)
 ss=(1-g1)*xx-g2*yy-alpha-sx;tt=(1+g1)*yy-g2*xx-beta-sy
 I=((model['A_flux']*abs(np.linalg.det(JA))*detpix)/(2*np.pi*np.sqrt(np.linalg.det(cs))))*np.exp(-.5*(w[0,0]*ss**2+2*w[0,1]*ss*tt+w[1,1]*tt**2))
 pix=fftconvolve(I.mean(axis=0),PSF,mode='same')
 py=project(pix[core])
 return (np.linalg.norm(y0-py)**2,pix)
results={}
for k,v in prediction.items():
 families=v['cone_020']['families']
 r=[]
 for z in families:
  sse,_=ray(z);r.append([sse,z['B_offset'],z['B_over_A'],z['B_sigmas'][-1],z['b'],z['i']])
 r=sorted(r)
 results[k]=dict(predictive_compared=len(r),scores=r,
    best_oracle_RMSE=np.sqrt(r[0][0]/len(y0)) if r else None,
    best_if_010_RMSE=min([np.sqrt(x[0]/len(y0)) for x in r if x[1]<.1],default=None),
    fraction_beats_null=np.mean([x[0]<np.linalg.norm(y0)**2 for x in r]) if r else None)
 if len(r):
  a=next(z for z in families if z['i']==r[0][5] and z['B_offset']==r[0][1])
  _,pix=ray(a)
  np.savez_compressed(f'best-{k}-holdout.npz',input_residual=R[cut],B_prediction=pix,holdout=core, residual=R[cut]-pix)
results['observed_compact_post_reveal']=dict(n_pix=len(y0),null_RMSE=np.sqrt(np.linalg.norm(y0)**2/len(y0)),best_compact_RMSE=np.sqrt(min(compact(s)[0] for s in np.linspace(0,6,13))/len(y0)))
Path('pixel-prediction-scores.json').write_text(json.dumps(results,indent=2)+'\n')
for k,v in results.items(): print(k,{q:z for q,z in v.items() if q!='scores'})
