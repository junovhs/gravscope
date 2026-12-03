"""Archived red-arc v2 on real selected foregrounds, with paired localized recovery.

Fixed catalog (no source re-detection/deblending). Validation thresholds frozen in
development before the validation field is opened. Raw injections and calibration
vary by foreground; count independent foregrounds, not independent trial pixels.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve

from injection_pilot import R,back,sectors,core,rings,arcs

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'/'independent-arc-pilot'))
from gravscope_arc_pilot_v2 import newscore,P
from gravscope_arc_pilot import X as BX, Y as BY

NAMES=('legacy_full_frozen_catalog','ellipse_veto_average','ellipse_veto_coherent')
RR=(.55,.85,1.25)
PEAKS=(5.,12.,25.)
REVIEW_FRAC=.05
BANDS=('F150W','F356W')
SQ=(slice(15,143),slice(15,143))


def mad(a):
    return max(1e-10,1.4826*np.median(np.abs(a-np.median(a))))


def legacy(s,l):
    # Exact pixel score of src/scan.py. Return the two highest candidate sectors
    # that enter its maximum, for localization only.
    a,b=gaussian_filter(s,1.9),gaussian_filter(l,.8)
    alpha=np.clip(a[core].sum()/max(b[core].sum(),1e-10),.025,5.)
    v=a-alpha*b
    bg=v[back];m=np.median(bg)
    sig=max(1e-9,1.4826*np.median(np.abs(bg-m)))
    best=(-np.inf,np.zeros_like(core))
    for ann in rings:
        q=v[ann];e=np.maximum((q-max(np.median(q),m))/sig,0)
        which=sectors[ann]
        t=np.bincount(which,weights=np.clip(e-1.7,0,10),minlength=16)/np.bincount(which,minlength=16).clip(1)
        t=t+np.roll(t,1);opp=np.minimum(t,np.roll(t,8));k=int(np.argmax(opp))
        kk=int(np.argmax(t))
        val=opp[k]+.3*t[kk]
        use=[k,(k-1)%16,(k+8)%16,(k+7)%16,kk,(kk-1)%16]
        if val>best[0]:
            best=(float(val),ann&np.isin(sectors,use))
    return best


def bin2(s):
    return s[SQ].reshape(64,2,64,2).mean(axis=(1,3))


def dist_hit(mask,truth,atol_px):
    from scipy.ndimage import distance_transform_edt
    return bool(np.any(mask&(distance_transform_edt(~truth)<=atol_px)))


def field_samples(field,psfs,ranks,n,seed,inject):
    c=fits.getdata(next(field.glob('*master.fits')),1)
    ix={int(j):i for i,j in enumerate(c['id'])}
    f=[fits.open(next(field.glob('*'+b+'_drz_sci.fits')),memmap=True) for b in BANDS]
    a=[q[0].data for q in f]; w=[WCS(q[0].header).celestial for q in f]
    ww=[W.world_to_pixel_values(c['ra'][:50],c['dec'][:50]) for W in w]
    assert a[0].shape==a[1].shape and np.nanmax(np.hypot(ww[0][0]-ww[1][0],ww[0][1]-ww[1][1]))<.1
    p=[]
    for band in BANDS:
        K=fits.getdata(psfs/(band+'_psf.fits')).astype(float)
        assert K.sum()>0 and np.isfinite(K).all()
        p.append(K/K.sum())
    AR=np.array([BW for BW in (BX,BY)])
    ann=np.linalg.norm(AR,axis=0)>28.
    rng=np.random.default_rng(seed)
    cat=list(csv.DictReader(ranks.open()))
    out=[]
    for k in rng.permutation(len(cat)):
        g=cat[k];i=int(g['id']);x,y=[int(g[c]) for c in ('x','y')]
        d=np.asarray([im[y-79:y+80,x-79:x+80] for im in a],float)
        if d.shape!=(2,159,159) or np.mean(np.any(~np.isfinite(d[:,SQ[0],SQ[1]])|(d[:,SQ[0],SQ[1]]==0),axis=0))>.02:continue
        d=np.nan_to_num(d)
        norm=[mad(bin2(fftconvolve(d[j],p[1-j],mode='same'))[ann]) for j in (0,1)]
        def process(D):
            l,lp=legacy(*D)
            fixed=4.25*float(g['arcobj'])+4.*float(g['pair'])
            C=[bin2(fftconvolve(D[j],p[1-j],mode='same'))/norm[j] for j in (0,1)]
            val,idx=newscore(*C)
            return [l*.7+fixed,float(val[2]),float(val[5])],lp,idx[[2,5]]
        if abs(process(d)[0][0]-float(g['score']))>1e-7:
            raise RuntimeError(('legacy baseline changed',i,process(d)[0][0],g['score']))
        row={'id':i,'ra':float(c[ix[i]]['ra']),'dec':float(c[ix[i]]['dec']),'native_pixel':[x,y],
             'null':process(d)[0],'injections':[]}
        if inject:
            sig=mad(d[1][back])
            for radius in RR:
                tracer,par=arcs(radius,rng)
                s,l=[fftconvolve(tracer,k,mode='same') for k in p]
                render=bin2(fftconvolve(l,p[0],mode='same'))
                match=P@render.ravel()
                for weight in (.04,1.7):
                    for peak in PEAKS:
                        F=peak*sig/l.max()
                        val,loc,idx=process(d+F*np.array((s*weight,l)))
                        truth=(l>=.5*l.max())
                        near=[dist_hit(loc,truth,6)]
                        for j in idx:
                            profile=P[j].reshape(64,64)
                            # Require both the highest-ranked template near a true
                            # ridge and at least half the best achievable overlap.
                            near.append(bool(match[j]>=.5*match.max() and
                                dist_hit(profile>=.65*profile.max(),render>=.5*render.max(),3)))
                        row['injections'].append(dict(theta=radius,F150W_over_F356W=weight,peak_F356W_over_MAD=peak,
                            physical_draw=par,scores=val,localized=near,templates=[int(j) for j in idx]))
        out.append(row)
        if len(out)==n:break
    for z in f:z.close()
    if len(out)!=n:raise RuntimeError(('insufficient valid backgrounds',len(out),n))
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase',choices=['calibrate','validate'])
    ap.add_argument('field',type=Path);ap.add_argument('psfs',type=Path)
    ap.add_argument('out',type=Path);ap.add_argument('--n',type=int,default=72)
    o=ap.parse_args()
    is_test=o.phase=='validate'
    o.out.mkdir(exist_ok=True,parents=True)
    if is_test:
        receipt=json.loads((o.out/'freeze.json').read_text())
        assert o.field.name!=receipt['development']
        cut=receipt['thresholds']
    data=field_samples(o.field,o.psfs,o.field/'ranking.csv',o.n,59141 if is_test else 41277,is_test)
    base=np.asarray([r['null'] for r in data])
    if not is_test:
        cut=np.quantile(base,1-REVIEW_FRAC,axis=0).tolist()
        (o.out/'freeze.json').write_text(json.dumps({'development':o.field.name,'thresholds':cut,
            'sample_n':o.n,'nominal_dev_review_fraction':REVIEW_FRAC,'score_names':NAMES,
            'validation_seed':59141,'validation_field':'beacon_0227-5319','validation_bins':[RR,PEAKS]},indent=2)+'\n')
    else:
        table={}
        for i,method in enumerate(NAMES):
            null=base[:,i]>cut[i]
            groups=[]
            for color in (.04,1.7):
                for radius in RR:
                    for peak in PEAKS:
                        trials=[(bool(null[j]),t['scores'][i]>cut[i],t['localized'][i]) for j,d in enumerate(data) for t in d['injections']
                                if (t['F150W_over_F356W'],t['theta'],t['peak_F356W_over_MAD'])==(color,radius,peak)]
                        groups.append(dict(color=color,theta=radius,peak=peak,n=len(trials),alerts=sum(a for _,a,_ in trials),
                                    incremental=sum(a and not n for n,a,_ in trials),
                                    localized_incremental=sum(a and hit and not n for n,a,hit in trials)))
            table[method]=dict(null_alerts=int(null.sum()),n=len(null),threshold=cut[i],bins=groups)
        (o.out/'validation-summary.json').write_text(json.dumps(table,indent=2)+'\n')
    (o.out/(o.phase+'-samples.json')).write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':
    main()
