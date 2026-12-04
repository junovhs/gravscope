import sys,os,io,base64,json,time,subprocess,re,hashlib,concurrent.futures,contextlib
from pathlib import Path
from urllib.parse import quote
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.table import Table
from PIL import Image, ImageDraw
os.environ['PYTHONDONTWRITEBYTECODE']='1'
root=Path('.')
src=Path('src')
bands=('F150W','F277W','F356W')
version={'1526+3559':164856960,'1526+3560':164954880}
inputs={}
def openfits(field,b,k):
 fielddir=root/field; label=field.replace('+','p'); fn=f'beacon_{label}_JWST_NIRCAM_MULTIPLE_{b}_drz_{k}.fits'; size=version[field]
 url=f'https://beacon-jwst.s3.us-west-1.amazonaws.com/beacon_{label}/beacon_{label}_DRZ_IMAGES/{fn}'
 p=fielddir/fn
 if b in ('F277W','F356W'):
  for i in range(30):
   good=p.exists() and p.stat().st_size==size
   if good:break
   q=list(fielddir.glob(f'*{b}*{k}*.fits'))
   if q and q[0].stat().st_size==size:p=q[0];break
   time.sleep(1)
 if p.exists() and p.stat().st_size==size:
  f=fits.open(p,memmap=True)
  with p.open('rb') as ff: dig=hashlib.file_digest(ff,'sha256').hexdigest()
  mode='frozen-shared-release'
 else:
  a=subprocess.check_output(['curl','-4fsSL','--connect-timeout','12','--retry','2','--max-time','170',url])
  assert len(a)==size,(len(a),size)
  dig=hashlib.sha256(a).hexdigest()
  f=fits.open(io.BytesIO(a),memmap=False);mode='direct-original-release'
 h=next(x for x in f if x.data is not None)
 inputs[field,b,k]=dict(field=field,filter=b,product=k,bytes=size,sha256=dig,url=url,transfer=mode)
 return f,h.data,WCS(h.header).celestial

keys=[('1526+3560',b,k) for b in bands for k in ('sci','rms')]+[('1526+3559',b,'rms') for b in bands[1:]]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
 files=dict(zip(keys,ex.map(lambda k:openfits(*k),keys)))
sci={b:files['1526+3560',b,'sci'] for b in bands}
rms={b:files['1526+3560',b,'rms'] for b in bands}
other={b:files['1526+3559',b,'rms'] for b in bands[1:]}
w0=rms['F150W'][2]; shape=rms['F150W'][1].shape
old=[('9252',231.548172,35.993847,5.0),('20223',231.601318,36.017792,5.0)]
scale=float(np.sqrt(abs(np.linalg.det(w0.pixel_scale_matrix)))*3600)
assert abs(scale-.0315)<.0001
registration={}
for kind,group in [('sci',sci),('rms',rms)]:
 for b,(_,a,w) in group.items():
  x,y=np.meshgrid(np.linspace(80,shape[1]-80,7),np.linspace(80,shape[0]-80,7))
  x1,y1=w.world_to_pixel_values(*w0.pixel_to_world_values(x,y))
  d=float(np.max(np.hypot(x-x1,y-y1)));registration[kind,b]=d
  assert a.shape==shape and d<.05,(kind,b,a.shape,shape,d)
def main():
 n=Path('1526+3560')
 cat=fits.getdata(next(n.glob('*master.fits')),1)
 zt=Table.read(next(n.glob('*zout')),format='ascii.commented_header')
 scan=(src/'scan.py').read_text().split('for folder in sys.argv[1:]:')[1].split(" with open(d/'ranking.csv'")[0]
 pairs=(src/'pairs.py').read_text().split('for folder in sys.argv[1:]:')[-1].split(" with open(d/'pairs.csv'")[0]
 def execute(txt,name):
  pre=(src/'scan.py').read_text().split('for folder in sys.argv[1:]:')[0]
  pre+='\nfrom astropy.table import Table\n'
  g={'d':n,'folder':str(n),'cat':cat,'zt':zt,'t':sci['F150W'][1],'u':sci['F356W'][1],'v':sci['F277W'][1],'w':sci['F150W'][2]}
  exec(pre,g)
  l=txt.split('\n')
  l=[ln[1:] for ln in l if ln and not ln.startswith((' d=',' ims=',' if list(d.glob',' print(folder,t.shape',' cat=fits.getdata(glob1'))]
  l=['zD={int(a["id"]):(float(a["z_a"]),float(a["l68"]),float(a["u68"])) for a in zt}']+l if name=='out' else l
  with contextlib.redirect_stdout(sys.stderr):exec('\n'.join(l),g)
  return g[name]
 ranked=execute(scan,'coh');pairs=execute(pairs,'out')
 print(json.dumps(dict(stage='ranks',ranked=len(ranked),pairs=len(pairs))),flush=True)
 h=80
 ox,oy=w0.world_to_pixel_values(*np.array([(r,d) for _,r,d,_ in old]).T)
 Y,X=np.mgrid[-h:h+1,-h:h+1]; stamparea=(2*h+1)**2
 def masked(cx,cy):
  s=np.s_[cy-h:cy+h+1,cx-h:cx+h+1]
  valid=np.logical_and.reduce([np.isfinite(a[s])&(a[s]>0) for _,a,w in rms.values()]+[np.isfinite(a[s]) for _,a,w in sci.values()])
  any1=np.zeros(valid.shape,bool)
  ra,dc=w0.pixel_to_world_values(cx+X,cy+Y)
  for _,a,w in other.values():
   x,y=w.world_to_pixel_values(ra,dc)
   finite=np.isfinite(x+y);i=np.rint(np.where(finite,x,-1)).astype('int32');j=np.rint(np.where(finite,y,-1)).astype('int32')
   ok=finite&(i>=0)&(j>=0)&(i<a.shape[1])&(j<a.shape[0]);v=a[j[ok],i[ok]];ok[ok]=np.isfinite(v)&(v>0)
   any1|=ok
  return valid,s,any1
 def render(cx,cy,valid,s):
  a=np.stack([sci[b][1][s] for b in ('F356W','F277W','F150W')],axis=-1).astype(float)
  a[~valid]=0; a[valid]-=np.median(a[valid],axis=0)
  lim=max(np.percentile(a[valid],98.5)/9,np.percentile(np.abs(a[valid]),60)*2.4,1e-9)
  c=np.uint8(255*np.clip(np.arcsinh(np.maximum(a,0)/lim)/np.arcsinh(16),0,1));c[~valid]=[40,11,50]
  return Image.fromarray(c[::-1])
 union=np.zeros(shape,bool); hits={}; sk={}; pages={}
 for label,rt,cap in [('morph',ranked,108),('pairs',pairs,48)]:
  accepted=[];sk[label]=dict(previous=0,coverage=0,adjacent=0); hits[label]=[]
  for j,row in enumerate(rt,1):
   score,id,ra,dec,cx,cy,*_=row
   if any(abs(cx-x)<h+1+r/scale and abs(cy-y)<h+1+r/scale for x,y,(_,__,___,r) in zip(ox,oy,old)):
    sk[label]['previous']+=1;continue
   v,s,ov=masked(cx,cy)
   if v.mean()<.82:sk[label]['coverage']+=1;continue
   if np.any(ov&v):sk[label]['adjacent']+=1;continue
   union[s]|=v
   accepted.append((j,row,render(cx,cy,v,s)))
   hits[label].append(dict(rank=j,id=id,ra=ra,dec=dec,x=cx,y=cy,valid=float(v.mean()),score=score,pair=list(row[6:]) if label=='pairs' else None))
   if len(accepted)>=cap:break
  for j in range(0,len(accepted),36):
   im=Image.new('RGB',(6*170,((min(len(accepted)-j,36)+5)//6)*183),(24,24,27));draw=ImageDraw.Draw(im)
   for i,(rank,item,panel) in enumerate(accepted[j:j+36]):
    xx=i%6*170;yy=i//6*183;im.paste(panel,(xx,yy));draw.text((xx+2,yy+163),f'{rank} | {item[1]}'+(f' | {item[6]}/{item[7]}' if label=='pairs' else ''),fill='white')
    if label=='pairs':
     for dx,dy in [(item[-4],item[-3]),(item[-2],item[-1])]:
      x,y=xx+h+dx,yy+h-dy
      draw.ellipse((x-4,y-4,x+4,y+4),outline='yellow')
   out=io.BytesIO();im.save(out,format='JPEG',quality=79,optimize=True)
   pages[f'{label}-{1+j//36}']=base64.b64encode(out.getvalue()).decode()
 result=dict(stage='result',raw_morphology=len(ranked),raw_pairs=len(pairs),catalog_rows=len(cat),m=len(hits['morph']),p=len(hits['pairs']),distinct=len({r['id'] for arr in hits.values() for r in arr}),score_inputs=list(inputs.values()),grid=list(shape),scale=scale,registration=[list(k)+[v] for k,v in registration.items()],exclusions=sk,previous=old,accepted=hits,valid_pixels=int(union.sum()),valid_area=float(union.sum()*scale**2/3600),pages=pages)
 dest=root/'north-visual'; dest.mkdir(exist_ok=True)
 for k,v in pages.items(): (dest/(k+'.jpg')).write_bytes(base64.b64decode(v))
 (dest/'selection.json').write_text(json.dumps({k:v for k,v in result.items() if k!='pages'},indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k not in ('pages','accepted')}),flush=True)
main()

