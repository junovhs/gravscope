import json
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve
from astropy.coordinates import SkyCoord
from astropy.constants import c,G
from astropy.cosmology import Planck18 as C
from astropy import units as u
from astropy.io import fits
from astropy.wcs import WCS
geom=json.loads(Path('geometry.json').read_text())
solutions=json.loads(Path('conditional-roots.json').read_text())
p=Path('field-fast.fout')
fas=np.loadtxt(p,usecols=(0,1,16,17,18,43)) 
fast={int(t[0]):t[1:].tolist() for t in fas}
out={}
for key,val in solutions.items():
    out[key]={}
    neighbors=geom[key]['neighbors']
    nn=SkyCoord([p['coordinates'][0] for p in neighbors],[p['coordinates'][1] for p in neighbors],unit='deg')
    AA=np.array([p['id'] for p in neighbors])
    source=val['source']
    for rr in val['comparisons']:
        for f,m in rr['fits'].items():
            FG=next(o for o in val['foregrounds'] if o['id']==int(f));mout=[]
            zl=FG['z']['z_a'];zs={"target702":8.852754,"target10032":9.003221}[key]
            coeff=(c*c/(4*G)*C.angular_diameter_distance(zl)*C.angular_diameter_distance(zs)/C.angular_diameter_distance_z1z2(zl,zs)*(u.arcsec.to(u.rad)**2)).to_value(u.Msun)
            for mm in m['best_conditional_models']:
                mout.append(dict(log_M_E=float(np.log10(coeff*mm['theta_E']**2)),theta_E=mm['theta_E'],roots=[]))
                for r in mm['roots']:
                    if not r['extra_root']:continue
                    coord=SkyCoord(*r['coordinates'],unit='deg');near=coord.separation(nn).arcsec
                    ix=np.argmin(near)
                    mout[-1]['roots'].append(dict(coords=r['coordinates'],nearest_id=int(AA[ix]),nearest_arcsec=float(near[ix]),ratio=r['ratio_to_fit_A']))
            out[key][f"{rr['id']}/{f}"]=dict(stellar_model_keys=['z','log_mass','lower68','upper68','chi2'],FAST_foreground=fast[int(f)],photoz_foreground=zl,models=mout)
    for band in ('F150W','F277W','F356W','F444W'):
        p=next(Path(key).glob('*'+band+'_drz_sci.fits')); wr=WCS(fits.getheader(p)); a=fits.getdata(p).astype(float)
        Y,X=np.indices(a.shape)
        xgal,ygal=wr.world_to_pixel_values(nn.ra.deg,nn.dec.deg)
        ww=np.linalg.norm(wr.pixel_scale_matrix[:,0])*3600
        n=np.arange(-28,29)*ww
        b=np.hypot(n[:,None],n[None,:])
        ap=b<=.25;ann=(b>.50)&(b<.72)
        kernel=ap.astype(float)-ann*ap.sum()/ann.sum()
        valid=np.isfinite(a)&(a!=0)
        sig=fftconvolve(np.where(valid,a,0),kernel,mode='same')
        bad=fftconvolve(~valid,ap|ann,mode='same')>.01
        sky=~(np.any(np.hypot(X[None]-xgal[:,None,None],Y[None]-ygal[:,None,None])*ww<.64,axis=0)|bad)&(X>=24)&(Y>=24)&(X<a.shape[1]-24)&(Y<a.shape[0]-24)
        xt,yt=np.rint(wr.world_to_pixel_values(*source['coordinates'])).astype(int)
        for vv in out[key].values():
            for m in vv['models']:
                for r in m['roots']:
                    x,y=np.rint(wr.world_to_pixel_values(*r['coords'])).astype(int)
                    row=r.setdefault('apertures',{})
                    if not(24<=x<a.shape[1]-24 and 24<=y<a.shape[0]-24) or bad[y,x]:continue
                    sam=sig[sky&(np.hypot(X-x,Y-y)*ww<2.0)]
                    if sam.size<200:continue
                    med=np.median(sam); sigma=1.4826*np.median(abs(sam-med)); obs=(sig[y,x]-med)/sigma
                    nominal=r['ratio']*(sig[yt,xt]-med)/sigma
                    row[band]=dict(data_MAD=obs,model_MAD=nominal,n_overlapping=sam.size)
Path('bright-root-check.json').write_text(json.dumps(out,indent=2,default=float)+'\n')
for k,v in out.items():
 for id,j in v.items():
    m=j['models']; masses=np.array([o['log_M_E'] for o in m]);nn=len(m)
    q=[s for o in m for s in o['roots'] if s['ratio']>=.5]
    print(k,id, 'logstellar',j['FAST_foreground'][1], 'logEinstein',np.round([min(masses),max(masses)],2),'bright',len(q),'of',nn)
    for band in ('F150W','F444W'):
        z=[s['apertures'][band] for s in q if band in s['apertures']];z5=[o for o in z if o['model_MAD']>=5]
        print(band,len(z),len(z5),sum(o['data_MAD']>=5 for o in z5),[round(o['data_MAD'],1) for o in z5])
