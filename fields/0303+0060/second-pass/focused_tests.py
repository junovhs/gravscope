"""Conditional astrometry and fixed-position, empirical-PSF color check of survivors."""
import argparse,json,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from highz_pair_test import test_geometry,flux
from second_pass import BANDS,COL

GEOM=[(10620,10760,10764),(10046,10067,10153),(10046,10067,10172),
      (1695,1830,1924),(1695,1830,1843),(8989,9011,9091),(8989,9011,9076),(8989,9091,9076),
      (1076,1218,1330),(2327,2553,2577),(2327,2553,2579),(2510,2553,2577)]
PHOT=[(10764,10760),(10067,10153),(1830,1924),(9011,9091),(2553,2577),(1218,1330)]
def clean(x):
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple,np.ndarray)):return [clean(v) for v in x]
 if isinstance(x,np.integer):return int(x)
 if isinstance(x,(np.floating,float)):return float(x) if np.isfinite(x) else None
 return x
def main():
 warnings.filterwarnings('ignore')
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('field','psf','out'):p.add_argument(k,type=Path)
 o=p.parse_args();c=fits.getdata(next(o.field.glob('*master.fits')),1)
 ix={int(a):j for j,a in enumerate(c['id'])}; sky=SkyCoord(c['ra'].astype(float),c['dec'].astype(float),unit='deg')
 cat=lambda i:c[ix[i]]
 out={}
 for h,a,b in GEOM:
    ids=[a,b,h];ss=c[[ix[i] for i in ids]]
    g=test_geometry(ss['ra'].astype(float),ss['dec'].astype(float))
    out[f'{h}:{a}/{b}']=g
    print(h,a,b,g['n_opposite_parity'],g['min_misalignment'],g['distances_arcsec'],flush=True)
 photo={}; arrays={}; art={}
 for u,v in PHOT:
    a,b=ix[u],ix[v];sep1=sky.separation(sky[a]).arcsec;sep2=sky.separation(sky[b]).arcsec
    nn=[k for k in np.flatnonzero(((sep1<1.1)|(sep2<1.1))&(c['MAG_AUTO']<28.2)) if k!=a and k!=b]
    cc=c[[a,b,*nn]];q={}
    for band in BANDS:
      file=next(o.field.glob('*'+band+'_drz_sci.fits'));q[band]={}
      with fits.open(file,memmap=True) as h:
       w=WCS(h[0].header).celestial
       px,py=w.world_to_pixel(sky[[a,b]])
       for k,oid in enumerate((u,v)):
        x,y=round(float(px[k])),round(float(py[k]))
        cut=np.array(h[0].data[y-8:y+9,x-8:x+9],float)
        Y,X=np.mgrid[-8:9,-8:9];r=np.hypot(X,Y)
        bg=np.median(cut[(r>=6)&(r<=8)])
        po=np.maximum(cut-bg,0)
        K=fits.getdata(o.psf/(band+'_psf.fits'))
        R=np.hypot(*np.mgrid[-24:25,-24:25])
        art[f'{oid}:{band}']=dict(nonzero5=float(np.mean((cut[r<=5]!=0)&np.isfinite(cut[r<=5]))),
            peak_over_4px=float(po[r<=2].max()/max(po[r<=4].sum(),1e-20)),
             empirical_PSF_peakOver4px=float(K.max()/K[R<=4].sum()))
      for p in ('','_split0','_split1'):
       k=fits.getdata(o.psf/(band+'_psf'+p+'.fits'))
       for r,bw in ((8,0),(12,0),(12,.9)):
        val=flux(c,cc['MAG_AUTO'],cc['ra'].astype(float),cc['dec'].astype(float),k,file,r,bw)
        if val is None:continue
        F,V,D,M,mask,centers=val
        tag=f'{p or "median"}:{r}:{bw}'
        q[band][tag]={'flux':F.tolist(),'block_se':np.sqrt(V.diagonal()).tolist(),
                       'ratio_B_A':float(F[1]/F[0]) if abs(F[0])>1e-10 else None}
        if p=='' and r==12 and bw==0:
         for n,A in [('data',D),('model',M),('mask',mask),('centers',centers)]:arrays[f'{u}_{v}_{band}_{n}']=A
    photo[f'{u}/{v}']=q
 (o.out/'focused-geometry.json').write_text(json.dumps(clean(out),indent=2,allow_nan=False)+'\n')
 (o.out/'focused-psf-phot.json').write_text(json.dumps(clean(dict(photometry=photo,artifact_checks=art)),indent=2,allow_nan=False)+'\n')
 np.savez_compressed(o.out/'focused-model-arrays.npz',**arrays)
if __name__=='__main__':main()
