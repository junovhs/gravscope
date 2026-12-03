import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
ALL=('F090W','F115W','F150W','F200W','F277W','F356W','F444W')
q=json.loads(Path('geometry.json').read_text());R={}
for k,d in q.items():
    A=d['neighbors'][0]; sol=[]
    B=tuple(f for f in ALL if list(Path(k).glob('*'+f+'_drz_sci.fits')) and A['flux'][f][1]>0)
    for o in d['neighbors'][1:]:
        if o['distance_arcsec']>3.33:continue
        b=np.array([o['flux'][f] for f in B if f in o['flux']]);a=np.array([A['flux'][f] for f in B if f in o['flux']])
        s=(b[:,1]>0)&(a[:,1]>0)
        if not np.all(s):continue
        det=b[:,0]/b[:,1]
        if np.sum([det[i]>2.5 for i in range(len(B)) if B[i] in ('F200W','F277W','F356W','F444W')])<2:continue
        ff=lambda k:(b[:,0]-k*a[:,0])/np.sqrt(b[:,1]**2+(b[:,0]*.05)**2+k*k*(a[:,1]**2+(a[:,0]*.05)**2))
        m=minimize_scalar(lambda x:sum(ff(x)**2),bounds=(.001,5),method='bounded')
        sol.append(dict(id=o['id'],zbest=o['z']['z_a'],d=o['distance_arcsec'],photo_z_bounds=[o['z']['l68'],o['z']['u68']],bands=B,quotient=(b[:,0]/a[:,0]).tolist(),catalog_SNR=det.tolist(),diagonal_loss=m.fun,ratio=m.x))
    R[k]=sorted(sol,key=lambda x:x['diagonal_loss'])
    print(k,'tested',len(R[k]),[(r['id'],round(r['diagonal_loss'],2),round(r['ratio'],2),round(r['d'],2),round(r['catalog_SNR'][-1],1),r['zbest']) for r in R[k]])
Path('comparators.json').write_text(json.dumps(R,indent=2)+'\n')
