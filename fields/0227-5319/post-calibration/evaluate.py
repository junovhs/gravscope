"""Post-calibration positional diagnostics and local flux checks; not a full lens fit."""
from pathlib import Path
import json,warnings
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
import numpy as np
from highz_pair_test import test_geometry,flux
warnings.filterwarnings('ignore')
P=Path('../beacon_0227-5319'); S=Path('../psf0227')
T=fits.getdata(next(P.glob('*master.fits'))); Z=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
ii={int(k):i for i,k in enumerate(T['id'])}; zi={int(k):i for i,k in enumerate(Z['id'])}
C=SkyCoord(T['ra'],T['dec'],unit='deg')
bands=('F090W','F115W','F150W','F277W','F356W','F444W')
cases=[(17485,17754,17657),(17492,17754,17657),(13675,13830,13863),
       (5,1200,1396),(5,1200,1261),(16913,16860,16861),(18599,16860,16861),
       (18390,17480,18600),(15627,15603,15504),(15627,15603,15716),
       (13883,14029,14064),(8925,9563,9517),(17453,17717,17574)]
targets=[1200,15603,16860,17480]
neighbor_keys=set([q for case in cases for q in case])
def cat(k):
    r=T[ii[k]]; q=Z[zi[k]]
    return {'id':k,'ra':float(r['ra']),'dec':float(r['dec']),'mag':float(r['MAG_AUTO']),
        'z':{n:float(q[n]) for n in ('z_spec','z_a','l68','u68','odds')},
        'phot':{b:[float(r['f_JWST_NIRCAM_MULTIPLE_'+b]),float(r['e_JWST_NIRCAM_MULTIPLE_'+b])] for b in bands},
        'shape':{b:[float(r[x+'_JWST_NIRCAM_MULTIPLE_'+b]) for x in ('a_image','b_image','theta')] for b in bands}}
cats={k:cat(k) for k in sorted(neighbor_keys)}
d={}
for h,a,b in cases:
    c1,c2,l=C[[ii[a],ii[b],ii[h]]]; s=l.spherical_offsets_to(c1);e=l.spherical_offsets_to(c2)
    qa,qb=[np.array([q.arcsec for q in z]) for z in [s,e]]
    angle=np.degrees(np.arccos(np.clip((qa@qb)/(np.linalg.norm(qa)*np.linalg.norm(qb)),-1,1)))
    i=[ii[a],ii[b],ii[h]]
    g=test_geometry(T['ra'][i],T['dec'][i])
    if g.get('min_misalignment') is not None and not np.isfinite(g['min_misalignment']):g['min_misalignment']=None
    d[f'{h}/{a}/{b}']={'center_angle_deg':angle,'offset_A':qa.tolist(),'offset_B':qb.tolist(),'geometry':g}
found={}
for a,b in {(a,b) for h,a,b in cases[:3]+[(5,1200,1396),(16913,16860,16861),(18390,17480,18600),(15627,15603,15716)]}:
    p1=ii[a];p2=ii[b]
    d1=C.separation(C[p1]).arcsec;d2=C.separation(C[p2]).arcsec
    ix=np.flatnonzero(((d1<.55)|(d2<.55)) & (C.ra.deg!=0) & (T['MAG_AUTO']<29.0) & np.array([q not in (p1,p2) for q in range(len(T))]))
    rr=T[[p1,p2,*ix]]
    found[f'{a}/{b}']={}
    for band in ('F150W','F356W'):
        f=next(P.glob('*'+band+'_drz_sci.fits'))
        for split in ('','_split0','_split1'):
            q=fits.getdata(S/(band+'_psf'+split+'.fits'))
            for rad,broad in ((10,0),(13,0),(13,.9)):
                v=flux(T,rr['MAG_AUTO'],rr['ra'],rr['dec'],q,f,rad,broad)
                key=f'{band}:{split or "median"}:{rad}:{broad}'
                if v is None:continue
                ff,cov,_,_,_,_=v
                found[f'{a}/{b}'][key]={'flux':ff.tolist(),'se':np.sqrt(cov.diagonal()).tolist(),'b_a':float(ff[1]/ff[0]) if not np.isclose(ff[0],0) else None}
g=dict(photometry=cats,geometry=d,point_template_comparison=found)
Path('post-calibration-triage.json').write_text(json.dumps(g,indent=2,default=float,allow_nan=False)+'\n')
