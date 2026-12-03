from PIL import Image,ImageDraw
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from pathlib import Path
R=np.load('heldout-competitor-residuals.npz')
layout=[None,'ordinary_neighbor','10']
fig,axs=plt.subplots(3,3,figsize=(7.1,7.7),layout='constrained')
t=np.percentile(R['full_background'][0],[4,99]);v=max(np.nanmax(abs(R['full_background'][3][R['full_background'][4]>0])),1e-5)
for j,(label,name) in enumerate(zip(layout,['outer background only','separate F277W neighbor','SIE + shear from A only'])):
 d,g,s,r,mask,outer=R[f'full_{label or "background"}']
 pairs=[(d,'F356W B: observation','gray',t),(g+s,f'{name}: forecast','gray',t),(r,'Residual: observed minus forecast','RdBu_r',[-v,v])]
 for i,(f,l,cm,mm) in enumerate(pairs):
  ax=axs[j,i];ax.imshow(f,origin='lower',cmap=cm,vmin=mm[0],vmax=mm[1],interpolation='nearest')
  if i!=0:ax.contour(mask,[.5],colors='cyan' if i==1 else 'black',linewidths=.6)
  ax.set_title(l,fontsize=8);ax.set_xticks([]);ax.set_yticks([])
fig.suptitle('BEACON 1420+5253 / 11597 — B core withheld\nForeground+source model trained without F356W B core',fontsize=11)
fig.savefig('11597-B-holdout.jpg',dpi=125,pil_kwargs={'quality':84})
