"""Image formatting only; no Gravscope detector or candidate ranking."""
import hashlib,json,sys,warnings
from pathlib import Path
from glob import glob
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw
warnings.simplefilter("ignore", FITSFixedWarning)
bands=['F115W','F150W','F277W','F444W']
rng=np.random.default_rng(26948)
meta=[]; inputs={}
for d in ('train','test'): Path(d).mkdir(exist_ok=True)
def sha(p):
 with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def render(a,pp):
 out=[]
 for d,alpha in zip(a,[.27,.25,.23,.25]):
  if not np.isfinite(d).all(): raise ValueError('nonfinite')
  lo,hi=np.percentile(d,[2,99.8])
  if hi<=lo: raise ValueError('flat')
  x=np.clip((d-lo)/(hi-lo),0,1)
  u=np.clip(x.mean(),1e-6,1-1e-6)
  m=u*(1-alpha)/(u*(1-2*alpha)+alpha)
  out.append((m-1)*x/((2*m-1)*x-m))
 a,b,c,d=out
 rgb=np.uint8(np.round(np.clip(np.stack([.7*a+.3*b,.5*b+.5*c,.3*c+.7*d],axis=-1),0,1)*255))
 Image.fromarray(rgb[::-1]).resize((224,224),Image.Resampling.BILINEAR).save(pp,quality=95,subsampling=0)
def sample(s,w,sw,ww,ra,dec,n,scale,weight=True):
 xy=(np.arange(n)+.5-n/2)*scale/3600
 dx,dy=np.meshgrid(-xy,xy)
 wl=(ra+dx/np.cos(np.deg2rad(dec)),dec+dy)
 x,y=sw.world_to_pixel_values(*wl); u,v=ww.world_to_pixel_values(*wl)
 xi,yi=np.rint(x).astype(int),np.rint(y).astype(int)
 ui,vi=np.rint(u).astype(int),np.rint(v).astype(int)
 if xi.min()<1 or yi.min()<1 or xi.max()>=s.shape[1]-1 or yi.max()>=s.shape[0]-1 or ui.min()<1 or vi.min()<1 or ui.max()>=w.shape[1]-1 or vi.max()>=w.shape[0]-1: raise ValueError('outside')
 if not np.all(np.isfinite(w[vi,ui])&(w[vi,ui]>0)): raise ValueError('mask')
 x0,x1=int(xi.min())-1,int(xi.max())+2;y0,y1=int(yi.min())-1,int(yi.max())+2
 return map_coordinates(np.asarray(s[y0:y1,x0:x1],dtype=np.float32),[y-y0,x-x0],order=1,mode='constant',cval=np.nan)
if len(sys.argv)==4:
 roots=sys.argv[1:3]; manifest=sys.argv[3]
 rows=json.load(open(manifest))
 for row in rows:
  if row['output']!='fits_weight': continue
  name,ra,dec,p=[row[k] for k in ('id','ra','dec','path')]
  role='test' if name in ('DIMA-PU49028','PEARLS-J172238') else 'train'
  p=Path(p)
  try:
   with fits.open(p) as hd:
    g={(h.header['FILTER'].split('-')[0],h.header['EXTVER']):h for h in hd}
    # Download 8 arcsec across (DJA size=4 is a radius); select common 3.78 arcsec at 0.03 arcsec/pixel.
    data=[sample(g[b,'SCI'].data,g[b,'WHT'].data,WCS(g[b,'SCI'].header),WCS(g[b,'WHT'].header),ra,dec,126,.03) for b in bands]
   render(data,f'{role}/{name}.jpg')
   inputs[p.name]=dict(sha256=sha(p),url=row['url']);meta.append(dict(id=name+'.jpg',ra=ra,dec=dec,role=role,kind='published',npix=126,bands=bands))
  except Exception as e: print('control rejected',name,repr(e),flush=True)
 for root,role,take,field in zip(roots,['train','test'],[220,128],['1526+3559','2325-1216']):
  p=Path(root); cat=next(p.glob('*master.fits'))
  inputs[cat.name]=dict(sha256=sha(cat))
  m=fits.getdata(cat)
  choices=np.flatnonzero(np.isfinite(m['ra'])&np.isfinite(m['dec'])&(3.5*np.sqrt(np.maximum(m['isoarea_image_det'],0)/np.pi)>=12))
  roles={}; centers=[]
  for b in bands:
   pp=[next(p.glob('*'+b+'*'+k+'.fits')) for k in ('sci','rms')]
   for x in pp: inputs[x.name]=dict(sha256=sha(x))
   hh=[fits.open(x,memmap=True)[0] for x in pp]
   roles[b]=(hh[0].data,hh[1].data,WCS(hh[0].header),WCS(hh[1].header))
  k=0
  for ix in rng.permutation(choices):
   z=m[ix]; ra,dec=float(z['ra']),float(z['dec'])
   if any(((ra-a)*3600*np.cos(np.deg2rad(dec)))**2+((dec-b)*3600)**2<0.7**2 for a,b in centers): continue
   # Fixed angular crop for benchmark execution comparability, NOT the paper's variable-size production recipe.
   n=126
   try:
    data=[sample(*roles[b],ra,dec,n,.03) for b in bands]
    name=f'BEACON-{field}-{int(z["id"])}.jpg'
    render(data,f'{role}/{name}')
   except ValueError: continue
   centers.append((ra,dec))
   meta.append(dict(id=name,ra=ra,dec=dec,role=role,kind='ordinary_sample_unlabelled',npix=n,field=field,bands=bands));k+=1
   if k==take: break
  print(field,len(m),len(choices),k,flush=True)
 Path('manifest.json').write_text(json.dumps(dict(bands=bands,scale_arcsec=.03,inputs=inputs,items=meta),indent=2)+'\n')
 l=[row['id'] for row in meta if row['role']=='train' and row['kind']!='published'][:64]
 sheet=Image.new('RGB',(800,864)); dr=ImageDraw.Draw(sheet)
 for i,name in enumerate(l):
  x,y=(i%8)*100,(i//8)*108
  sheet.paste(Image.open('train/'+name).resize((100,95)),(x,y));dr.text((x+2,y+95),f'{i} {name.split("-")[-1][:-4]}',fill='white')
 sheet.save('nominal.jpg');Path('for_review.json').write_text(json.dumps(l))
