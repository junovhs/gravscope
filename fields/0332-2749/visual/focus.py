from archive import *
import csv,sys,warnings
from pathlib import Path
from astropy.table import Table
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore')
p=Path('0332-2749')
bands=['F090W','F115W','F150W','F200W','F277W','F356W','F444W']
D=json.loads(Path('headers.json').read_text())
s=w=WCS(fits.Header.fromstring(D['0332-2749/F356W/sci']['h'],sep='\n')).celestial
cat=fits.getdata(next(p.glob('*master.fits')),1); zz=Table.read(next(p.glob('*zout')),format='ascii.commented_header')
z={int(a['id']):{k:float(a[k]) if np.isfinite(a[k]) and a[k]>=0 else None for k in ['z_a','l68','u68','z_spec']} for a in zz}
Y,X=None,None
x,y=w.world_to_pixel_values(cat['ra'],cat['dec']); x=np.asarray(x);y=np.asarray(y)
idx={int(q['id']):i for i,q in enumerate(cat)}
gd=np.isfinite(x+y);nn=np.flatnonzero(gd);tree=cKDTree(np.c_[x[nn],y[nn]])
pairs={int(row['id']):(int(row['id1']),int(row['id2'])) for row in csv.DictReader((p/'pairs.csv').open())}
ids=[int(k) for k in sys.argv[1:]]
N=84; SZ=2*N+1
cuts={i:(int(np.rint(x[idx[i]])),int(np.rint(y[idx[i]]))) for i in ids}
def row_dict(i):
 q=cat[i]; id=int(q['id'])
 def f(v): return float(v) if np.isfinite(v) else None
 return dict(id=id,x=float(x[i]),y=float(y[i]),ra=float(q['ra']),dec=float(q['dec']),MAG_AUTO=f(q['MAG_AUTO']),z=z.get(id),
             f_e={b:[f(q[f'{k}_JWST_NIRCAM_MULTIPLE_{b}']) for k in ['f','e']] for b in bands})
U={}
def product(b,k):
 d=D[f'0332-2749/{b}/{k}'];h=fits.Header.fromstring(d['h'],sep='\n'); u=d['r']['url'];off=d['off']
 ncol,nrow=h['NAXIS1'],h['NAXIS2']
 source=list(p.glob(f'0332-2749*{b}_drz_{k}.fits'))
 if source:
  hdu=fits.open(source[0],memmap=True)[0]; origin=int(hdu.header['YORIGIN']); image=hdu.data
  assert all(origin<=cy-N and cy+N<origin+image.shape[0] for cx,cy in cuts.values())
 else:
  ys=sorted((max(0,cy-N),min(nrow,cy+N+1)) for cx,cy in cuts.values()); merged=[]
  for v in ys:
   if merged and v[0]<=merged[-1][1]: merged[-1]=(merged[-1][0],max(merged[-1][1],v[1]))
   else: merged.append(v)
  def job(yl):
   a,_,r=load(u,*yl,workers=2,pre=(h,off,d['r'].copy()))
   return yl,a,r
  with ThreadPoolExecutor(3) as e: saved=list(e.map(job,merged))
 result={}
 for id,(cx,cy) in cuts.items():
  gx0,gx1=max(0,cx-N),min(ncol,cx+N+1); gy0,gy1=max(0,cy-N),min(nrow,cy+N+1)
  if source: val=np.array(image[gy0-origin:gy1-origin,gx0:gx1],dtype=np.float32)
  else:
   yl,im,r=next((a,b,c) for a,b,c in saved if a[0]<=gy0 and a[1]>=gy1)
   val=im[gy0-yl[0]:gy1-yl[0],gx0:gx1]
  o=np.full((SZ,SZ),np.nan,np.float32); p0=(gy0-cy+N,gx0-cx+N); o[p0[0]:p0[0]+val.shape[0],p0[1]:p0[1]+val.shape[1]]=val
  result[f'{id}_{b}_{k}']=o
 return result,[r for _,__,r in saved] if not source else []
with ThreadPoolExecutor(3) as ex:
 prods=list(ex.map(lambda t:product(*t),[(b,k) for b in bands for k in ('sci','rms')]))
A={k:v for a,_ in prods for k,v in a.items()}
path=Path('focus-range-receipts.json'); path.write_text(json.dumps([u for _,r in prods for u in r],indent=2))
receipts={}
for start in range(0,len(ids),5):
 rows=ids[start:start+5]
 canvas=Image.new('RGB',(len(bands)*157,len(rows)*176),'#15181d')
 dr=ImageDraw.Draw(canvas)
 for j,id in enumerate(rows):
  qi=idx[id];cx,cy=cuts[id]
  receipt=dict(center=row_dict(qi),pair=pairs.get(id),neighbors=[row_dict(ii) for ii in nn[tree.query_ball_point((x[qi],y[qi]),N*1.45)] if ii!=qi],coverage={})
  for c,b in enumerate(bands):
   sci=A[f'{id}_{b}_sci']; rms=A[f'{id}_{b}_rms']; good=np.isfinite(sci)&(sci!=0)&np.isfinite(rms)&(rms>0)
   receipt['coverage'][b]=float(good.mean())
   a,bgnoise=(np.median(sci[good]),np.median(np.abs(sci[good]-np.median(sci[good])))*1.4826) if good.any() else (0,0)
   q=np.where(good,np.arcsinh(np.maximum(0,sci-a)/(2*max(bgnoise,1e-10)))/np.arcsinh(12),0)
   im=Image.fromarray(np.uint8(np.clip(q[::-1],0,1)*255)).resize((151,151),Image.Resampling.BILINEAR).convert('RGB')
   ox=c*157;oy=j*176;canvas.paste(im,(ox,oy));dr.text((ox+3,oy+153),f'{id} {b} {good.mean():.0%}',fill='white')
   for l,v in enumerate((id,*pairs.get(id,()))):
    k=idx[v];jj=ox+(x[k]-cx+N+.5)*151/SZ;ii=oy+(N-y[k]+cy+.5)*151/SZ
    if ox+4<jj<ox+149 and oy+4<ii<oy+149:
     color=['cyan','#f3d77e','#68f68f'][l];dr.ellipse((jj-4,ii-4,jj+4,ii+4),outline=color,width=1);dr.text((jj+5,ii-8),['L','A','B'][l],fill=color)
  receipts[str(id)]=receipt
 canvas.save(f'focus-{start//5+1}.jpg',quality=91)
Path('focus-data.json').write_text(json.dumps(receipts,indent=2,allow_nan=False)+'\n')
np.savez_compressed('focus-exact.npz',**A)
