"""Descriptive calibrated ring/core contrast on known SPT0418 only, not a lens selector."""
import json
from pathlib import Path
import numpy as np
data=np.load('regridded.npz')['SPT0418-published']
q=(np.arange(data.shape[1])-(data.shape[1]-1)/2)*3.78/data.shape[1]
r=np.hypot(q[:,None],q[None,:])
rows=[]
for b,z in zip(['F150W','F277W','F356W','F444W'],data):
 bg=np.median(z[(r>=1.6)&(r<=1.8)])
 core=np.median(z[r<=.30])-bg
 ring=np.median(z[(r>=.95)&(r<=1.40)])-bg
 rows.append({'filter':b,'local_median_MJy_sr':float(bg),'core_median_above_local_MJy_sr':float(core),'ring_annulus_median_above_local_MJy_sr':float(ring),'annulus_over_core':float(ring/core)})
Path('photometric-context.json').write_text(json.dumps({'core_arcsec':[0,.30],'ring_arcsec':[.95,1.40],'local_arcsec':[1.6,1.8],'data':rows,'caveat':'Same reference center, descriptive image-plane brightness only. No PSF matching, component subtraction, correlated-error propagation or flux measurement of the lensed galaxy. The local ring can include companion and foreground light.'},indent=2)+'\n')
print(rows)
