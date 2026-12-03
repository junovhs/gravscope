"""Descriptive B/C flux outside source-fit masks under the archived null photometry."""
import json
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve
from astropy.io import fits
from astropy.wcs import WCS
from model import L,g,points
N=241;x,y=np.meshgrid(np.arange(N),np.arange(N))
w=WCS(fits.getheader('inputs/F356W.fits')).celestial
x,y=[r.arcsec for r in L.spherical_offsets_to(w.pixel_to_world(x,y))]
v=json.loads(Path('results/joint/all_two.json').read_text())['models']['projection_freeC']['params']
result={}
for b in ('F277W','F356W','F444W'):
 k=fits.getdata('inputs/'+b+'_psf.fits')
 result[b]={}
 for i,radii in [(1,[.37,.59]),(2,[.32,.43])]:
  t=fftconvolve(g(x,y,*v[5*i:5*i+5]),k,mode='same').clip(0,None)
  rr=np.hypot(x-points[i,0],y-points[i,1])
  result[b]['BC'[i-1]]={str(a):float(t[rr>a].sum()/t.sum()) for a in radii}
print(json.dumps(result,indent=2))
