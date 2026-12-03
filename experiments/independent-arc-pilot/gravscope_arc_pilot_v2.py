"""Fresh synthetic split: local robust residuals and coherent arc segments.
Imports the first pilot's simulator. Not a real-data performance estimate.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, median_filter
from pathlib import Path
import json
from gravscope_arc_pilot import X,Y,R,T,N,stamp,lens,robust_color,score
# Arc segments require support over several adjacent angles, penalizing isolated knots.
P=[]; S=[]
for r in (8,12,16,20,24,28):
 for w in (1.4,2.3):
  radial=np.exp(-.5*((R-r)/w)**2)
  side=np.exp(-.5*((R-r-3.5*w)/(1.4*w))**2)+np.exp(-.5*((R-r+3.5*w)/(1.4*w))**2)
  for a in np.linspace(-np.pi,np.pi,24,endpoint=False):
   for length in (.22,.43):
    ps=[]; ks=[]
    for offset in (-length,0,length):
     d=np.angle(np.exp(1j*(T-a-offset)))
     ang=np.exp(-.5*(d/(length*.56))**2); p=radial*ang; b=side*ang
     k=p-b*p.sum()/max(b.sum(),1e-10); k/=np.linalg.norm(k)
     ps.append(p); ks.append(k)
    P.append(np.sum(ps,axis=0).ravel()); S.append(np.array(ks).reshape(3,-1))
P=np.asarray(P,dtype='float32'); S=np.asarray(S,dtype='float32'); Sflat=S.reshape(-1,N*N)
def whiten(a):
 out=np.zeros_like(a)
 for lo in range(0,48,4):
  m=(R>=lo)&(R<lo+4); v=a[m]; med=np.median(v); sigma=max(.6,1.4826*np.median(abs(v-med))); out[m]=(v-med)/sigma
 return np.clip(out,-5,5)
def ellipse_sub(s,l):
 # short-band centroid/ellipticity, using only central pixels. Fit median elliptical radial profile in long band.
 m=R<9; w=np.maximum(s-np.median(s[R>30]),0)*m; w/=w.sum()+1e-12
 cx=(w*X).sum();cy=(w*Y).sum();dx=X-cx;dy=Y-cy
 cov=np.array([[(w*dx*dx).sum(),(w*dx*dy).sum()],[(w*dx*dy).sum(),(w*dy*dy).sum()]])
 vals,v=np.linalg.eigh(cov); q=np.clip(np.sqrt(max(vals[0],.1)/max(vals[1],.1)),.45,1)
 u=dx*v[0,1]+dy*v[1,1]; t=dx*v[0,0]+dy*v[1,0]; re=np.hypot(u,t/q)
 bins=np.arange(0,100,1.5); cs=[]; med=[]
 for a,b in zip(bins[:-1],bins[1:]):
  m=(re>=a)&(re<b)
  if m.sum()>=8:cs.append((a+b)/2);med.append(np.median(l[m]))
 return l-np.interp(re,cs,median_filter(med,3,mode='nearest'))
def newscore(s,l):
 c=robust_color(s,l); e=ellipse_sub(s,l)
 # smooth component removal + radius-normalized residuals; use short residual as soft veto
 e0=ellipse_sub(s,s); es=whiten(e0); el=whiten(e); cr=whiten(c)
 vals=np.stack([cr.ravel(),el.ravel(),(el-.55*np.maximum(es,0)).ravel()]).astype('float32')
 responses=(Sflat@vals.T).reshape(len(P),3,3)
 # two of three segments must be supported; compare to ordinary sum
 coh=np.median(responses,axis=1); avg=responses.mean(axis=1)
 scores=np.c_[avg,coh]; ix=scores.argmax(axis=0)
 return scores.max(axis=0),ix

def dataset(seed,n,test):
 rng=np.random.default_rng(seed); null=[]; inj=[]; loc=[]
 for i in range(n):
  s,l=stamp(rng,test); z,ix=newscore(s,l); b,_=score(s,l); null.append(np.r_[b[0],z]);
  if not test:continue
  arc=lens(rng); best=P@arc.ravel(); scores=[]; local=[]
  for peak in (2,5):
   ss=s+.04*peak*arc;ll=l+peak*arc; sc,ix=newscore(ss,ll); b,_=score(ss,ll);scores.append(np.r_[b[0],sc]);local.append(best[ix]>=.5*best.max())
  inj.append(scores);loc.append(local)
 return np.array(null),np.array(inj),np.array(loc)
def main():
 dev,_,_=dataset(28173,400,False); val,inj,loc=dataset(97411,400,True); threshold=np.quantile(dev,.975,axis=0)
 names=['legacy_pixel_approx','color_avg','ellipse_avg','ellipse_veto_avg','color_coherent','ellipse_coherent','ellipse_veto_coherent']; report={'dev_n':len(dev),'test_n':len(val),'peak_levels':[2,5],'threshold_quantile':.975,'methods':{}}
 for j,name in enumerate(names):
  base=val[:,j]>threshold[j];hit=inj[:,:,j]>threshold[j];new=hit&~base[:,None];rr={'threshold':float(threshold[j]),'null_alerts':int(base.sum()),'hits':hit.sum(axis=0).tolist(),'incremental_hits':new.sum(axis=0).tolist()}
  if j:rr['localized_incremental_hits']=(new&loc[:,:,j-1]).sum(axis=0).tolist()
  report['methods'][name]=rr
 print(json.dumps(report,indent=2));Path(__file__).with_name('gravscope_arc_pilot_v2_results.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
