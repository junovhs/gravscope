"""Separate F150W image review, never added to the blinded three-band scoring protocol."""
import json,math,os,warnings
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from astropy.coordinates import SkyCoord
import astropy.units as u
from helpers_only import count,sha
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
warnings.filterwarnings('ignore',category=FITSFixedWarning)
base='https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/clu/'
out={'products':{},'centers':{}}
imgs=[]
for key in ('sci','rms'):
 f=Path(f'canucs-f150w-{key}.fits'); p=next(Path().glob(f'*f150w*v1_{key}.fits.gz'))
 z=fits.open(f,memmap=True);h=next(q for q in z if q.header.get('NAXIS')==2); w=WCS(h.header).celestial
 imgs.append((z,h.data,w))
 out['products'][key]={'url':base+p.name,'sha256':sha(p),'compressed_bytes':p.stat().st_size,'native_bunit':h.header.get('BUNIT'),'grid_arcsec':(np.linalg.norm(w.pixel_scale_matrix,axis=0)*3600).tolist()}
long=next(Path('orig').glob('*f444w*.fits'))
z=fits.open(long,memmap=True);s=z['SCI'];g=z['WHT'];w=WCS(s.header).celestial
bands=[('F150W',(imgs[0][1],imgs[1][1],imgs[0][2],imgs[1][2])),('F444W',(s.data,g.data,w,w))]
cat=json.loads(Path('catalog-context.json').read_text())['summary']; ci={q['file']:q['full_mast_matches'] for q in cat if 'anchor' in q['file']}
man=json.loads(Path('frozen-inputs.json').read_text())['inputs']; anchors=[x for x in man if 'anchor' in x['filename']]
f,axs=plt.subplots(2,3,figsize=(9,6.4),layout='constrained')
for j,x in enumerate(anchors):
 X,Y=x['RA'],x['DEC']; name=x['group'];desc={}
 sky=WCS(naxis=2);sky.wcs.crpix=[112.5,112.5];sky.wcs.cdelt=[-3.78/224/3600,3.78/224/3600];sky.wcs.crval=[X,Y];sky.wcs.ctype=["RA---TAN","DEC--TAN"]
 for i,(b,d) in enumerate(bands):
  o,a=count(x,None,'square',X,Y,*d);desc[b]=o
  ax=axs[i,j]
  if a is None:ax.text(.5,.5,'Insufficient valid pixels',transform=ax.transAxes,ha='center');ax.axis('off');continue
  lo,hi=np.percentile(a,(4,99.95)); ax.imshow(np.arcsinh((a-lo)/max((hi-lo)/60,1e-8)),cmap='gray',origin='lower')
  targets=ci[x['filename']]
  for t in targets:
   if t['published_class']!='G' or name=='ID14' and abs(t['published_z']-3.221)>.005 or name=='ID16' and abs(t['published_z']-2.095)>.005:continue
   ra,dec=sky.world_to_pixel_values(t['ra'],t['dec'])
   if -1<ra<224 and -1<dec<224:
    ax.plot(float(ra),float(dec),marker='x',markersize=4,color='#83eafa',mew=.6)
  ax.set_title(f'{name} · {b}');ax.axis('off')
 out['centers'][name]=desc
f.savefig('shortwave-diagnostic.jpg',dpi=140)
out['scope']='Standard independent multi-band inspection; cyan crosses mark published gold image positions; not an inference run or source-light measurement.'
Path('shortwave-diagnostic.json').write_text(json.dumps(out,indent=2)+'\n')
for k,x in out['centers'].items():print(k,{b:q['valid'] for b,q in x.items()})
