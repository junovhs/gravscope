"""Native per-band SCI/RMS neighborhood views; this is not a lens detector."""
import argparse,gzip,json,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
p=argparse.ArgumentParser()
p.add_argument('inputs',type=Path);p.add_argument('out',type=Path)
p.add_argument('ids',type=int,nargs='+')
a=p.parse_args()
P=a.inputs;O=a.out
bands=('F115W','F150W','F200W','F277W','F356W','F444W')
def path(b,t):return next(P.glob(f'beacon_2325-1216*_{b}_drz_{t}.fits'),None)
W=WCS(fits.getheader(path('F150W','sci'))).celestial
C=fits.getdata(next(P.glob('*master.fits')),1)
T=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    zi={int(r['id']):[float(r[k]) for k in ('z_a','l68','u68')] for r in T}
index={int(v):i for i,v in enumerate(C['id'])}
def finite(v):
    v=float(v)
    return v if np.isfinite(v) else None
px,py=np.asarray(C['X'],float)-1,np.asarray(C['Y'],float)-1
ra,de=W.pixel_to_world_values(px,py)
pos=np.c_[px,py]; vv=np.where(np.isfinite(pos).all(1))[0]
tree=cKDTree(pos[vv])
r=np.arange(-112,113);xx,yy=np.meshgrid(r,r);rr=np.hypot(xx,yy)
rec={};raw={}
def catobj(i):
    j=int(C['id'][i]); row=C[i]
    return {'id':j,'icrs_deg':[finite(ra[i]),finite(de[i])],
            'xy_0based':[finite(px[i]),finite(py[i])],
            'zphot_EAZY_z_a_l68_u68':[finite(x) for x in zi[j]] if j in zi else None,
            'mag_auto':finite(row['MAG_AUTO']),'class_star':finite(row['class_star']),
            'catalog_fluxes':{b:[finite(row[k+'_JWST_NIRCAM_MULTIPLE_'+b]) for k in ('f','e')] for b in bands}}
water=Image.new('RGB',(len(bands)*154,len(a.ids)*177),'#181b20');draw=ImageDraw.Draw(water)
for c,b in enumerate(bands):
    f=fits.open(path(b,'sci'),memmap=True); h=f[0];w=WCS(h.header).celestial
    rm=path(b,'rms')
    m=fits.open(rm,memmap=True)[0] if rm else None
    for j,id in enumerate(a.ids):
        i=index[id];x,y=map(lambda z:int(np.rint(z)),w.world_to_pixel_values(ra[i],de[i]))
        a0=np.zeros((225,225),dtype='f4')
        r0=np.full(a0.shape,np.nan,dtype='f4')
        ys,xs=np.array(range(y-112,y+113)),np.array(range(x-112,x+113))
        vy=(ys>=0)&(ys<h.data.shape[0]); vx=(xs>=0)&(xs<h.data.shape[1])
        a0[np.ix_(vy,vx)]=h.data[np.ix_(ys[vy],xs[vx])]
        if m is not None:r0[np.ix_(vy,vx)]=m.data[np.ix_(ys[vy],xs[vx])]
        valid=np.isfinite(a0)&(a0!=0)&(np.isfinite(r0)&(r0>0) if m is not None else True)
        core=rec.setdefault(str(id),{'center':catobj(i),
            'neighbors':[catobj(k) for k in vv[tree.query_ball_point([px[i],py[i]],112)] if k!=i],'bands':{}})
        core['bands'][b]={'cutout_xy_center':[x,y],'fraction_valid':float(valid.mean()),
                          'positive_rms_used':m is not None,'science_file':path(b,'sci').name,
                          'rms_file':rm.name if rm else None}
        if not valid.any():continue
        vals=a0[valid&(rr>75)&(rr<108)]
        if len(vals)<200:vals=a0[valid]
        med=np.median(vals);sig=max(1e-10,np.median(np.abs(vals-med))*1.4826)
        gr=np.arcsinh(np.maximum((a0-med)/sig,0)/2)/np.arcsinh(32/2)
        gr[~valid]=0
        ii=Image.fromarray(np.uint8(np.clip(gr[::-1],0,1)*255)).resize((150,150),Image.Resampling.LANCZOS)
        water.paste(ii,(c*154,j*177))
        draw.text((c*154+2,j*177+151),f'{id} {b} {valid.mean():.0%}',fill='white')
        raw[f'{id}_{b}_sci']=a0;raw[f'{id}_{b}_valid']=valid
        if m is not None:raw[f'{id}_{b}_rms']=r0
    f.close()
with gzip.open(O/'focused-receipt.json.gz','wt') as f:json.dump(rec,f,indent=2,allow_nan=False)
np.savez_compressed(P/'focused-native.npz',**raw)
water.save(O/'focused-bands.jpg',quality=92)

