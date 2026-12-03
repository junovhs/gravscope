"""Small lossless science-data FITS slices with updated celestial WCS."""
import argparse
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.nddata import Cutout2D
from astropy.coordinates import SkyCoord

def cutouts(field,output,center,size):
    output.mkdir(exist_ok=True,parents=True)
    for p in sorted(field.glob('*drz_sci.fits')):
        band=p.name.split('_')[-3]
        with fits.open(p,memmap=True) as f:
            a=f[0] if f[0].data is not None else f[1]
            w=WCS(a.header).celestial
            c=Cutout2D(a.data,center,(size,size),wcs=w,mode='strict')
            h=a.header.copy()
            h.update(c.wcs.to_header())
            # Ancillary archive metadata kept; original filename anchors the parent image.
            h['ORIGFILE']=p.name
            h.add_history('Native science pixels; cutout WCS updated, no resampling')
            fits.writeto(output/(band+'.fits'),c.data,h,overwrite=True,checksum=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('field',type=Path);a.add_argument('output',type=Path)
    a.add_argument('ra',type=float);a.add_argument('dec',type=float);a.add_argument('--size',type=int,default=241)
    o=a.parse_args();cutouts(o.field,o.output,SkyCoord(o.ra,o.dec,unit='deg'),o.size)
