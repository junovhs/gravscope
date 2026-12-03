"""Independent published-control transfer check for archived red arc v2."""
from pathlib import Path
import argparse
import hashlib
import csv
import json
import sys
import warnings
import numpy as np
from astropy.io import fits
from scipy.signal import fftconvolve

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
p.add_argument('--controls',type=Path,required=True)
p.add_argument('--freeze',type=Path,default=Path(__file__).resolve().parents[1]/'results'/'real-foreground'/'freeze.json')
p.add_argument('--out',type=Path,required=True)
args=p.parse_args()
sys.path.insert(0,str(args.repo/'src'))
from real_foreground_benchmark import bin2,mad,BX,BY,newscore,P

ann=np.hypot(BX,BY)>28
bands=('F150W','F356W')
frozen=json.loads(args.freeze.read_text())
cut=frozen['thresholds'][1:]
ids=[2,5]
rows=[]
summary={'thresholds':cut,'score_names':frozen['score_names'][1:],
        'input_scale_arcsec':.03,'binned_scale_arcsec':.06,
        'benchmark_binned_scale_arcsec':.063,
        'science_extension':1,'rms_extension':2,'input_byte_hashes':{},
        'nominal_centers_xy':{'PEARLS':[151,154],'CEERS':[150,150]},
        'checks':{},'archive':'https://zenodo.org/records/15846915'}
args.out.mkdir(parents=True,exist_ok=True)

def readfile(path,ext):
    summary['input_byte_hashes'][path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    with fits.open(path) as f:
        return f[ext].data.astype(float)

def score(d,k):
    C=np.stack([bin2(fftconvolve(d[j],k[1-j],mode='same')) for j in (0,1)])
    norm=[mad(im[ann]) for im in C]
    C/=np.array(norm)[:,None,None]
    val,ind=newscore(*C)
    pos=[]
    for q in ind[ids]:
        prof=P[q].reshape(64,64)
        x=(prof*BX).sum()/prof.sum()*.06
        y=(prof*BY).sum()/prof.sum()*.06
        yy,xx=np.unravel_index(np.argmax(prof),prof.shape)
        pos.append(dict(centroid_xy_arcsec=[float(x),float(y)],peak_xy_arcsec=[float(BX[yy,xx]*.06),float(BY[yy,xx]*.06)]))
    return val[ids], ind[ids], norm, pos, C

def gauss(sigma):
    x=np.arange(-24.,25.)
    k=np.exp(-.5*(x[:,None]**2+x[None,:]**2)/sigma**2)
    return k/k.sum()

for name,dirname,pattern,x,y in [
 ('PEARLS','PEARLS172239+655143','L2_{}.fits',151,154),
 ('CEERS','CEERS141856+524528','CL2_{}_v2.fits',150,150)]:
    d=args.controls/dirname
    f=[d/pattern.format(b.lower()) for b in bands]
    a=np.stack([readfile(q,1) for q in f])
    e=np.stack([readfile(q,2) for q in f])
    usable=np.all(np.isfinite(a),axis=0)&np.all(np.isfinite(e)&(e>0),axis=0)
    kans={}
    if name=='PEARLS':
        q=[readfile(d/(b+'_psf_norm.fits'),0) for b in bands]
        assert all(np.isfinite(i).all() and i.sum()>0 for i in q)
        kans['supplied_full']=[i/i.sum() for i in q]
        for cutsize in (49,):
            ks=[i[i.shape[0]//2-cutsize//2:i.shape[0]//2+cutsize//2+1,i.shape[1]//2-cutsize//2:i.shape[1]//2+cutsize//2+1] for i in q]
            kans['supplied_49px_crop']=[i/i.sum() for i in ks]
    else:
        for fac in (.8,1.,1.2):
            kans['gaussian_FWHM_multiplier_'+str(fac)]=[gauss(i*fac) for i in (1.0,1.7)]
    records=[]
    for mode,k in kans.items():
        for dy in (-2,0,2):
            for dx in (-2,0,2):
                cx,cy=x+dx,y+dy
                crop=np.s_[cy-79:cy+80,cx-79:cx+80]
                s=a[:,crop[0],crop[1]]
                v=usable[crop]
                assert v.mean()>=.98,(name,v.mean())
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore',category=RuntimeWarning)
                    st,ind,norm,pos,C=score(np.nan_to_num(s),k)
                record=dict(psf_mode=mode,center_xy=[cx,cy],valid_fraction=float(v.mean()),
                            noise_mad=norm,scores=st.tolist(),alert=(st>cut).tolist(),
                            winning_template=ind.tolist(),template_position=pos)
                records.append(record)
                rows.append(dict(control=name,psf_mode=mode,center_x=cx,center_y=cy,average=st[0],coherent=st[1],
                                 average_alert=st[0]>cut[0],coherent_alert=st[1]>cut[1]))
                if dx==0 and dy==0 and mode in ('supplied_full','gaussian_FWHM_multiplier_1.0'):
                    np.savez_compressed(args.out/(name+'_nominal_arrays.npz'),image=C,avg=P[ind[0]].reshape(64,64),coh=P[ind[1]].reshape(64,64))
    summary['checks'][name]=records
(args.out/'published-controls-v2.json').write_text(json.dumps(summary,indent=2)+'\n')
with (args.out/'published-controls-v2.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for c in ('PEARLS','CEERS'):
    for mode in sorted(set(r['psf_mode'] for r in rows if r['control']==c)):
        q=[r for r in rows if r['control']==c and r['psf_mode']==mode]
        print(c,mode,'alerts',[int(sum(r[k] for r in q)) for k in ('average_alert','coherent_alert')],
              'range',[np.round([min(r[k] for r in q), max(r[k] for r in q)],3).tolist() for k in ('average','coherent')],
              'nominal',np.round([q[4][k] for k in ('average','coherent')],3).tolist())
