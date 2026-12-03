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
rows=np.where((d['Field']=='GS')&(d['z_Spec']>0)&np.isin(d['z_Spec_flag'],['A','B']))[0]
A=rows[d['z_Spec'][rows]>=3.5]
L=rows[(d['z_Spec'][rows]<=2.5)]
a=SkyCoord(d['RA_TARG'][A],d['Dec_TARG'][A],unit='deg');l=SkyCoord(d['RA_TARG'][L],d['Dec_TARG'][L],unit='deg')
i,j,s,_=l.search_around_sky(a,4*u.arcsec)
def detail(q):
  return dict(id=q['Unique_ID'],ra=float(q['RA_TARG']),dec=float(q['Dec_TARG']),z=float(q['z_Spec']),flag=q['z_Spec_flag'],pid=int(q['PID']),nircam_dr5_id=int(q['NIRCam_DR5_ID']))
all_pairs=sorted([dict(src=detail(d[A[ii]]), deflector=detail(d[L[jj]]), sep=float(sep)) for ii,jj,sep in zip(i,j,s.arcsec)],key=lambda x:(x['sep'],x['src']['id'],x['deflector']['id']))
bounded=[r for r in all_pairs if 0.2<=r['sep']<=2.]
# Same physical anchor/foreground repeats from different masks can appear as multiple rows.
# Cross-ID consolidation only when both endpoints are within 0.25 arcsec and similarly measured.
def coords(v):return SkyCoord(v["ra"],v["dec"],unit="deg")
def comp(a,b):
    return (coords(a).separation(coords(b)).arcsec<0.25 and
            abs(a["z"]-b["z"])/(1+max(a["z"],b["z"]))<.002)
selected=[]; duplicates=[]
for r in bounded:
    match=next((q for q in selected if all(comp(r[k],q[k]) for k in ("src","deflector"))),None)
    if match is None:selected.append(r)
    else:duplicates.append({"discarded":r,"kept":match})
# Prior 0332 observations, exact published positions; compare candidate centers, not survey footprints.
prior=[
[53.037659,-27.711735],[53.037807,-27.711599],[53.053482,-27.765987],[53.053013,-27.765186],[53.053425,-27.765003],
[53.050213,-27.764677],[53.012547,-27.731163],[53.071823,-27.782648],[53.022465,-27.739815],[53.086193,-27.773207],
[53.046597,-27.738073],[53.043163,-27.734766],[53.035835,-27.718058],[53.084354,-27.761089],
[53.005013,-27.824554],[53.001728,-27.812489],[53.085506,-27.808601],[53.075996,-27.806505],[53.086330,-27.823927],
[53.087475,-27.814884],[53.058949,-27.808054],[53.001209,-27.802843]]
p=SkyCoord(np.array(prior)[:,0],np.array(prior)[:,1],unit="deg")
for a in selected:
    a["min_sep_to_previous_target_centers_arcsec"]=min(float(coords(a[k]).separation(p).arcsec.min()) for k in ("src","deflector"))
    assert a["min_sep_to_previous_target_centers_arcsec"]>10

with fp.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
receipt=dict(source='https://jades.herts.ac.uk/DR4/Combined_DR4_external_v1.2.1.fits',sha256=sha,full_rows=len(d),goods_s_rows=int(sum(d['Field']=='GS')),source_rows=len(A),foreground_rows=len(L),pairs_within_4=len(all_pairs),pairs_pre_dedup_0p2_to_2=len(bounded),duplicates=duplicates,prior_tested_centers_deg=prior,selected=selected)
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
bands=['f090w','f150w','f200w','f277w','f356w','f444w']
def acquire(job):
 ix,b=job;r=selected[ix]; q=r['deflector']; a=r['src']
 url=f"https://grizli-cutout.herokuapp.com/thumb?output=fits_weight&ra={q['ra']}&dec={q['dec']}&size=4&filters={b}-clear"
 out=dict(i=ix, band=b, url=url)
 for attempt in range(2):
  try:
   saved=args.out/'native'/f'S{ix+1:02d}-{b}.fits'
   if saved.exists(): body=saved.read_bytes()
   else:
    with urlopen(url,timeout=19) as f: body=f.read(2300000)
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
 with ThreadPoolExecutor(15) as ex: outputs=list(ex.map(acquire,[(i,b) for i in which for b in bands]))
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
 
s=[v for i in range(0,len(selected),7) for v in render(range(i,min(i+7,len(selected))))]
(args.out/'cutout-receipts.json').write_text(json.dumps(s,indent=2,allow_nan=False)+'\n')
