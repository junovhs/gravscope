"""Audit point-source geometry in saved, generally extended-source 5872 fits."""
from pathlib import Path
import argparse,json
import numpy as np
from scipy.optimize import root
from model import LM,points

def roots(beta,kw):
    found=[]
    xy=np.linspace(-3.6,3.6,29)
    for x in xy:
        for y in xy:
            r=root(lambda a:np.asarray(LM.ray_shooting(*a,kw))-beta, [x,y])
            if (r.success and np.linalg.norm(r.fun)<1e-7 and np.linalg.norm(r.x)<3.6
                and all(np.linalg.norm(r.x-p)>1e-4 for p in found)):
                found.append(r.x)
    return np.asarray(found).reshape((-1,2))

def audit(p):
    b,e1,e2,g1,g2,mx,my,sx,sy,re,q,pa=p[:12]
    kw=[dict(theta_E=b,e1=e1,e2=e2,center_x=mx,center_y=my),
        dict(gamma1=g1,gamma2=g2,ra_0=0.,dec_0=0.)]
    beta=np.array(LM.ray_shooting(*points.T,kw)).T
    signs=np.sign(LM.magnification(*points.T,kw)).astype(int)
    centers=[(sx,sy)]
    if len(p)>12:centers.append((sx+p[12],sy+p[13]))
    images=[]
    for center in centers:
        at=roots(np.asarray(center),kw)
        mags=LM.magnification(*at.T,kw)
        images.append([dict(xy=xy.tolist(),parity=int(np.sign(m)),flux_relative_to_brightest=float(abs(m)/np.max(np.abs(mags))),
                            distance_ABC=np.linalg.norm(points-xy,axis=1).tolist())
                       for xy,m in sorted(zip(at,mags),key=lambda tup:-abs(tup[1]))])
    return {'beta_ABC':beta.tolist(),'source_plane_AB_arcsec':float(np.linalg.norm(beta[0]-beta[1])),
            'primary_source_half_light_arcsec':re,'centroid_parity_ABC':signs.tolist(),
            'roots_by_fitted_knot':images}

if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('out',type=Path); a.add_argument('fits',type=Path,nargs='+'); o=a.parse_args()
    d={}
    for p in o.fits:
        obj=json.loads(p.read_text())
        d[str(p)]={m:audit(k['params']) for m,k in obj['models'].items() if m in ('sie','sie2')}
    o.out.write_text(json.dumps(d,indent=2))
