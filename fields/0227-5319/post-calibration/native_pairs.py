"""Post-calibration visual triage; no fit or lens classification from the figure."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from xml.etree import ElementTree as E
import concurrent.futures as cf, hashlib, json, warnings
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.wcs import WCS
import numpy as np
import matplotlib;matplotlib.use('Agg')
from matplotlib import pyplot as plt
warnings.filterwarnings('ignore')
BASE='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
DATA=Path('../beacon_0227-5319')
bands=('F090W','F115W','F150W','F277W','F356W','F444W')
targets=(17485,13675,13883,8925,17453)
annotate={
    17485:(17754,17657),13675:(13830,13863),
    13883:(14029,14064,14101),8925:(9563,9517,9696),17453:(17717,17574,17675)}
psize=.0315; R=105
C=fits.getdata(next(DATA.glob('*master.fits')))
Z=Table.read(next(DATA.glob('*zout')),format='ascii.commented_header')
coords=SkyCoord(C['ra'],C['dec'],unit='deg')
look={int(k):i for i,k in enumerate(C['id'])}
zlook={int(k):i for i,k in enumerate(Z['id'])}
keys=[x.text for x in E.parse('manifest-s3.xml').findall('.//{*}Key')]
paths={b:next(k for k in keys if k.endswith('_'+b+'_drz_sci.fits')) for b in bands}
def get_range(url,i,j):
    req=Request(url,headers={'Range':f'bytes={i}-{j}','Accept-Encoding':'identity'})
    with urlopen(req,timeout=38) as q:
        rg=q.headers.get('Content-Range','')
        if q.status!=206 or not rg.startswith(f'bytes {i}-{j}/'):
            raise RuntimeError(f'unexpected HTTP range: {q.status} {rg}')
        a=q.read(j-i+1)
        if len(a)!=j-i+1:raise RuntimeError('short range')
        return a
def header(url):
    for length in (28800,57600):
        val=get_range(url,0,length-1)
        end=next((i for i in range(0,length,80) if val[i:i+8]==b'END     '),None)
        if end is not None:
            hlen=((end+80+2879)//2880)*2880
            return fits.Header.fromstring(val[:hlen].decode()),hlen
    raise RuntimeError('FITS END not found')
def band(b):
    url=BASE+quote(paths[b],safe='/'); f=DATA/Path(paths[b]).name
    if f.exists():
        d=fits.open(f,memmap=True); h=d[0].header; hlen=d.fileinfo(0)['datLoc']; a=d[0].data
    else:
        h,hlen=header(url); a=None
    w=WCS(h).celestial; out={}; nx,ny=h['NAXIS1'],h['NAXIS2']
    assert h['BITPIX']==-32 and h.get('BZERO',0)==0 and h.get('BSCALE',1)==1
    for o in targets:
        u,v=w.world_to_pixel(coords[look[o]]); x,y=np.rint([u,v]).astype(int)
        assert R<=x<nx-R and R<=y<ny-R
        i=hlen+((y-R)*nx+x-R)*4; j=hlen+((y+R)*nx+x+R)*4+3
        if a is None:
            raw=get_range(url,i,j)
            data=np.ndarray((2*R+1,2*R+1),dtype='>f4',buffer=raw,strides=(nx*4,4)).copy()
        else:data=np.array(a[y-R:y+R+1,x-R:x+R+1],copy=True)
        ds=(coords[look[o]].separation(coords).arcsec<=3.25)&(C['MAG_AUTO']<29.2)
        others=np.flatnonzero(ds)
        px,py=w.world_to_pixel(coords[others])
        out[o]=dict(a=data,u=float(u-x),v=float(v-y),pixel_origin=[int(x-R),int(y-R)],others=dict(zip(map(int,C['id'][others]), zip(px-x,py-y))),
                    annotation={i:list(map(float,w.world_to_pixel(coords[look[i]]))) for i in (o,*annotate[o])},
                    finite_nonzero=float(np.mean(np.isfinite(data)&(data!=0))),url=url,bytes=[int(i),int(j)],
                    cutout_sha256=hashlib.sha256(data.astype('>f4').tobytes()).hexdigest())
    return b,out
out={}
with cf.ThreadPoolExecutor(max_workers=4) as e:
    for k,v in e.map(band,bands):out[k]=v
fig,axs=plt.subplots(len(targets),len(bands),figsize=(13.4,9),layout='constrained')
for j,o in enumerate(targets):
    for k,b in enumerate(bands):
        z=out[b][o]; ax=axs[j,k]; a=z['a']; good=np.isfinite(a)&(a!=0)
        sky=np.median(a[good]); nm=1.4826*np.median(abs(a[good]-sky));
        ax.imshow(np.arcsinh((a-sky)/(2.0*nm)),origin='lower',cmap='gray',vmin=-.7,vmax=4.,extent=[-R-.5,R+.5,-R-.5,R+.5])
        if j==0:ax.set_title(b)
        if k==0:ax.set_ylabel(f'BEACON {o}',fontsize=10)
        for i in (o,*annotate[o]):
            px,py=z['annotation'][i]; xc,yc=z['pixel_origin']; px-=xc+R;py-=yc+R
            if np.max(np.abs([px,py]))>R:continue
            ax.plot(px,py,'+',c='#ffaa50' if i==o else '#aee7ff',ms=10 if i==o else 7,mew=1)
            if k in (0,len(bands)-1): ax.text(px+3,py+9,str(i),color='#ffaa50' if i==o else '#aee7ff',fontsize=7)
        ax.set_xlim(-R,R);ax.set_ylim(-R,R);ax.set_xticks([]);ax.set_yticks([])
fig.savefig('focus-pairs.jpg',dpi=160)
np.savez_compressed('focus-pair-stamps.npz',**{f'{o}_{b}':z['a'] for b,v in out.items() for o,z in v.items()})
receipt={b:{o:{k:j for k,j in z.items() if k not in ('a','others')} for o,z in v.items()} for b,v in out.items()}
Path('pair-stamp-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
