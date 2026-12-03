"""Catalog + PSF-convolved local check of the two red features near BEACON 17606."""
from pathlib import Path
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
from scipy.ndimage import shift
from scipy.signal import fftconvolve
import numpy as np
import argparse,json

def patch(d,k,x,y,s):
    u,v=round(x),round(y)
    a=np.array(d[v-s:v+s+1,u-s:u+s+1],float)
    h=k.shape[0]//2;l=k.shape[1]//2
    k=shift(k,(y-v,x-u),order=3)
    b=k[h-s:h+s+1,l-s:l+s+1]
    return a,b

def run(field,psf,ids):
    c=fits.getdata(next(field.glob('*master.fits')),1)
    t=Table.read(next(field.glob('*zout')),format='ascii.commented_header')
    bands=['F090W','F115W','F150W','F277W','F356W','F444W']
    size=13; y,x=np.mgrid[-size:size+1,-size:size+1]
    vy,vx=np.indices((49,49))-24
    mask=x*x+y*y<=size*size
    sky=np.stack([np.ones_like(x),x/size,y/size,x*x/size**2,x*y/size**2,y*y/size**2],axis=-1)[mask]
    result={}
    nn=[c[c['id']==i][0] for i in ids]
    for i,r in zip(ids,nn):
        j=t[t['id']==i][0]
        result[i]={'ra_dec':list(map(float,(r['ra'],r['dec']))),
                   'photoz':{k:float(j[k]) for k in ('z_a','l68','u68','chi_a','odds')},'bands':{}}
    for b in bands:
        img=fits.open(next(field.glob('*'+b+'_drz_sci.fits')),memmap=True)[0]
        k=fits.getdata(psf/(b+'_psf.fits')).astype(float)
        k/=k.sum();w=WCS(img.header).celestial
        xx,yy=w.world_to_pixel_values([r['ra'] for r in nn],[r['dec'] for r in nn])
        for n,i in enumerate(ids):
            r=nn[n]; rf='JWST_NIRCAM_MULTIPLE_'+b
            f=float(r['flux_aper_0_'+rf]); df=float(r['fluxerr_aper_0_'+rf])
            result[i]['bands'][b]={'aper_flux':f,'aper_error':df}
            if n<2:continue
            ux,uy=xx[n]-xx[0],yy[n]-yy[0]; theta=np.arctan2(uy,ux)
            long=vx*np.sin(theta)-vy*np.cos(theta); short=vx*np.cos(theta)+vy*np.sin(theta)
            a,base=patch(img.data,k,xx[n],yy[n],size)
            models={}
            for label,temp in [('point',k)]+[
                (f'{name}_{s}',fftconvolve(k,profile/profile.sum(),mode='same')) 
                for name,lo,sh in [('tangent',long,short),('radial',short,long)]
                for s in (1.6,2.6,3.6) 
                for profile in [np.exp(-.5*(lo/s)**2-.5*(sh/.6)**2)]]:
                a,z=patch(img.data,temp,xx[n],yy[n],size)
                D=np.column_stack((sky,z[mask])); v=a[mask]
                h=np.linalg.pinv(D)
                co=h@v; res=v-D@co
                e=[]
                blocks=((x+size)//4+100*((y+size)//4))[mask]
                for block in np.unique(blocks):
                    u=blocks==block; e.append(np.sum(h[-1,u]*res[u]))
                models[label]={'flux_native':float(co[-1]),'block_error':float(np.linalg.norm(e)),
                               'SSE':float(np.dot(res,res))}
            result[i]['bands'][b]['templates']=models
    return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('field',type=Path);a.add_argument('psfs',type=Path)
    a.add_argument('out',type=Path);o=a.parse_args()
    o.out.write_text(json.dumps(run(o.field,o.psfs,[17606,17022,18230,18234]),indent=2))
