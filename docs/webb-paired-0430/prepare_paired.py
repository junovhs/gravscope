"""Replace one image channel for a fixed scientific diagnostic; no detection code."""
from pathlib import Path
import hashlib, json, sys, warnings
import numpy as np
from PIL import Image,ImageDraw
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
sys.path.insert(0,str(Path('../gravscope-canucs-2330').resolve()))
from audit_native import count
warnings.filterwarnings('ignore',category=FITSFixedWarning)
D=Path('../gravscope-controls-0330')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
products={};img={}
for k in ('sci','rms'):
 p=D/f'canucs-f150w-{k}.fits'; ref=next(D.glob(f'*f150w*v1_{k}.fits.gz'))
 h=fits.open(p,memmap=True); q=next(z for z in h if z.header.get('NAXIS')==2)
 img[k]=(h,q.data,WCS(q.header).celestial)
 products[k]={'url':'https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/clu/'+ref.name,'compressed_bytes':ref.stat().st_size,
  'archive_sha256':sha(ref),'units':q.header.get('BUNIT'),'shape':list(q.shape)}
src=D/'frozen-inputs.json'; inp=json.loads(src.read_text())['inputs'];out=[]
Path('test').mkdir(exist_ok=True)
def blue(a):
 lo,hi=np.percentile(a,(2,99.8));assert hi>lo
 x=np.clip((a-lo)/(hi-lo),0,1);u=np.clip(x.mean(),1e-6,1-1e-6);m=u*(1-.27)/(u*(1-2*.27)+.27)
 y=(m-1)*x/((2*m-1)*x-m)
 return np.rint(np.clip(y,0,1)*255).astype(np.uint8)[::-1]
icon=Image.new('RGB',(6*255,5*157),(15,16,26));dr=ImageDraw.Draw(icon)
for n,row in enumerate(inp):
 p=D/'test'/row['filename'];assert sha(p)==row['sha256']
 b=np.array(Image.open(p).convert('RGB'))
 s=img['sci'];r=img['rms']
 coverage,a=count(row,None,'square',row['RA'],row['DEC'],s[1],r[1],s[2],r[2])
 rec={'filename':row['filename'],'role':row['role'],'group':row['group'],'old_sha256':sha(p),'F150W':coverage,'passed':a is not None}
 if a is not None:
  z=b.copy();z[:,:,2]=blue(a);assert np.array_equal(z[:,:,:2],b[:,:,:2])
  q=Path('test')/p.name;Image.fromarray(z).save(q)
  rec.update(new_sha256=sha(q),R_G_pixel_differences=int(np.count_nonzero(z[:,:,:2]!=b[:,:,:2])),
   blue_changed_px=int(np.count_nonzero(b[:,:,2]!=z[:,:,2])))
  x,y=n%6*255,n//6*157
  icon.paste(Image.fromarray(b).resize((123,123)),(x+2,y+2));icon.paste(Image.fromarray(z).resize((123,123)),(x+127,y+2))
  dr.text((x+4,y+130),p.stem,fill='white')
 out.append(rec)
icon.save('paired-review.jpg',quality=89,optimize=True)
m=Path('paired-inputs.json');m.write_text(json.dumps({'baseline_manifest_sha256':sha(src),'F150W':products,'records':out},indent=2)+'\n')
Path('frozen-inputs.sha256').write_text(sha(m)+'  '+m.name+'\n')
print('passed',sum(x['passed'] for x in out),len(out), sha(m))
