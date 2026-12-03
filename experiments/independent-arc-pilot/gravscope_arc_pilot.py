"""Synthetic-only pilot: robust color subtraction + curved arc filter.
No real JWST data; not a reproduction of Gravscope's full ranker.
Run: OPENBLAS_NUM_THREADS=1 python gravscope_arc_pilot.py
"""
import numpy as np
from scipy.ndimage import gaussian_filter, median_filter
from pathlib import Path
import json
N=64; Y,X=np.mgrid[:N,:N]-31.5; R=np.hypot(X,Y); T=np.arctan2(Y,X)
# templates at 0.063 arcsec/pixel, covering 0.38--1.89 arcsec
P=[]; K=[]
for r in (6,10,14,18,22,26,30):
 for w in (1.5,2.7):
  radial=np.exp(-.5*((R-r)/w)**2)
  for a in np.linspace(-np.pi,np.pi,16,endpoint=False):
   d=np.angle(np.exp(1j*(T-a)))
   for length in (.24,.55):
    p=radial*np.exp(-.5*(d/length)**2); k=p-radial*p.sum()/radial.sum()
    P.append(p.ravel()); K.append((k/np.linalg.norm(k)).ravel())
P=np.array(P,dtype='float32'); K=np.array(K,dtype='float32')
ann=[(R>=lo)&(R<lo+4) for lo in range(0,48,4)]
centers=np.arange(2,48,4)
# Separate seed for test population, with more contaminants and color gradients.
def stamp(rng,test):
 q=rng.uniform(.42,1); theta=rng.uniform(0,np.pi); c,s=np.cos(theta),np.sin(theta)
 dx=X-rng.uniform(-.6,.6); dy=Y-rng.uniform(-.6,.6)
 u=c*dx+s*dy; v=-s*dx+c*dy; ell=np.hypot(u,v/q)
 re=rng.uniform(3,9); n=rng.uniform(1,3); bn=2*n-.333
 host=np.exp(-bn*((ell/re)**(1/n)-1)); host*=rng.uniform(20,80)/host.max()
 # diffuse disk/spiral, color gradient, and red/blue compact contaminants
 disk=rng.uniform(.1,.6)*host.max()*np.exp(-ell/rng.uniform(5,13)); spiral=(1+.25*np.cos(2*T-1.8*np.log(R+1)+theta))
 short=host+disk*spiral
 long=host*rng.uniform(.7,1.9)*(1+rng.uniform(-.15,.5 if test else .35)*np.tanh((R-8)/9))+disk*spiral*rng.uniform(.55,2)
 for _ in range(rng.poisson(3.8 if test else 2.8)):
  x,y=rng.uniform(-29,29,2); width=rng.uniform(.65,2.5); amp=rng.uniform(.7,9); cl=np.exp(-.5*((X-x)**2+(Y-y)**2)/width**2)
  short+=amp*cl; long+=amp*rng.uniform(.15,3.5)*cl
 # Add intrinsic arc-like contaminants for difficult negatives.
 if rng.random()<(.25 if test else .20):
  a=rng.uniform(-np.pi,np.pi); rr=rng.uniform(7,26); dd=np.angle(np.exp(1j*(T-a)))
  cl=np.exp(-.5*((R-rr)/rng.uniform(1.3,3))**2-.5*(dd/rng.uniform(.18,.6))**2)*rng.uniform(1,5)
  short+=cl*rng.uniform(.2,2); long+=cl*rng.uniform(.4,1.8)
 # common Gaussian PSF after ideal matching, correlated background noise
 def noise():
  z=gaussian_filter(rng.normal(size=(N,N)),.65); return z/z.std()
 return gaussian_filter(short,1.1)+noise(),gaussian_filter(long,1.1)+noise()
def lens(rng):
 # SIS + external shear; finite Gaussian source ray traced in source plane
 b=rng.uniform(7,26); off=rng.uniform(.06,.85)*b; phi=rng.uniform(-np.pi,np.pi); sx,sy=off*np.cos(phi),off*np.sin(phi)
 g1,g2=rng.uniform(-.12,.12,2); r=np.maximum(R,.1)
 bx=X-b*X/r-g1*X-g2*Y; by=Y-b*Y/r-g2*X+g1*Y
 size=rng.uniform(.65,1.8); img=np.exp(-.5*((bx-sx)**2+(by-sy)**2)/size**2); img=gaussian_filter(img,1.1); return img/img.max()
def robust_color(s,l):
 # local regression on short-band template with iterated positive-residual clipping;
 # median-smooth estimated host color by radius; use global sky from edges.
 s=s-np.median(s[R>34]); l=l-np.median(l[R>34]); ratios=[]
 for m in ann:
  a=s[m]; b=l[m]; sel=a>1.5
  if sel.sum()<12: ratios.append(np.nan); continue
  a=a[sel]; b=b[sel]; c=np.clip(np.median(b/a),0,4)
  for _ in range(3):
   e=b-c*a; sig=max(1,1.4826*np.median(abs(e-np.median(e)))); keep=(e<2.0*sig)&(e>-3*sig)
   if keep.sum()>8: c=np.clip(np.sum(a[keep]*b[keep])/np.sum(a[keep]**2),0,4)
  ratios.append(c)
 ratios=np.array(ratios); ok=np.isfinite(ratios)
 if not ok.any(): return l
 ratios=np.interp(centers,centers[ok],ratios[ok]); ratios=median_filter(ratios,3,mode='nearest'); scale=np.interp(R,centers,ratios)
 return l-scale*s

def score(s,l):
 core=R<4; scale=np.clip(s[core].sum()/max(l[core].sum(),1e-10),.025,5)
 color=s-scale*l; bg=color[(R>27)&(R<34)]; sig=max(1.4826*np.median(abs(bg-np.median(bg))),1e-6)
 # approximate original short-band-positive annular pixel statistic, without object terms
 sec=((T+np.pi)*16/(2*np.pi)).astype(int)%16; vals=[]
 for r in (5,7,10,13,17,22,28):
  m=(R>=r)&(R<r*1.35); v=color[m]; z=np.maximum((v-max(np.median(v),np.median(bg)))/sig,0)
  bins=np.bincount(sec[m],weights=np.clip(z-1.7,0,10),minlength=16)/np.bincount(sec[m],minlength=16).clip(1)
  sm=bins+np.roll(bins,1); vals.append((np.minimum(sm,np.roll(sm,8))+.3*sm).max())
 # compare identical arc bank with globally reversed color and local foreground subtraction
 rev=-color/max(scale,.025); resid=robust_color(s,l)
 arr=np.stack([rev.ravel(),resid.ravel(),l.ravel()]).astype('float32')
 response=K@arr.T; indices=response.argmax(axis=0); scores=response.max(axis=0)
 return np.r_[max(vals),scores],indices

def dataset(seed,n,test):
 rng=np.random.default_rng(seed); null=[]; inj=[]; loc=[]; overlaps=[]
 for i in range(n):
  s,l=stamp(rng,test); z,_=score(s,l); null.append(z)
  if not test: continue
  arc=lens(rng); best=P@arc.ravel(); maxover=best.max(); scores=[]; local=[]; ov=[]
  for peak in (2,5):
   sc,ix=score(s+.04*peak*arc,l+peak*arc); scores.append(sc); oo=best[ix]/maxover; local.append(oo>=.5); ov.append(oo)
  inj.append(scores);loc.append(local);overlaps.append(ov)
 return np.array(null),np.array(inj),np.array(loc),np.array(overlaps)

def main():
 dev,_,_,_=dataset(1729,400,False); val,inj,loc,ov=dataset(7342,400,True); threshold=np.quantile(dev,.975,axis=0)
 names=['legacy_pixel_approx','reverse_color_arc','local_color_arc','long_band_arc']; report={'dev_n':len(dev),'test_n':len(val),'peak_levels':[2,5],'threshold_quantile':.975,'methods':{}}
 for j,name in enumerate(names):
  base=val[:,j]>threshold[j]; hit=inj[:,:,j]>threshold[j]; new=hit&~base[:,None]; rr={'threshold':float(threshold[j]),'null_alerts':int(base.sum()),'hits':hit.sum(axis=0).tolist(),'incremental_hits':new.sum(axis=0).tolist()}
  if j: rr['localized_incremental_hits']=(new&loc[:,:,j-1]).sum(axis=0).tolist()
  report['methods'][name]=rr
 print(json.dumps(report,indent=2)); Path(__file__).with_name('gravscope_arc_pilot_results.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__': main()
