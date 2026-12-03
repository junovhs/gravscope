"""Evaluate the unchanged joint score on independent matching Webb filters."""
import argparse, json, hashlib, warnings, os
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from astropy import units as u
from scipy.ndimage import map_coordinates,shift
from PIL import Image,ImageDraw
from second_pass import score,bestmap,stretch_gray
warnings.filterwarnings('ignore',category=Warning)
BANDS=('F277W','F356W')
STEP=.0315
def native_cut(path,ra,dec,H):
 with fits.open(path,memmap=False) as h:
  a,w=[q.data for q in h]; wh=WCS(h[0].header).celestial
  yy,xx=np.mgrid[-H:H+1,-H:H+1]
  xy=SkyCoord(ra*u.deg,dec*u.deg).spherical_offsets_by(-xx*STEP*u.arcsec,yy*STEP*u.arcsec)
  xp,yp=wh.world_to_pixel(xy)
  good=np.isfinite(a)&np.isfinite(w)&(w>0)
  ok=map_coordinates(good.astype(float),[yp,xp],order=1,mode='constant',cval=0)>=.999
  sub=map_coordinates(np.where(good,a,0),[yp,xp],order=1,mode='constant',cval=0)
  return np.where(ok,sub,0),ok
def make_kernel(a,valid):
 h=len(a)//2; Y,X=np.mgrid[-h:h+1,-h:h+1]; R=np.hypot(X,Y); floor=np.median(a[(R>21)&valid])
 a=a-floor
 if valid.mean()<.99:return None,{'failure':'coverage'}
 core=np.maximum(a,0)*(R<5); denom=core.sum()
 if denom<=0:return None,{'failure':'empty core'}
 dx,dy=(X*core).sum()/denom,(Y*core).sum()/denom
 if np.hypot(dx,dy)>4.5:return None,{'failure':'centroid','dxdy':[dx,dy]}
 a=shift(a,(-dy,-dx),order=3)
 positive=np.maximum(a,0)
 fwhm_proxy=float(np.sqrt(np.sum(R[R<6]**2*positive[R<6])/max(positive[R<6].sum(),1e-10)))
 center=a[h,h];norm=positive[R<7].sum();lone=np.max(positive[(R>13)&(R<25)])/max(center,1e-10)
 conc=positive[R<=2].sum()/max(norm,1e-10)
 m=dict(center_shift_px=[dx,dy],peak_divide_core=float(center/norm) if norm>0 else 0,within2_divide_core7=float(conc),outer_peak_ratio=float(lone),core_second_moment_px=fwhm_proxy)
 if not (.025<center/norm<.38 and .10<conc<.85 and lone<.20 and 1.0<fwhm_proxy<5.):return None,dict(m,failure='concentration or isolated core')
 return a/norm,m
def stack(stamps):
 A=np.maximum(np.median(stamps,axis=0),0); h=len(A)//2;R=np.hypot(*np.mgrid[-h:h+1,-h:h+1]);A*=np.clip((h-R)/5,0,1);return A/A.sum()
def data_pair(rec, pos,H=79):
 out={}; covs={}
 for B in BANDS:
  a,ok=native_cut(rec[B],*pos,H);out[B]=a;covs[B]=float(ok.mean())
 return out,covs
p=argparse.ArgumentParser();p.add_argument('--target-a',type=Path,required=True);p.add_argument('--target-b',type=Path,required=True);p.add_argument('--assets',type=Path,default=Path('repo-export'));o=p.parse_args();o.assets.mkdir(exist_ok=True)
entries=json.loads(Path('downloads.json').read_text());pairs={}
for e in entries:
 if 'sha256' not in e:continue
 groups=pairs.setdefault(e['label'],{'row':e,'files':{}})
 groups['files'][e['band'].upper()]=Path(e['path'])
nom=(150.100104,2.297094)
accepted={B:[] for B in BANDS}; star_audit={}
for lab,v in pairs.items():
 row,files=v['row'],v['files']
 if row['type']!='Gaia-star' or set(files)!=set(BANDS):continue
 records={};kernels={}
 for b in BANDS:
  data,ok=native_cut(files[b],row['ra'],row['dec'],25)
  ker,test=make_kernel(data,ok);records[b]=test;kernels[b]=ker
 star_audit[lab]=records
 if all(kernels[b] is not None for b in BANDS):
  for b in BANDS:accepted[b].append((lab,kernels[b]))
n=len(accepted['F277W']); assert n>=4,n
K={b:{suffix:stack([k for _,k in seq]) for suffix,seq in [('',s),('_split0',s[::2]),('_split1',s[1::2])]} for b,s in accepted.items()}
rng=np.random.default_rng(81921)
K['F277W']['_reference']=K['F277W'][''];K['F356W']['_reference']=K['F356W']['']
all_stamps=[('COWLS-COSJ100024+021749',dict(zip(BANDS,[o.target_a,o.target_b])),nom,'published comparison lens')]
all_stamps.extend((lab,v['files'],(v['row']['ra'],v['row']['dec']),'catalog-selected galaxy comparison') for lab,v in pairs.items() if v['row']['type']=='galaxy-comparison' and set(v['files'])==set(BANDS))
images=[]; results=[]
for lab,files,pos,role in all_stamps:
 d,coverage=data_pair(files,pos)
 r=dict(id=lab,position=list(pos),role=role,coverage=coverage)
 if min(coverage.values())<.98:
  r['reason']='not enough positive weight and finite science';results.append(r);continue
 results.append(r);r['scores']={}
 # The highlighted locus in the observed long-wave arc is to the upper right on the displayed image.
 # Test a pre-stated image-pixel angular quadrant and radii, not a mass model.
 for suffix in ('','_split0','_split1'):
  s,e1,e2=score(d,K,suffix)
  val,tid=s['joint277356']; dx,dy=bestmap(tid); rr=np.hypot(dx,dy)*.063
  r['scores'][suffix or 'median']=dict(stat=val,x_px=dx,y_px=dy,r_arcsec=float(rr),east_arcsec=float(-.063*dx),north_arcsec=float(.063*dy),upper_right_nominal_ridge_mask=bool(dx>0 and dy>0 and .55<=rr<=1.75))
  if suffix=='':images.append((lab,[d[b] for b in BANDS]+[e1,e2],dx,dy))
st=dict(psf_stars_accepted=[lab for lab,_ in accepted['F277W']],psf_stars_attempted=star_audit,reference_resampling_arcsec=STEP,results=results)
(o.assets/'control-result.json').write_text(json.dumps(st,indent=2)+'\n')
np.savez_compressed('exact-arrays.npz',**{f'{b}{suffix}':a for b,d in K.items() for suffix,a in d.items()},**{f'row-{i}-{j}':im for i,(_,p,*_) in enumerate(images) for j,im in enumerate(p)})
def render(rows,path):
 w=185;height=224; pic=Image.new('RGB',(4*w,len(rows)*height),'#131c25');draw=ImageDraw.Draw(pic)
 for j,(lab,arrays,dx,dy) in enumerate(rows):
  for k,a in enumerate(arrays):
   to=Image.fromarray(stretch_gray(a)[::-1]).resize((w,w),Image.Resampling.BILINEAR).convert('RGB')
   pic.paste(to,(k*w,j*height+19))
   draw.text((k*w+5,j*height+3),['F277W observed','F356W observed','F277W foreground residual','F356W foreground residual'][k],fill='white')
   box=(k*w+w/2+dx*w/64,j*height+19+w/2-dy*w/64)
   draw.rectangle((box[0]-3,box[1]-3,box[0]+3,box[1]+3),outline='#39dcf5',width=1)
  draw.text((5,j*height+207),lab,fill='white')
 pic.save(path,quality=86,optimize=True)
render(images,'all-control-panels.jpg');render(images[:3],o.assets/'control-figure.jpg')
for r in results:print(r)
