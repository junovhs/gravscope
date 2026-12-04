"""One-cluster test; frozen literature anchors, size/mag-matched unlabeled objects."""
from pathlib import Path
import sys,json,warnings
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import astropy.units as u
from PIL import Image,ImageDraw
from helpers_only import sha,compose,count
warnings.filterwarnings('ignore',category=FITSFixedWarning)
A=[('ID14',64.034084,-24.066743,'published_positive'),('ID16',64.032442,-24.068485,'published_positive'),
   ('CRG',64.04629166666667,-24.09025,'ambiguous_lookalike')]
B=['f277w','f356w','f444w']
cat=Path('macs0416-phot.fits')
archive='https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/clu/hlsp_canucs_jwst-hst_multi_macs0416-clu_multi_v1_photometry-cat.fits.gz'
d=fits.getdata(cat,1)
f=np.asarray(d['FLUX_APER03_F277W'],float);r=np.asarray(d['FLUX_RADIUS'],float)
ra=np.asarray(d['RA']);dec=np.asarray(d['DEC'])
cv=SkyCoord(ra*u.deg,dec*u.deg)
s0=SkyCoord([a[1] for a in A]*u.deg,[a[2] for a in A]*u.deg);seps=s0[:,None].separation(cv[None,:]).arcsec
ok=np.isfinite(f)&(f>0)&np.isfinite(r)&(r>0)&d['USE_PHOT_APER03']&~d['FLAG_POINTSRC']&~d['FLAG_EXCLUDE']&~d['FLAG_BCG']
def rec(k):
 return {'catalog_source':int(d['SOURCE'][k]),'RA':float(ra[k]),'DEC':float(dec[k]),
  'f277w_nJy':float(f[k]),'f277w_0p3_abmag':float(31.4-2.5*np.log10(f[k])),
  'native_catalog_radius_arcsec':float(r[k]) if np.isfinite(r[k]) else None,'catalog_zspec':float(d['Z_SPEC'][k]) if d['Z_SPEC'][k]>0 else None}
product={}; planes=[]
for b in B:
 p=next(Path('orig').glob(f'*{b}_i2d.fits'))
 stat=p.with_suffix('.http').read_text().split()
 if len(stat)<3 or stat[0]!='200' or int(stat[1])!=p.stat().st_size or p.stat().st_size%2880:raise ValueError(f'incomplete {p}')
 ff=fits.open(p,memmap=True);h=ff['SCI'];g=ff['WHT']
 assert ff[0].header['FILTER'].lower()==b and h.shape==g.shape
 w=WCS(h.header).celestial;v=WCS(g.header).celestial if g.header.get('CTYPE1') else w
 product[b]={'basename':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'url':stat[2],
 'cal_ver':ff[0].header.get('CAL_VER'),'shape':list(h.shape),'sci_units':h.header.get('BUNIT'),
 'wcs_arcsec_per_pixel':(np.linalg.norm(w.pixel_scale_matrix,axis=0)*3600).tolist(),'wht_uses_sci_wcs':w is v}
 planes.append((ff,h.data,g.data,w,v))
Path('test').mkdir(exist_ok=True)
items=[];result={};used=list(s0); imgs={}
for idx,(name,ax,ay,role) in enumerate(A):
 z=int(np.argmin(seps[idx]));assert seps[idx,z]<.5 and f[z]>0
 rr=rec(z); o=rr|{'RA':ax,'DEC':ay}
 raw=np.flatnonzero(ok&(seps[idx]>=7)&(seps[idx]<=45)&(seps.min(axis=0)>=7))
 ds=2.5*np.abs(np.log10(f[raw]/f[z]))+ (2*np.abs(np.log(r[raw]/r[z])) if np.isfinite(r[z]) and r[z]>0 else 0)
 ranks=raw[np.argsort(ds,kind='stable')]; exclusions={'near_other_cutout':0,'incomplete_pixel_coverage':0}; n=0
 for k in np.r_[-1,ranks]:
  v=o if k<0 else rec(k)
  c=SkyCoord(v['RA']*u.deg,v['DEC']*u.deg)
  if k>=0 and any(c.separation(u0).arcsec<6 for u0 in used):
   exclusions['near_other_cutout']+=1;continue
  obs=[count(v,None,'square',v['RA'],v['DEC'],s,w,W,V) for _,s,w,W,V in planes]
  qual=[q for q,_ in obs]
  if not all(q['all_valid'] for q in qual):
   if k<0:raise ValueError((v,qual))
   exclusions['incomplete_pixel_coverage']+=1;continue
  x=compose([a for _,a in obs]);kname=f'{name}-anchor.png' if k<0 else f'{name}-{v["catalog_source"]}.png'
  pimg=Path('test')/kname;x.save(pimg);imgs[kname]=x
  items.append(v|{'group':name,'filename':kname,'role':role if k<0 else 'unlabeled_catalog_comparison',
                 'coverage':qual,'sha256':sha(pimg),'separation_from_anchor_arcsec':0. if k<0 else float(seps[idx,k])})
  if k>=0:used.append(c);n+=1
  if n==9:break
 if n!=9:raise ValueError((name,n,exclusions))
 result[name]={'reference':rr,'reference_offset_arcsec':float(seps[idx,z]),'prequalified_comparators':int(len(raw)),'selection_exclusions':exclusions}
data={'bands':B,'width_arcsec':3.78,'grid':224,'same_association':'jw01176-o212_t009','products':product,
   'catalog_url':archive,'catalog_gzip_sha256':sha('macs0416-phot.fits.gz'),'catalog_rows':len(d),'groups':result,'inputs':items}
p=Path('frozen-inputs.json');p.write_text(json.dumps(data,indent=2)+'\n');Path('frozen-inputs.sha256').write_text(sha(p)+'  '+p.name+'\n')
m=Image.new('RGB',(6*150,5*165),(15,16,26));dr=ImageDraw.Draw(m)
for i,row in enumerate(items):
 x,y=i%6*150,i//6*165
 m.paste(imgs[row['filename']].resize((144,144)),(x+3,y+2));dr.text((x+3,y+147),row['filename'][:-4],fill='white')
m.save('native-review.jpg',quality=91)
print(result,sha(p))
