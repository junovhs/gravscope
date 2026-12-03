import numpy as np, json, warnings
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
warnings.filterwarnings('ignore',message='All-NaN slice encountered')
p=np.load('edge-f200w-modelgrid.npz');D=p['science']; E,N=p['east'],p['north'];G=p['valid'];r=np.hypot(E,N);theta=np.arctan2(N,E)
profile_centers=np.arange(.05,2.28,.075)
results=[]; residuals=[]
for row in D:
 # The fit excludes the north structure at +1.0" and a separate holdout in the south.
 objective=[]
 for dx in np.arange(-.06,.061,.03):
  for dy in np.arange(-.06,.061,.03):
   for q in (.8,.88,.96,1):
    for pa in np.deg2rad(np.arange(0,180,30)) if q<1 else (0,):
     u=(E-dx)*np.cos(pa)+(N-dy)*np.sin(pa);v=(N-dy)*np.cos(pa)-(E-dx)*np.sin(pa);s=np.hypot(u,v/q)
     fit=(r>.18)&(r<2.2)&np.isfinite(row)&((np.abs(N)<.70)|(np.abs(E)>.61))
     counts=[];light=[]
     for q0 in profile_centers:
      keep=(np.abs(s-q0)<.040)&fit; counts.append(keep.sum());light.append(float(np.median(row[keep])) if keep.any() else float('nan'))
     allow=np.array(counts)>8
     pred=PchipInterpolator(profile_centers[allow],np.array(light)[allow],extrapolate=False)(s)
     norm=np.nanmedian(np.abs(row[fit]-pred[fit]))
     objective.append((norm,dx,dy,q,pa))
 obj,dx,dy,q,pa=min(objective)
 u=(E-dx)*np.cos(pa)+(N-dy)*np.sin(pa);v=(N-dy)*np.cos(pa)-(E-dx)*np.sin(pa);s=np.hypot(u,v/q)
 fit=(r>.18)&(r<2.2)&np.isfinite(row)&((np.abs(N)<.70)|(np.abs(E)>.61))
 counts=[];light=[]
 for q0 in profile_centers:
  keep=(np.abs(s-q0)<.040)&fit;counts.append(keep.sum());light.append(float(np.median(row[keep])) if keep.any() else float('nan'))
 allow=np.array(counts)>8
 model=PchipInterpolator(profile_centers[allow],np.array(light)[allow],extrapolate=False)(s)
 resid=row-model;residuals.append(resid);results.append(dict(robust_residual=float(obj),center_offset=[float(dx),float(dy)],axis_ratio=q,theta_image_rad=float(pa)))
a=np.array(residuals);ok=np.isfinite(a);n=ok.sum(axis=0)
cube=np.where(n>=2,np.nanmedian(a,axis=0),np.nan)
isv=np.isfinite(cube)
def smooth(z,s):
 o=np.isfinite(z);return np.where(o,gaussian_filter(np.where(o,z,0.),s)/np.maximum(gaussian_filter(o.astype(float),s),1e-30),np.nan)
v=smooth(cube,1.35); per=np.array([smooth(q,1.35) for q in a])
def region(e0,n0,re=.33,rn=.18):
 return ((E-e0)/re)**2+((N-n0)/rn)**2<=1
# Matched sites fixed from the visible northern structure and its opposing side.
A=region(.09,1.11)
B=region(-.09,-1.11)
C=region(-.10,-.58,.18,.16)
def val(v,m):
 u=v[m&np.isfinite(v)]
 return None if u.size<3 else float(np.mean(u))
obs=dict(fit_params=results,north_arc={'mean':val(v,A),'per_dither':[val(q,A) for q in per]},south_opposed={'mean':val(v,B),'per_dither':[val(q,B) for q in per]},south_inner={'mean':val(v,C),'per_dither':[val(q,C) for q in per]},units="cal SCI surface brightness, DQ bits 1, 2, 4, 8 masked; detection diagnostic not calibrated photometric error")
Path=None
open('edge-f200w-dq-residual-summary.json','w').write(json.dumps(obs,indent=2)+'\n')
np.savez_compressed('edge-f200w-dq-residual-cube.npz',east=E,north=N,residuals=a,median=cube,smooth=v)
lo=np.nanmedian(np.abs(v[(r>1)&(r<1.65)]));lo=max(lo,1e-5)
fig,axs=plt.subplots(1,6,figsize=(14.5,2.9),layout='constrained')
for k,(x,ax) in enumerate(zip([*per,v,n],axs)):
 im=ax.imshow(x,extent=[2.5,-2.5,-2.5,2.5],origin='lower',cmap='RdBu_r' if k<5 else 'viridis',vmin=-6*lo if k<5 else 0,vmax=6*lo if k<5 else 4)
 ax.contour(E,N,A,levels=[.5],colors=['#eecd38'],linewidths=.8)
 ax.contour(E,N,B,levels=[.5],colors=['#5adaef'],linewidths=.8)
 ax.set_xlim(2.15,-2.15);ax.set_ylim(-2.12,2.12);ax.set_xlabel('East [″]');ax.set_title('Exposure '+str(k+1) if k<4 else ['Median residual','Residual coverage'][k-4])
axs[0].set_ylabel('North [″]')
fig.suptitle('Published Euclid L009851 · Webb F200W smooth-foreground residual · display only (DQ bits 1, 2, 4, 8 masked)',fontsize=11)
fig.savefig('edge-f200w-dq-residual.jpg',dpi=142);plt.close(fig)
print(obs)
