import numpy as np, sys, glob, pathlib, csv, warnings
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
warnings.filterwarnings('ignore')
def read(p):
 h=fits.open(p,memmap=True); a=h[0] if h[0].data is not None else h[1]
 return h,a.data,WCS(a.header).celestial
def stretch(i,s):return np.clip(np.arcsinh(np.maximum(i,0)/s)/np.arcsinh(16),0,1)
def plot(ims, cx,cy, half=80):
 b=np.array(ims[0][cy-half:cy+half+1,cx-half:cx+half+1],dtype=float)
 r=np.array(ims[1][cy-half:cy+half+1,cx-half:cx+half+1],dtype=float)
 g=(b+r)*.5 if len(ims)<3 else np.array(ims[2][cy-half:cy+half+1,cx-half:cx+half+1],dtype=float)
 rgb=np.stack([r,g,b],2);rgb=np.nan_to_num(rgb)
 scale=max(np.percentile(rgb,98.5)/9, np.percentile(np.abs(rgb),60)*2.4,1e-10)
 return Image.fromarray(np.uint8(255*stretch(rgb,scale))[::-1])
def glob1(d,s):return list(d.glob(s))[0]
for folder in sys.argv[1:]:
 d=pathlib.Path(folder); h,t,w=read(glob1(d,'*F150W_drz_sci.fits')); h2,u,w2=read(glob1(d,'*F356W_drz_sci.fits'))
 ims=[t,u]
 if list(d.glob('*F277W_drz_sci.fits')): im3,v,w3=read(glob1(d,'*F277W_drz_sci.fits'));ims.append(v)
 print(folder,t.shape,w.wcs.crval,w.to_header()['CDELT1'],flush=True)
 cat=fits.getdata(glob1(d,'*master.fits'),1)
 x,y=w.world_to_pixel_values(cat['ra'],cat['dec']); npx,npy=t.shape[1],t.shape[0]
 idx=np.nonzero(np.isfinite(x+y))[0]; tree=cKDTree(np.c_[x[idx],y[idx]])
 f=lambda k,b: np.array(cat[k+'_JWST_NIRCAM_MULTIPLE_'+b],float)
 a=f('a_image','F150W'); b=f('b_image','F150W'); theta=f('theta','F150W'); fs=f('f','F150W'); fr=f('f','F356W'); es=f('e','F150W'); er=f('e','F356W')
 if np.nanmax(np.abs(theta))>7: theta=np.deg2rad(theta)
 valid=(x>85)&(x<npx-86)&(y>85)&(y<npy-86)&(cat['flag_detect']>=1)
 frad=f('flux_radius','F150W')
 coh=[];half=79
 yy,xx=np.mgrid[-half:half+1,-half:half+1]; rr=np.hypot(xx,yy); th=np.arctan2(yy,xx); sector=((th+np.pi)*16/(2*np.pi)).astype(int)%16
 for i in np.where(valid & (cat['MAG_AUTO']<26) & (fr>0)&(frad>2.3)&(np.array(cat['class_star'])<.9))[0]:
  cx,cy=round(x[i]),round(y[i])
  rb=np.array(t[cy-half:cy+half+1,cx-half:cx+half+1],float)
  rt=np.array(u[cy-half:cy+half+1,cx-half:cx+half+1],float)
  if np.mean((rb==0)|(rt==0)|~np.isfinite(rb+rt))>.18:continue
  rb=np.nan_to_num(rb);rt=np.nan_to_num(rt)
  Bs=gaussian_filter(rb,1.9);Rs=gaussian_filter(rt,.8)
  core=rr<8; scale=np.clip(np.sum(Bs[core])/max(np.sum(Rs[core]),1e-10),.025,5.)
  color=Bs-scale*Rs
  bg=color[(rr>55)&(rr<72)]; sig=max(np.median(np.abs(bg-np.median(bg)))*1.4826,1e-9)
  bs=[]
  for r0 in (10,14,19,25,33,43,55):
   ann=(rr>=r0)&(rr<r0*1.35)
   vv=color[ann]; med=np.median(vv)
   # broad ring preserves baseline against background but penalize radially recurring texture
   ss=np.maximum((vv-max(med,np.median(bg)))/sig,0)
   cscore=np.bincount(sector[ann],weights=np.clip(ss-1.7,0,10),minlength=16)/np.bincount(sector[ann],minlength=16).clip(1)
   sm=cscore+np.roll(cscore,1)
   opp=np.roll(sm,8); bs.append(np.max(np.minimum(sm,opp))+.3*np.max(sm))
  ns=idx[tree.query_ball_point((x[i],y[i]),69)]
  radi=np.hypot(x[ns]-x[i],y[ns]-y[i]); ns=ns[(radi>=9)&(fs[ns]>5*es[ns])&(fs[ns]>0)&(fr[ns]>0)&(a[ns]>b[ns]) & (b[ns]>0)]
  phi=np.arctan2(y[ns]-y[i],x[ns]-x[i]); rad=np.hypot(y[ns]-y[i],x[ns]-x[i])
  tan=-np.cos(2*(theta[ns]-phi)); elong=np.maximum(0,1-b[ns]/a[ns])
  red=np.log(np.clip(fr[ns]/fs[ns],.01,100)); lensred=np.log(np.clip(fr[i]/max(fs[i],1e-30),.01,100))
  bluer=np.clip(.5+lensred-red,.05,2)
  tang=np.clip((tan+.2)/1.2,0,1)*elong*bluer
  s1=np.max(tang,initial=0)
  s2=0
  if len(ns)>1:
   cos=np.cos(phi[:,None]-phi[None,:])
   weights=((1-cos)/2)**3*np.exp(-.7*np.abs(np.log(rad[:,None]/rad[None,:]))-2*np.abs(red[:,None]-red[None,:]))
   s2=np.max((.18+np.sqrt(tang[:,None]*tang[None,:]))*weights*np.sqrt(bluer[:,None]*bluer[None,:]))
  val=max(bs)*.7+4.25*s1+4*s2
  coh.append((val,int(cat['id'][i]),float(cat['ra'][i]),float(cat['dec'][i]),cx,cy,float(cat['MAG_AUTO'][i]),float(max(bs)),float(s1),float(s2)))
 coh.sort(reverse=True);print(folder,'screened',len(coh),'top',coh[:2],flush=True)
 with open(d/'ranking.csv','w') as s:
  z=csv.writer(s);z.writerow(['score','id','ra','dec','x','y','mag','arcpix','arcobj','pair']);z.writerows(coh)
 # top ranked every field. Reject cutouts only after inspecting them.
 for j in range(0,min(len(coh),108),36):
  page=Image.new('RGB',(6*172,6*187),(21,21,21));draw=ImageDraw.Draw(page)
  for k,row in enumerate(coh[j:j+36]):
   val,i,ra,de,cx,cy,mag,*_=row; ox=k%6*172;oy=k//6*187
   page.paste(plot(ims,cx,cy,80),(ox,oy))
   draw.text((ox+1,oy+164),f'{j+k+1}  ID {i}   {val:.1f}',fill='white')
  page.save(d/f'sheet{j//36}.jpg',quality=92)
