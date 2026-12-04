"""Four-filter detector-support audit; no object ranking or lens detection."""
from pathlib import Path
import csv,json,hashlib
from collections import Counter
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw

PRODUCT=Path("products")
ROOT="https://archive.stsci.edu/hlsps/canucs/dr1/macs0417/ncf/"
BANDS=("f115w","f150w","f277w","f444w")
WIDTH=3.78
N=224
A=(.27,.25,.23,.25)
def load(b,k):
 fn=f"hlsp_canucs_jwst_nircam_macs0417-ncf-40mas_{b}_v1_{k}.fits"
 p=PRODUCT/fn
 h=fits.open(p,memmap=True)
 hd=next(x for x in h if x.header.get("NAXIS")==2)
 return p,h,hd.data,WCS(hd.header).celestial,hd.header
def hashfile(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def count(a,w,n,ra,dec,s,r,sw,rw):
 if n=="circle3":
  y,x=np.mgrid[-38:39,-38:39]
  keep=x*x+y*y<=(1.5/.04)**2
  world=ra-x[keep]*.04/3600/np.cos(np.deg2rad(dec)),dec+y[keep]*.04/3600
 else:
  y,x=np.indices((N,N),dtype=float)
  v=WCS(naxis=2);v.wcs.crpix=[112.5,112.5];v.wcs.cdelt=[-WIDTH/N/3600,WIDTH/N/3600]
  v.wcs.crval=[ra,dec];v.wcs.ctype=["RA---TAN","DEC--TAN"]
  world=v.pixel_to_world_values(x,y)
 sx,sy=sw.world_to_pixel_values(*world);rx,ry=rw.world_to_pixel_values(*world)
 match=float(np.nanmax(np.hypot(sx-rx,sy-ry)))
 if match>.001: raise ValueError(f"Unaligned SCI/RMS grids offset={match}")
 m=np.ones(sx.shape,dtype=bool)
 reasons=Counter()
 for qx,qy in ((np.floor,np.floor),(np.floor,np.ceil),(np.ceil,np.floor),(np.ceil,np.ceil)):
  ix=qx(sx).astype(int);iy=qy(sy).astype(int)
  irx=qx(rx).astype(int);iry=qy(ry).astype(int)
  bounds=(ix>=0)&(iy>=0)&(ix<s.shape[1])&(iy<s.shape[0])&(irx>=0)&(iry>=0)&(irx<r.shape[1])&(iry<r.shape[0])
  ok=np.zeros_like(bounds)
  ok[bounds]=np.isfinite(s[iy[bounds],ix[bounds]])&np.isfinite(r[iry[bounds],irx[bounds]])&(r[iry[bounds],irx[bounds]]>0)
  m &= ok
  reasons['neighbor_outside']+=int((~bounds).sum())
  reasons['neighbor_invalid_sci_or_rms_inbounds']+=int((bounds&~ok).sum())
 data=None
 if n=="square" and m.all():
  x0=int(np.floor(sx.min()));y0=int(np.floor(sy.min()))
  x1=int(np.ceil(sx.max()))+1;y1=int(np.ceil(sy.max()))+1
  data=map_coordinates(np.array(s[y0:y1,x0:x1]),[sy-y0,sx-x0],order=1,mode="constant",cval=np.nan)
  if not np.isfinite(data).all():raise ValueError("inconsistent mapped support")
 return {"valid":int(m.sum()),"total":m.size,"neighbor_failures":dict(reasons),
         "all_valid":bool(m.all()),"max_sci_rms_grid_difference_px":match},data
def composite(seq):
 out=[]
 for a,alpha in zip(seq,A):
  lo,hi=np.percentile(a,(2,99.8))
  if not hi>lo: return None
  x=np.clip((a-lo)/(hi-lo),0,1);u=np.clip(x.mean(),1e-6,1-1e-6)
  m=u*(1-alpha)/(u*(1-2*alpha)+alpha)
  out.append((m-1)*x/((2*m-1)*x-m))
 a,b,c,d=out
 v=np.clip(np.stack([.7*a+.3*b,.5*b+.5*c,.3*c+.7*d],axis=-1),0,1)
 return Image.fromarray(np.rint(v*255).astype(np.uint8)[::-1])
def main():
 maps={};inventory={}
 for b in BANDS:
  maps[b]=[load(b,k) for k in ("sci","rms")]
  for k,(p,h,img,w,hd) in zip(("sci","rms"),maps[b]):
   z=Path(str(p)+".gz")
   inventory[p.name]={"source":ROOT+z.name,"archive_sha256":hashfile(z),"decoded_bytes":p.stat().st_size,
                       "shape":list(img.shape),"pixel_scale_arcsec":(np.linalg.norm(w.pixel_scale_matrix,axis=0)*3600).tolist(),
                       "bunit":hd.get("BUNIT")}
  p=PRODUCT/f"hlsp_canucs_jwst_nircam_macs0417-ncf-40mas_{b}_v1_psf.fits"
  if p.exists():
   with fits.open(p) as f:
    a=next(h.data for h in f if h.header.get("NAXIS")==2)
    inventory[p.name]={"source":ROOT+p.name+".gz","archive_sha256":hashfile(Path(str(p)+".gz")),
                      "shape":list(a.shape),"finite":bool(np.isfinite(a).all()),"sum":float(np.sum(a))}
 rows=list(csv.DictReader(open("anchors.csv")));res=[];cache={}
 Path("rgb").mkdir(exist_ok=True)
 for x in rows:
  ra,dec=float(x['ra_icrs_deg']),float(x['dec_icrs_deg'])
  audit={"anchor":x,"four_bands":{}}
  planes=[]
  for b,((_,_,s,sw,_),(_,_,r,rw,_)) in maps.items():
   s3,_=count(x,b,"circle3",ra,dec,s,r,sw,rw)
   sq,dat=count(x,b,"square",ra,dec,s,r,sw,rw)
   audit["four_bands"][b]={"circle3":s3,"square":sq}
   if dat is not None:planes.append(dat)
  cflag=x["unflagged_3_arcsec_aperture_four_bands"]=="True"
  circle=all(a["circle3"]["all_valid"] for a in audit["four_bands"].values())
  sq=all(a["square"]["all_valid"] for a in audit["four_bands"].values())
  audit.update(catalog_aperture_ok=cflag,pixel_circle_3arcsec_ok=circle,pixel_square_3p78arcsec_ok=sq,role="unlabeled_spectroscopic_context_only")
  if sq:
   im=composite(planes)
   if im is not None:
    p=Path("rgb")/(x["source"]+".png");im.save(p);audit["image"]=p.name;audit["sha256"]=hashfile(p);cache[x["source"]]=im
  res.append(audit)
 summary={}
 for label,subset in {"all_positive_redshifts":res,
    "previously_qualified_65":[r for r in res if r["anchor"]["secure_paper_rule"]=="True" and r["anchor"]["not_catalog_excluded"]=="True" and r["catalog_aperture_ok"]]}.items():
  summary[label]={"inspected":len(subset),"circle3_pass":sum(r["pixel_circle_3arcsec_ok"] for r in subset),
                  "square_pass":sum(r["pixel_square_3p78arcsec_ok"] for r in subset),
                  "square_fail_per_band":{b:sum(not r["four_bands"][b]["square"]["all_valid"] for r in subset) for b in BANDS}}
 Path("native-coverage.json").write_text(json.dumps({"summary":summary,"products":inventory,"sources":res},indent=2)+"\n")
 with open("native-coverage.csv","w",newline="") as f:
  w=csv.writer(f);w.writerow(["source","zspec","catalog_3arcsec_ok","native_circle_3arcsec_ok","square_3p78arcsec_ok","f115w","f150w","f277w","f444w","rgb_png_sha256"])
  for r in res:w.writerow([r["anchor"]["source"],r["anchor"]["z_spec"],r["catalog_aperture_ok"],r["pixel_circle_3arcsec_ok"],
    r["pixel_square_3p78arcsec_ok"],*(r["four_bands"][b]["square"]["valid"] for b in BANDS),r.get("sha256","")])
 pick=sorted(cache,key=lambda s:hashlib.sha256(("canucs-2330-review:"+s).encode()).hexdigest())[:11]
 if "1202834" in cache and "1202834" not in pick:pick.append("1202834")
 preview=Image.new("RGB",(664,186*((len(pick)+3)//4)),(15,16,26));d=ImageDraw.Draw(preview)
 for i,k in enumerate(pick):
  x,y=(i%4)*166,(i//4)*186;preview.paste(cache[k].resize((152,152)),(x+7,y+4));d.text((x+7,y+162),k,fill=(240,240,248))
 preview.save("native-overlay-review.jpg",quality=92,optimize=True)
 print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
