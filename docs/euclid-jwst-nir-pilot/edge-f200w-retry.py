import concurrent.futures as cf, json, hashlib, warnings
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np
from scipy.ndimage import map_coordinates, shift
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
from astropy.visualization import ImageNormalize,AsinhStretch
warnings.filterwarnings('ignore',category=FITSFixedWarning)
import importlib.util
s=importlib.util.spec_from_file_location("h","published-edge-helper.py");h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
data=json.load(open('edge-all-receipts.json'))
ra,dec=65.2106455063,-54.849091604
targets=[o for o in data if (o['band']=='F200W' and 'file' in o)]
dt={-32:'>f4',32:'>i4',16:'>i2'}
def read_exts(o):
 try:
  path=o['file'];url=o["url"].replace("stpubdata.s3.us-east-1.amazonaws.com","stpubdata.s3.amazonaws.com");pre=h.get_range(url,0,115199);hp,o1=h.hh(pre,0); hs,s=h.hh(pre,o1)
  if hs.get('EXTNAME')!='SCI' or hs['NAXIS']!=2:raise ValueError('unexpected first extension')
  nx,ny=hs['NAXIS1'],hs['NAXIS2'];W=WCS(hs).celestial; x,y=W.world_to_pixel_values(ra,dec)
  x,y=int(round(float(x))),int(round(float(y))); radius=105
  xa,xb=max(0,x-radius),min(nx,x+radius+1); ya,yb=max(0,y-radius),min(ny,y+radius+1)
  out=[]; ranges=[[0,115199]]
  m=(nx,ny)
  for k in range(6):
   name=hs.get('EXTNAME','')
   bit=hs['BITPIX']; nn=hs['NAXIS']; shape=[int(hs['NAXIS'+str(i+1)]) for i in range(nn)]
   block=abs(bit)//8; rawsize=int(np.prod(shape)+hs.get('PCOUNT',0))*block*hs.get('GCOUNT',1)
   if name in ('SCI','ERR','DQ'):
    if tuple(shape)!=m:raise ValueError((name,shape,m))
    l=s+block*(ya*nx+xa); r=s+block*((yb-1)*nx+xb)-1
    raw=h.get_range(url,l,r); ranges.append([l,r]); a=np.ndarray((yb-ya,xb-xa),dtype=dt[bit],buffer=raw,strides=(nx*block,block)).copy()
    if hs.get('BZERO',0)!=0 or hs.get('BSCALE',1)!=1:a=a.astype(np.int64)*hs.get('BSCALE',1)+hs.get('BZERO',0)
    np.savez_compressed(f'{o["id"]}-{name}.npz',pixels=a)
    out.append((name,a))
   if {q for q,_ in out}=={'SCI','ERR','DQ'}:break
   hp=s+((rawsize+2879)//2880)*2880
   headerblock=h.get_range(url,hp,hp+28799); ranges.append([hp,hp+28799])
   hs,b=h.hh(headerblock,0);s=hp+b
  dat=dict(out)
  if len(dat)<3:raise ValueError('ERR/DQ missing')
  W=W[ya:yb,xa:xb]
  scl=(np.sqrt((W.pixel_scale_matrix**2).sum(axis=0))*3600).tolist()
  return dat, W,dict(o,extra_ranges=ranges,extra_range_url=url,edge_fits_native_bounds=[xa,xb,ya,yb],sample_scale=scl)
 except Exception as e:return None,None,dict(o,error_dq=repr(e))
with cf.ThreadPoolExecutor(max_workers=4) as ex: rows=list(ex.map(read_exts,targets))
both=[x for x in rows if x[0] is not None];D=[r for _,_,r in rows]
Path('edge-f200w-dq-retry-receipts.json').write_text(json.dumps(D,indent=2)+'\n')
if not both:raise RuntimeError(D)
t=np.linspace(2.5,-2.5,163);ex,ey=np.meshgrid(t,t[::-1]);mask2=(ex**2+ey**2)<=4;sw=mask2&(ex<-.25)&(ey<-.25)&(ex*ex+ey*ey>.36)
scenes=[]; alldata=[]
for a,w,o in both:
 x,y=w.world_to_pixel_values(ra+ex/(3600*np.cos(np.radians(dec))),dec+ey/3600)
 err=map_coordinates(a['ERR'].astype(float),[y,x],order=0,mode='constant',cval=np.nan)
 flg=map_coordinates(a['DQ'],[y,x],order=0,mode='constant',cval=1)
 raw=map_coordinates(a['SCI'].astype(float),[y,x],order=1,mode='constant',cval=np.nan); near=map_coordinates(a['SCI'].astype(float),[y,x],order=0,mode='constant',cval=np.nan)
 good=np.isfinite(raw)&np.isfinite(near)&(near!=0)&np.isfinite(err)&(err>0)&((flg&15)==0)
 sky=(ex*ex+ey*ey>3.2)&good
 bg=np.nanmedian(raw[sky]); img=np.where(good,raw-bg,np.nan); weight=np.where(good,1/np.maximum(err,1e-30)**2,0.)
 scenes.append(img);alldata.append((img,weight,good))
V,W,G=map(np.array,zip(*alldata))
num=np.nansum(V*W,axis=0); den=np.sum(W,axis=0);comb=np.where(den>0,num/np.maximum(den,1e-30),np.nan)
N=G.sum(axis=0); np.savez_compressed('edge-f200w-modelgrid.npz',science=V,weight=W,valid=G,stack=comb,coverage=N,east=ex,north=ey)
o=dict(qualified_dithers=len(both),valid_circle_any=float((N[mask2]>0).mean()),valid_sw_any=float((N[sw]>0).mean()),valid_sw_two=float((N[sw]>=2).mean()),valid_sw_four=float((N[sw]==4).mean()))
Path('edge-f200w-dq-summary.json').write_text(json.dumps(o,indent=2)+'\n');print(o)
fig,axs=plt.subplots(1,len(scenes)+2,figsize=(14,2.6),layout='constrained')
for j,(v,a) in enumerate(zip([*scenes,comb,N],axs)):
 if j==len(scenes)+1:
  k=a.imshow(v,origin='lower',extent=[2.5,-2.5,-2.5,2.5],vmin=0,vmax=len(scenes),cmap='viridis')
  a.set_title('Usable exposures');fig.colorbar(k,ax=a,fraction=.045)
 else:
  nv=v[np.isfinite(v)&(ex*ex+ey*ey<3.5)];sigma=1.4826*np.median(np.abs(nv-np.median(nv)));lim=max(3*sigma,np.percentile(nv,97));a.imshow(v,origin='lower',extent=[2.5,-2.5,-2.5,2.5],cmap='gray',norm=ImageNormalize(vmin=-3*sigma,vmax=lim,stretch=AsinhStretch(a=.12)))
  a.set_title(f'F200W exposure {j+1}' if j<len(scenes) else 'F200W weighted stack')
 a.set_aspect('equal');a.scatter(0,0,s=15,color='#75fff0',marker='+');a.set_xticks([2,0,-2]);a.set_yticks([-2,0,2]);a.set_xlabel('East [″]'); 
axs[0].set_ylabel('North [″]');fig.savefig('edge-f200w-dq-inspect.jpg',dpi=145);plt.close(fig)
