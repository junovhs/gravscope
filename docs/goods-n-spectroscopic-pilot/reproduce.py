import argparse
import sys
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy import units as u
from collections import Counter
from pathlib import Path
import numpy as np, warnings,json,hashlib
warnings.filterwarnings('ignore')
parser=argparse.ArgumentParser()
parser.add_argument('catalog', type=Path)
parser.add_argument('out', type=Path)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
(args.out/'native').mkdir(exist_ok=True)
fp=args.catalog
d=fits.getdata(fp,'Obs_info')
rows=np.where((d['Field']=='GN')&(d['z_Spec']>0)&np.isin(d['z_Spec_flag'],['A','B']))[0]
A=rows[d['z_Spec'][rows]>=3.5]
L=rows[(d['z_Spec'][rows]<=2.5)]
a=SkyCoord(d['RA_TARG'][A],d['Dec_TARG'][A],unit='deg');l=SkyCoord(d['RA_TARG'][L],d['Dec_TARG'][L],unit='deg')
i,j,s,_=l.search_around_sky(a,4*u.arcsec)
def detail(q):
  return dict(id=q['Unique_ID'],ra=float(q['RA_TARG']),dec=float(q['Dec_TARG']),z=float(q['z_Spec']),flag=q['z_Spec_flag'],pid=int(q['PID']),nircam_dr5_id=int(q['NIRCam_DR5_ID']))
all_pairs=sorted([dict(src=detail(d[A[ii]]), deflector=detail(d[L[jj]]), sep=float(sep)) for ii,jj,sep in zip(i,j,s.arcsec)],key=lambda x:(x['sep'],x['src']['id'],x['deflector']['id']))
selected=[r for r in all_pairs if 0.2<=r['sep']<=2.]
with fp.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
receipt=dict(source='https://jades.herts.ac.uk/DR4/Combined_DR4_external_v1.2.1.fits',sha256=sha,full_rows=len(d),goods_n_rows=int(sum(d['Field']=='GN')),source_rows=len(A),foreground_rows=len(L),pairs_within_4=len(all_pairs),selected=selected)
for r in all_pairs[:0]: print(r)

if sha!='4b4e7fd4306208ee801406c7ed73fdab895a2e67184af7f639a91e5f9c8ab7d4':
 raise SystemExit('Catalog checksum mismatch; use the exact release provided in selection.json.')
(args.out/'selection.json').write_text(json.dumps(receipt,indent=2)+'\n')
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from astropy.wcs import WCS
from astropy.nddata import Cutout2D
from PIL import Image, ImageDraw
from io import BytesIO
import base64, sys
bands=['f090w','f150w','f277w','f356w','f444w']
def acquire(job):
 ix,b=job;r=selected[ix]; q=r['deflector']; a=r['src']
 url=f"https://grizli-cutout.herokuapp.com/thumb?output=fits_weight&ra={q['ra']}&dec={q['dec']}&size=4&filters={b}-clear"
 out=dict(i=ix, band=b, url=url)
 for attempt in range(2):
  try:
   saved=args.out/'native'/f'S{ix+1:02d}-{b}.fits'
   if saved.exists(): body=saved.read_bytes()
   else:
    with urlopen(url,timeout=17) as f: body=f.read(2300000)
   with fits.open(BytesIO(body),memmap=False) as h:
    assert len(h)==2 and h[0].data.shape==h[1].data.shape
    data=np.array(h[0].data,float); wgt=np.array(h[1].data,float); w=WCS(h[0].header).celestial
    xp,yp=w.world_to_pixel_values(q['ra'],q['dec']); x1,y1=w.world_to_pixel_values(a['ra'],a['dec'])
    scale=float(np.linalg.norm(w.pixel_scale_matrix[:,0])*3600); n=int(np.ceil(2.60/scale));cx,cy=round(float(xp)),round(float(yp))
    assert min(cx,cy)>=n and cx+n<data.shape[1] and cy+n<data.shape[0],(cx,cy,n,data.shape,scale)
    sl=np.s_[cy-n:cy+n+1,cx-n:cx+n+1]; delta_x,delta_y=cx-n,cy-n
    d=data[sl];good=np.isfinite(d)&np.isfinite(wgt[sl])&(wgt[sl]>0); yy,xx=np.indices(d.shape);rad=np.hypot(xx-(float(xp)-delta_x),yy-(float(yp)-delta_y))*scale
    bg=d[(rad>2.3)&good]; med=float(np.median(bg)) if len(bg) else float('nan'); noise=float(1.4826*np.median(abs(bg-med))) if len(bg) else float('nan')
    out.update(bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),shape=list(d.shape),native_shape=list(data.shape),scale=scale,coverage=float(good.mean()), unit=h[0].header.get('BUNIT'), source_xy=[float(x1)-delta_x,float(y1)-delta_y],host_xy=[float(xp)-delta_x,float(yp)-delta_y], host_snr=float((d[round(float(yp)-delta_y),round(float(xp)-delta_x)]-med)/noise) if noise>0 else None, source_snr=float((d[round(float(y1)-delta_y),round(float(x1)-delta_x)]-med)/noise) if noise>0 else None)
    if not saved.exists(): saved.write_bytes(body)
    return out,(d,good,med,noise,w,delta_x,delta_y)
  except Exception as e:
   error=repr(e)
 out['error']=error
 return out,None

def render(which):
 with ThreadPoolExecutor(12) as ex: outputs=list(ex.map(acquire,[(i,b) for i in which for b in bands]))
 sz=96;result=Image.new('RGB',(sz*len(bands)+2, (sz+21)*len(which)+21),'black');pen=ImageDraw.Draw(result)
 for j,b in enumerate(bands):pen.text((j*sz+8,4),b,fill='white')
 for out,arr in outputs:
  ix=out['i']; j=bands.index(out['band']); row=ix-which.start;pos=(j*sz,(sz+21)*row+20)
  if arr is None: pen.text((pos[0]+6,pos[1]+30),'No coverage',fill='white')
  else:
   d,good,med,noise,*_=arr
   if np.any(good) and np.isfinite(noise) and noise>0:
    z=np.where(good,np.arcsinh(np.clip((d-med)/(3*noise),0,19))/np.arcsinh(19),0.)
    tile=Image.fromarray((np.flipud(z)*255).astype(np.uint8)).convert('RGB').resize((sz,sz),Image.Resampling.BILINEAR)
    result.paste(tile,pos)
    T=d.shape[0]; qx,qy=out['host_xy']; sx,sy=out['source_xy']
    for cx,cy,col,R in [(qx,qy,'#fbbf24',4),(sx,sy,'#44d6ff',3)]:
     px=pos[0]+(cx+.5)*sz/T; py=pos[1]+(T-.5-cy)*sz/T
     pen.ellipse((px-R,py-R,px+R,py+R), outline=col)
  if j==0:
   q=selected[ix]; aa=q['src']['id'].split('_')[-1];bb=q['deflector']['id'].split('_')[-1]
   pen.text((pos[0]+4,pos[1]+sz+3),f"S{ix+1} {aa}/{bb}",fill='white')
 bf=BytesIO();result.save(bf,format='JPEG',quality=82,optimize=True)
 (args.out/f'observed-{which.start+1:02d}-{which.stop:02d}.jpg').write_bytes(bf.getvalue())
 return [x for x,_ in outputs]
 
s=render(range(0,5))+render(range(5,10))
(args.out/'cutout-receipts.json').write_text(json.dumps(s,indent=2,allow_nan=False)+'\n')
from astropy.cosmology import Planck18
from astropy.constants import c,G
from scipy import ndimage
from scipy.optimize import least_squares
import csv
targets=[0,2,3,5,9]
pinned={}
def phot(d,m,xc,yc,scale,ap=.125):
 y,x=np.indices(d.shape);dist=np.hypot(x-xc,y-yc)*scale
 k=dist<=ap;ann=(dist>.205)&(dist<.355)&m
 if not k.any() or np.any(~m[k]) or ann.sum()<15:return None
 val=d[ann]; n=1.4826*np.median(abs(val-np.median(val)))
 return dict(f=float((d[k]-np.median(val)).sum()),sigma_white_proxy=float(n*np.sqrt(k.sum())),n=int(k.sum()))
dcat_field=d['Field'];dcat_flag=d['z_Spec_flag'];datalist={}
with ThreadPoolExecutor(12) as ex:
 for o,cut in ex.map(acquire,[(i,b) for i in targets for b in bands]):
    datalist[o['i'],o['band']]=o,cut
out=[]
for i in targets:
 r=selected[i]; hs=r['deflector'];ss=r['src']; cns=[]
 zl,zs=hs['z'],ss['z']
 dl=Planck18.angular_diameter_distance(zl); ds=Planck18.angular_diameter_distance(zs);dls=Planck18.angular_diameter_distance_z1z2(zl,zs)
 base_sep=r['sep']
 def model_phys(te_arcsec):
  te=te_arcsec*u.arcsec.to(u.rad)
  sigma=(c*np.sqrt(te/(4*np.pi)*ds/dls)).to_value(u.km/u.s)
  R=(dl*te).to_value(u.kpc);M=(c**2/(4*G)*dl*ds/dls*te**2).to_value(u.solMass)
  return [R,M,sigma]
 params={}
 for b in bands:
  meta,t=datalist[i,b]
  if t is None: continue
  d,mask,med,noise,w,xmin,ymin=t
  hx,hy=meta['host_xy'];sx,sy=meta['source_xy'];vec=np.array([sx-hx,sy-hy]); sc=meta['scale'];
  pa=phot(d,mask,sx,sy,sc)
  candidates=[]
  for ratio in (.3,.45,.6,.75,.9):
   for deg in (-25,0,25):
    th=np.deg2rad(deg); rot=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
    bx,by=np.array([hx,hy])-ratio*(rot@vec)
    pb=phot(d,mask,bx,by,sc); rr=pb['f']/pa['f'] if pb and pa and pa['f']>0 else None
    sn_b=pb['f']/pb['sigma_white_proxy'] if pb and pb['sigma_white_proxy']>0 else None
    candidates.append(dict(predicted_sis_ratio=ratio,deg=deg,ratio=rr,stat_b=sn_b,A=pa,B=pb,b_world=list(map(float,w.pixel_to_world_values(bx+xmin,by+ymin)))))
  params[b]=dict(science_sha=meta['sha256'],coverage=meta['coverage'],anchor=pa,grid=candidates)
 # Catalog cone test: nearest from candidate B in any searched direction.
 
 out.append(dict(i=i,phys_minmax=[model_phys(.65*base_sep),model_phys(.95*base_sep)],band_results=params))
(args.out/'bounded-counterimage-grid.json').write_text(json.dumps(out,allow_nan=False)+'\n')
from scipy.optimize import least_squares
from scipy.ndimage import maximum_filter
from collections import defaultdict
targets=[2]; i=2; h=selected[i]['deflector']; a=selected[i]['src']
B_world=[[189.23848016013426,62.151265767082535],[189.23854965175718,62.151253140184465],[189.23860119542167,62.15122797157945]]
with ThreadPoolExecutor(5) as e:
  data=list(e.map(acquire,[(2,b) for b in bands]))
def medr(z):
 return np.median(z),1.4826*np.median(abs(z-np.median(z)))
report=[]
for meta,t in data:
 b=meta['band']; d,mask,med,noise,w,xmin,ymin=t
 xx,yy=np.meshgrid(np.arange(d.shape[1]),np.arange(d.shape[0]))
 X,Y=meta['host_xy'];x=xx-X;y=yy-Y; ax,ay=meta['source_xy']; bs=[tuple(w.world_to_pixel_values(*q)) for q in B_world];bs=[(float(x)-xmin,float(y)-ymin) for x,y in bs]
 rad=np.hypot(x,y); good=mask&(rad<23)&(np.hypot(xx-ax,yy-ay)>5.0)
 for bx,by in bs:good&=(np.hypot(xx-bx,yy-by)>4.3)
 def model(p):
   dx,dy,ang,q,s,amp1,amp2,c0=p
   xp= np.cos(ang)*(x-dx)+np.sin(ang)*(y-dy); yp=-np.sin(ang)*(x-dx)+np.cos(ang)*(y-dy)
   R2=xp*xp+(yp/q)**2
   return c0+amp1*np.exp(-.5*R2/s**2)+amp2*np.exp(-.5*R2/(s*2.8)**2)
 summaries=[]
 for wmin in (0.8,1.25,1.6): # observed Gaussian width floor: sensitivity bracket, not empirical PSF
  mx=np.clip(float(d[round(Y),round(X)]-med),1e-3,np.inf)
  ans=least_squares(lambda p:((model(p)-d)[good]/noise),[0,0,0,.8,1.9,mx*.65,mx*.25,med],bounds=([-3,-3,-np.pi,.3,wmin,0,0,med-3*noise],[3,3,np.pi,1,6.,mx*3,mx*3,med+3*noise]),loss='soft_l1')
  e=d-model(ans.x)
  fitsB=[]
  for ctr in [(ax,ay)]+bs:
   bx,by=ctr;scl=meta['scale']; r=np.hypot(xx-bx,yy-by); ap=(r<=2.5)&mask
   f=float(e[ap].sum()); peak_px=np.where(ap,e,-np.inf); yp,xp=np.unravel_index(np.argmax(peak_px),e.shape)
   # Centroid of the highest native pixel in a fixed aperture, not a subpixel fit.
   fitsB.append([f,float(peak_px[yp,xp]/noise),float(np.hypot(xp-bx,yp-by)*scl),[int(xp),int(yp)]])
  summaries.append(dict(width_floor_px=wmin,model=ans.x.tolist(),training_cost=float(ans.cost),A=fitsB[0],counterimages=fitsB[1:]))
 # Null residual patches at matched radius in control azimuths, avoiding output sector, approx reflected source residual variability.
 report.append(dict(band=b,sha256=meta['sha256'],summary=summaries,B_world=B_world))
(args.out/'s3-foreground-test.json').write_text(json.dumps(report,indent=2)+'\n')
