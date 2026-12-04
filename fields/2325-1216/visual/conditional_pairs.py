"""Conditional pair geometry and descriptive local compact photometry, not a strong-lens fit."""
import argparse,gzip,json
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
from scipy.ndimage import shift
from scipy.stats import median_abs_deviation
from highz_pair_test import flux,test_geometry
p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);p.add_argument('out',type=Path)
a=p.parse_args();P=a.inputs;O=a.out
C=fits.getdata(next(P.glob('*master.fits')),1)
T=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
z={int(r['id']):[float(r[k]) for k in ('z_a','l68','u68')] for r in T}
idx={int(q):i for i,q in enumerate(C['id'])}
band_opts=('F150W','F277W','F356W')
B=('F115W','F150W','F200W','F277W','F356W','F444W')
def path(b,t='sci'):return next(P.glob(f'beacon_2325-1216*_{b}_drz_{t}.fits'))
W=WCS(fits.getheader(path('F150W'))).celestial
direct_x,direct_y=W.world_to_pixel_values(C['ra'],C['dec'])
offset={
  'median_raw_minus_0based_xy':[float(np.nanmedian(direct_x-(C['X']-1))),float(np.nanmedian(direct_y-(C['Y']-1)))],
  'median_abs_offset_pixels':float(np.nanmedian(np.hypot(direct_x-(C['X']-1),direct_y-(C['Y']-1))))}
manifest=json.loads((P/'psf/psf-stars.json').read_text())
Psf={}
Y,X=np.mgrid[-24:25,-24:25];R=np.hypot(X,Y)
apod=np.clip((24-R)/5,0,1)
for band in band_opts:
    Psf[band]={k:fits.getdata(P/'psf'/f'{band}_psf{s}.fits') for k,s in [('median',''),('even','_split0'),('odd','_split1')]}
    retained=[]
    with fits.open(path(band),memmap=True) as f:
        D=f[0].data; w=WCS(f[0].header).celestial
        for row in manifest[band]['stars']:
            if row['core_ratio']>=.88:continue
            x,y=map(float,w.world_to_pixel_values(row['ra'],row['dec']))
            cx,cy=round(x),round(y)
            v=D[cy-24:cy+25,cx-24:cx+25].astype(float)
            v-=np.median(v[(R>18)&(R<23)])
            wt=np.maximum(v*(R<5),0); total=wt.sum()
            if total<=0:continue
            v=shift(v,(-np.sum(Y*wt)/total,-np.sum(X*wt)/total),order=3,mode='constant')
            norm=v[R<7].sum()
            if norm<=0:continue
            retained.append((row['id'],v/norm))
    if len(retained)>=5:
        ps=np.maximum(np.median([q[1] for q in retained],axis=0),0)*apod
        ps=ps/ps.sum();Psf[band]['broad_subset']=ps
        fits.writeto(P/'psf'/f'{band}_psf_broad_subset.fits',ps.astype(np.float32),overwrite=True)
    manifest[band]['broad_subset_ids']=[q[0] for q in retained]
    manifest[band]['concentrations_r3_over_r7']={k:float(q[R<3].sum()/q[R<7].sum()) for k,q in Psf[band].items()}
# Geometry is conditioned on named peaks, including two alternatives for the extended 53116 arc.
configs=[(53116,52212,53760),(53116,52212,49616),(34630,30344,29523),(34630,31051,30344),
         (37703,37213,37411),(17444,17138,16145),(30345,29983,29188),(55612,52055,52296)]
res={}
for ctr,ja,jb in configs:
    ids=[ja,jb,ctr]
    tab=C[[idx[i] for i in ids]]
    r,d=W.pixel_to_world_values(tab['X'].astype(float)-1,tab['Y'].astype(float)-1)
    sky=SkyCoord(r,d,unit='deg'); g=test_geometry(r,d)
    dz=[z.get(i) for i in ids]
    cr={}
    for b in B:
        f=np.asarray(tab['f_JWST_NIRCAM_MULTIPLE_'+b][:2],float)
        e=np.asarray(tab['e_JWST_NIRCAM_MULTIPLE_'+b][:2],float)
        cr[b]={'flux':f.tolist(),'err':e.tolist(),'compact_ratio_catalog_B_over_A':float(f[1]/f[0]) if f[0]>0 and f[1]>0 else None}
    rr0={'id_A_B_L':ids,'positions_icrs_deg':np.c_[r,d].tolist(),'position_separation_arcsec':float(sky[0].separation(sky[1]).arcsec),'nominal_eazy_z_a_l68_u68':dz,'geometry':g,'catalog_fluxes':cr,'native_compact_fits':{}}
    if ctr in {53116,34630,55612}:
        for band in band_opts:
            for mode,K in Psf[band].items():
                for size,broad in [(9,0),(12,.9),(15,1.7)]:
                    q=flux(C,tab['MAG_AUTO'],r,d,K,path(band),size,broad)
                    if q is None:continue
                    f,cov,*_=q; rr0['native_compact_fits'][f'{band}.{mode}.{size}.{broad}']={
                      'B_over_A':float(f[1]/f[0]) if f[0]>0 else None,'amplitudes':f.tolist(),'diag_covariance_sqrt':np.sqrt(np.diag(cov)).tolist()}
    res[f'{ctr}:{ja}:{jb}']=rr0
    print(ids,'z_a',[v[0] if v else None for v in dz],'radii',np.round(g['distances_arcsec'],3),'opp',g['n_opposite_parity'],'B/A predicted',np.round([m['model_B_over_A_point'] for m in g['best_conditional_models']],3),'roots',[len(m['roots']) for m in g['best_conditional_models']], flush=True)
def clean(d):
    if isinstance(d,dict):return {k:clean(v) for k,v in d.items()}
    if isinstance(d,(tuple,list)):return [clean(x) for x in d]
    if isinstance(d,(np.integer,)):return int(d)
    if isinstance(d,(float,np.floating)) and not np.isfinite(d):return None
    return d
with gzip.open(O/'conditional-pairs.json.gz','wt') as f:json.dump(clean({'wcs_catalog_offset':offset,'tests':res}),f,indent=2,allow_nan=False)
(O/'psf-stars.json').write_text(json.dumps(manifest,indent=2)+'\n')

