"""Test only frozen CANUCS alert 1200095 and five previously recorded neighbors."""
import csv, hashlib, json, warnings, itertools
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord, SkyOffsetFrame
import astropy.units as u
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from scipy.optimize import minimize_scalar
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
warnings.filterwarnings('ignore', category=FITSFixedWarning)
root=Path('..')
previous=root/'gravscope-canucs-0030'
native=root/'gravscope-canucs-2330'/'products'
preflight=root/'gravscope-corpus-2230'/'canucs-preflight'
base='https://archive.stsci.edu/hlsps/canucs/dr1/macs0417/ncf/'
catalog=preflight/'macs0417-ncf-photometry.fits'
ids=[1200095,1214440,1213415,1213414,1210572,1214424]
def sha(p):
 with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def dump(name,d):
 Path(name).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
with fits.open(catalog,checksum=True) as hf:
 a=hf[1].data
 rows=[a[a['SOURCE']==i][0] for i in ids]
 bands=[k[12:] for k in a.names if k.startswith('FLUX_APER03_')]
def val(z):
 if isinstance(z,np.generic): z=z.item()
 return None if isinstance(z,float) and not np.isfinite(z) else z
fields='SOURCE RA DEC Z_ML Z025 Z160 Z500 Z840 Z975 Z_ML_CHI2 NUSEFILT Z_SPEC ID_SPECZ REF_SPECZ Z_Q FLAG_DEBLEND USE_PHOT_APER03 AREA_ISO FLUX_RADIUS'.split()
raw=[{k:val(r[k]) for k in fields} for r in rows]; dump('catalog-rows.json',raw)
cc=SkyCoord([r['RA'] for r in raw]*u.deg,[r['DEC'] for r in raw]*u.deg)
local=cc.transform_to(SkyOffsetFrame(origin=cc[0]))
xy=np.array([local.lon.wrap_at(180*u.deg).arcsec,local.lat.arcsec]).T
phot={}
for i,r in zip(ids,rows):
 phot[i]={b:{'flux':val(r[f'FLUX_APER03_{b}']),'err':val(r[f'FLUXERR_APER03_{b}']),
 'fov_mask':str(r[f'FLAG_FOV_MASTER_{b}']).strip(),'bad_mask':str(r[f'FLAG_BPR_MASTER_{b}']).strip()} for b in bands}
def ok(q):
 return q['flux'] is not None and q['err'] is not None and q['err']>0 and all(len(q[k])>3 and q[k][3]=='0' for k in ('fov_mask','bad_mask'))
with open('apertures.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['source','band','flux_nJy','error_nJy','fov_mask','bad_mask','used'])
 for i in ids:
  for b,q in phot[i].items(): w.writerow([i,b,q['flux'],q['err'],q['fov_mask'],q['bad_mask'],ok(q)])
checks=[]
for i,j in itertools.combinations(range(1,len(ids)),2):
 x,y=xy[[i,j]]
 a,b=ids[i],ids[j]
 d=y-x; n=np.linalg.norm(d)
 ab,dab=[],[]
 for t in bands:
  if ok(phot[a][t]) and ok(phot[b][t]):ab.append(t)
 def calc(bs):
  return [np.asarray([phot[i][k][key] for k in bs]) for i,key in ((a,'flux'),(a,'err'),(b,'flux'),(b,'err'))]
 for t in ('F277W','F335M','F444W'):
  if t in ab: dab.append(t)
 def fit(bs):
  v,dv,w,dw=calc(bs)
  loss=lambda k: float(np.sum((w-k*v)**2/(dw**2+k*k*dv**2)))
  # Grid to bracket candidate minima; avoids assuming unimodality.
  grid=np.r_[0,np.geomspace(1e-4,1000,501)]
  z=[(loss(k),float(k)) for k in (grid[0],grid[-1])]
  for m in range(1,len(grid)-1):
   if loss(grid[m])<=min(loss(grid[m-1]),loss(grid[m+1])):
    r=minimize_scalar(loss,bounds=(grid[m-1],grid[m+1]),method='bounded');z.append((float(r.fun),float(r.x)))
  return min(z)
 chi,k=fit(ab)
 q={'knots':[a,b],'separation_arcsec':float(n),'axis_fraction_of_foreground':float(np.dot(-x,d)/n**2),
    'foreground_perp_arcsec':float(abs(x[0]*d[1]-x[1]*d[0])/n),'bands':ab,'scale_b_over_a':k,
    'diag_loss':chi,'nominal_dof':len(ab)-1,'withheld':{}}
 for t in dab:
  _,kk=fit([p for p in ab if p!=t])
  v,dv,w,dw=(a[0] for a in calc([t]))
  q['withheld'][t]={'observed_b_nJy':float(w),'predicted_b_nJy':float(kk*v),'fixed_scale_pull_diagonal':float((w-kk*v)/np.hypot(dw,kk*dv))}
 checks.append(q)
prism=preflight/'prism.json'
records=json.loads(prism.read_text())['data']
p=SkyCoord([r[3] for r in records]*u.deg,[r[4] for r in records]*u.deg)
matches={}
for i,c in zip(ids,cc):
 ds=c.separation(p).arcsec
 matches[str(i)]=[{'file':records[j][1],'sep_arcsec':float(ds[j]),'adopted_redshift':records[j][22],'grade':records[j][23]} for j in np.flatnonzero(ds<=.25)]
dump('targeted-tests.json',{'catalog_sha256':sha(catalog),'prism_table_sha256':sha(prism),'prism_rows':len(records),
'prism_match_radius_arcsec':.25,'prism_matches':matches,'positions_east_north_arcsec':{i:v.tolist() for i,v in zip(ids,xy)},
'pairs':checks,'caution':'Fixed-aperture diagonal descriptive losses, not calibrated significance; correlated backgrounds, color gradients and differential magnification not fitted. Axis metrics are a simple two-image geometry check, not a lens fit.'})
products={};patches={}; headers={}; pix={}; photos={}
paths={f:next(native.glob(f'*{f}*_v1_sci.fits')) for f in ('f115w','f150w','f277w','f444w')}
paths.update({'matched_'+f:next((previous/'medium').glob(f'*{f}*_v1_bgsub-psfconv-sci.fits')) for f in ('f277w','f335m','f360m')})
paths['segmentation']=previous/'segmentation.fits'
for f in ('f115w','f150w','f277w','f444w'): paths[f+'_rms']=next(native.glob(f'*{f}*_v1_rms.fits'))
for k,v in paths.items():
 with fits.open(v,memmap=True) as ff:
  h=next(q for q in ff if q.header.get('NAXIS')==2);w=WCS(h.header).celestial
  xx,yy=w.world_to_pixel(cc); x0,y0=int(round(xx[0]))-51,int(round(yy[0]))-51
  seg=h.data[y0:y0+103,x0:x0+103].copy()
  if seg.shape!=(103,103): raise ValueError(f'edge {k}')
  patches[k]=seg
  pix[k]=np.array([xx-x0,yy-y0]).T
  hh=w.slice((slice(y0,y0+103),slice(x0,x0+103))).to_header();headers[k]=hh
  if h.header.get('BUNIT'): hh['BUNIT']=h.header['BUNIT']
  gz=Path(str(v)+'.gz')
  name=gz.name if k!='segmentation' else 'hlsp_canucs_jwst_nircam_macs0417-ncf-40mas_multi_v1_segmentation.fits.gz'
  products[k]={'url':base+name,'gzip_sha256':sha(gz),'gzip_bytes':gz.stat().st_size,'pixel_origin_xy':[x0,y0],
  'aperture_center_xy':pix[k].tolist(),'full_percent_finite':float(np.isfinite(seg).mean()*100)}
dump('pixel-products.json',products)
fits.HDUList([fits.PrimaryHDU()]+[fits.ImageHDU(v,header=headers[k],name=k.upper()) for k,v in patches.items()]).writeto('observed-cutouts.fits',overwrite=True,checksum=True)
cats=['f115w','f150w','f277w','f444w','matched_f277w','matched_f335m','matched_f360m','segmentation']
sg=patches['segmentation']; marker=['#ffe65c','#58eaff','#f7acd8','#ff9255','#70f992','#efefef']
fig,axes=plt.subplots(2,4,figsize=(13,6.4),layout='constrained')
for k,ax in zip(cats,axes.flat):
 v=patches[k]
 if k=='segmentation':
  z=np.where(v>0,(v%13)+1,0); ax.imshow(z,cmap='tab20',vmin=0,vmax=19,origin='lower')
 else:
  lo,hi=np.nanpercentile(v,[8,99.8]);ax.imshow(np.arcsinh((v-lo)/max((hi-lo)/25,1e-4)),origin='lower',cmap='gray')
 for n,(i,(x,y),co) in enumerate(zip(ids,pix[k],marker)):
  ax.add_patch(plt.Circle((x,y),.15/.04,fill=False,color=co,lw=.75))
  if k.startswith('matched') and np.max(np.abs(pix[k]-pix['segmentation']))<.01 and np.any(sg==i-1200000):
   ax.contour(sg==i-1200000,levels=[.5],linewidths=.38,colors=[co])
  ax.text(x+4,y+4,str(i)[-4:],fontsize=7,color=co)
 ax.set(title=k.upper(),xlim=(0,102),ylim=(0,102));ax.axis('off')
fig.suptitle('CANUCS ranked alert 1200095 · original 40 mas archive data')
fig.savefig('observed-cutouts.jpg',dpi=138)
