import argparse, json
from pathlib import Path
import numpy as np
from scipy.interpolate import griddata
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from model import LM,sers,points
def plot(inbase,outbase):
 j=json.loads(inbase.with_suffix('.json').read_text()); plotpoints=np.array(j.get('points_model_arcsec',points)); p=np.load(inbase.with_suffix('.npz')); p=p
 x,y=p['X'],p['Y']; bands=p['bands']; band=int(np.nonzero(bands=='F277W')[0][0])
 mod=j['models']; ordered=[k for k in ('projection','curved','interaction','sis','sie','sie2','projection_freeC','curved_freeC','interaction_freeC','sie_freeC') if k in mod]
 obs=(p['data']-p['foreground'])[band]; fig,axs=plt.subplots(2,len(ordered)+1,figsize=(2.75*(len(ordered)+1),6.0),squeeze=False)
 for ax in axs.ravel():
  ax.set(xlim=(2.45,-1.55),ylim=(-1.55,1.95),aspect='equal');ax.set_xticks([]);ax.set_yticks([])
 for j0,k in enumerate(['observed']+ordered):
  ax,rx=axs[0,j0],axs[1,j0]
  if k=='observed':a=obs; res=obs
  else:
   a=p[k][0,band];res=p[k][2,band]
  for t,r in [(ax,a),(rx,res)]:
   if t is ax: t.pcolormesh(x,y,np.arcsinh(r/3.),shading='auto',cmap='Greys',vmin=-.3,vmax=3.0)
   else:t.pcolormesh(x,y,r,shading='auto',cmap='RdBu_r',vmin=-13,vmax=13)
   for z0,pt in enumerate(plotpoints):
    t.add_patch(Circle(pt,.29,fc='none',ec=['#00a3b4','#00a3b4','#f2a01a'][z0],lw=.9,ls='--'))
   t.plot(0,0,'+',color='#698843',ms=6)
  ax.set_title(k.replace('_',' '));rx.set_xlabel('Residual' if k!='observed' else 'Foreground-subtracted data')
 orientation='rotated model axes' if j.get('geometry',{}).get('rotate90') else 'north up, east left';obj='5872' if not j.get('geometry') else '17818'; fig.suptitle('BEACON / '+obj+' | '+inbase.name+' | F277W\nC is orange; '+orientation+'; identical display limits within rows.',fontsize=14)
 fig.tight_layout();fig.savefig(str(outbase)+'-residuals.png',dpi=150);plt.close(fig)
 if LM is None:return
 for k in [i for i in ('sie','sie_freeC','sie2') if i in mod]:
  z=np.asarray(mod[k]['params']); b,e1,e2,g1,g2,mx,my,sx,sy,re,q,pa=z[:12]
  bx,by=LM.ray_shooting(x,y,[dict(theta_E=b,e1=e1,e2=e2,center_x=mx,center_y=my),dict(gamma1=g1,gamma2=g2,ra_0=0.,dec_0=0.)])
  ss=np.linspace(-.55,.55,151);gx,gy=np.meshgrid(ss+sx,ss+sy)
  values=sers(gx,gy,sx,sy,q,pa,re)*mod[k]['amps'][band][0]
  if k=='sie2':
   dx,dy,re2,q2,pa2=z[12:];values+=sers(gx,gy,sx+dx,sy+dy,q2,pa2,re2)*mod[k]['amps'][band][1]
  fig,axs=plt.subplots(1,3,figsize=(9.5,3.7))
  ext=[sx+ss[-1],sx+ss[0],sy+ss[0],sy+ss[-1]]
  axs[0].imshow(values,origin='lower',extent=ext,cmap='magma',vmin=0,vmax=np.percentile(values,99.8));axs[0].set_title('Parametric source')
  for q0,lab,ax in [(plotpoints[0],'A back-projection',axs[1]),(plotpoints[1],'B back-projection',axs[2])]:
   use=np.hypot(x-q0[0],y-q0[1])<.36
   im=griddata(np.c_[bx[use],by[use]],obs[use],(gx,gy),method='linear')
   ax.imshow(im,origin='lower',extent=ext,cmap='magma',vmin=0,vmax=25);ax.set_title(lab)
  for ax in axs:ax.set(xlabel='Source-plane x (arcsec)',ylabel='y (arcsec)')
  fig.suptitle(k+' | Model-conditional, not independently confirmed')
  fig.tight_layout();fig.savefig(str(outbase)+'-'+k+'-source.png',dpi=140);plt.close(fig)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();plot(a.input,a.output)
