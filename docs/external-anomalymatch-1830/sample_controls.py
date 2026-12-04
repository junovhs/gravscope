'''Build the predeclared independent PEARLS controls. No detector or morphology ranker.'''
import csv, hashlib, json, os, subprocess, sys, concurrent.futures, urllib.parse
from pathlib import Path
from math import cos,pi
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import astropy.units as u
sys.path.insert(0,str(Path('../external-1730').resolve()))
from prepare import sample,render
bands=['F115W','F150W','F277W','F444W']
s=[('PEARLS-J172312','17:23:11.93','+65:50:14.32','fresh_positive'),('PEARLS-J172244','17:22:43.90','+65:56:22.97','fresh_positive'),('PEARLS-J172340','17:23:39.60','+65:49:35.75','fresh_positive'),('PEARLS-J172243','17:22:42.68','+65:43:38.02','host_starburst'),('PEARLS-J172245','17:22:45.26','+65:54:41.96','host_starburst'),('PEARLS-J172239','17:22:38.98','+65:51:43.16','opened_regression'),('SPT0418-47','04:18:39.67','-47:51:52.50','red_ring_transfer'),('PEARLS-spike-172233','17:22:33.16','+65:47:53.66','exclusion_only'),('PEARLS-overlap-172253','17:22:53.14','+65:48:47.42','exclusion_only')]
special=[]
for id,ra,dec,g in s:
 c=SkyCoord(ra,dec,unit=(u.hourangle,u.deg))
 special.append(dict(id=id,ra=c.ra.deg,dec=c.dec.deg,group=g))
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rng=np.random.default_rng(1830)
url0='https://grizli-cutout.herokuapp.com/thumb?'
def fetch_render(row):
 row=dict(row)
 p=Path('fits')/(row['id']+'.fits')
 url=url0+urllib.parse.urlencode(dict(ra=f"{row['ra']:.12f}",dec=f"{row['dec']:.12f}",size=4,filters='f115w-clear,f150w-clear,f277w-clear,f444w-clear',output='fits_weight'))
 row['url']=url
 if not p.exists() or p.stat().st_size<20000:
  z=subprocess.run(['curl','-4sSL','--retry','1','--retry-delay','1','--max-time','24',url,'-o',str(p),'-w','%{http_code} %{size_download}'],capture_output=True,text=True)
  row['http']=z.stdout; row['curl_exit']=z.returncode
 else:row['http']='local cached FITS'
 try:
  row['fits_sha256']=sha(p)
  with fits.open(p) as hd:
   g={(h.header.get('FILTER','').split('-')[0],h.header.get('EXTVER')):h for h in hd}
   dd=[sample(g[b,'SCI'].data,g[b,'WHT'].data,WCS(g[b,'SCI'].header),WCS(g[b,'WHT'].header),row['ra'],row['dec'],126,.03) for b in bands]
   row['wcs_reference_ra']=[g[b,'SCI'].header.get('CRVAL1') for b in bands]
   row['scale_deg']=[float(WCS(g[b,'SCI'].header).proj_plane_pixel_scales()[0].value) for b in bands]
   row['sci_wht_source']=[{a:g[b,'SCI'].header[a] for a in ('FILENAME','ORIGIN','TELESCOP','INSTRUME','MOSAIC','BUNIT','NDRIZIM') if a in g[b,'SCI'].header} for b in bands]
  jj=Path('test')/(row['id']+'.jpg')
  render(dd,str(jj));row['jpeg_sha256']=sha(jj);row['accepted']=True
 except Exception as e:
  row['accepted']=False;row['error']=repr(e)
 print(row['id'],row.get('http'),row['accepted'],row.get('error',''),flush=True)
 return row
def sep(ra,dec,x,y):
 return np.hypot((ra-x)*np.cos((dec+y)/2*np.pi/180),dec-y)*3600
def prep(catpath):
 os.makedirs('fits',exist_ok=True);os.makedirs('test',exist_ok=True)
 path=Path(catpath)
 C=fits.getdata(path,1)
 ra=np.array(C['ra'],float);dec=np.array(C['dec'],float)
 # Grizli public photometry uses fnu in uJy; use same catalog flux definition for cases and comparators.
 fkey='f444w_flux_aper_2'
 assert str(C.columns[fkey].unit).lower()=='ujy',C.columns[fkey].unit
 flux=np.array(C[fkey],float)
 good=np.isfinite(ra)&np.isfinite(dec)&np.isfinite(flux)&(flux>0)
 area_name=next((k for k in ('isoarea_image','isoarea_image_det','area_iso','npix') if k in C.names),None)
 if area_name:good&=np.array(C[area_name],float)>=np.pi*(12/3.5)**2
 idname=next(k for k in ('id','number','NUMBER','ID') if k in C.names)
 mag=np.full(len(C),np.nan);mag[good]=23.9-2.5*np.log10(flux[good])
 ds=np.stack([sep(ra,dec,r['ra'],r['dec']) for r in special if r['group']!='red_ring_transfer'])
 good&=np.min(ds,axis=0)>=8
 new=[]
 for i,row in enumerate(special[:3]):
  d=ds[i]
  q=int(np.nanargmin(d+np.where(np.isfinite(flux)&(flux>0),0,np.inf)))
  mm=float(23.9-2.5*np.log10(flux[q]))
  row['nearest_phot_id']=int(C[idname][q]);row['nearest_phot_sep_arcsec']=float(d[q]);row['nearest_f444w_mag_ab']=mm
  assert d[q] <= 0.8, (row['id'],float(d[q]))
  eligible=np.flatnonzero(good&(d<=120)&(np.abs(mag-mm)<=1))
  used_radius,used_mag=120,1
  if len(eligible)<23:
   used_radius,used_mag=180,1.5
   eligible=np.flatnonzero(good&(d<=used_radius)&(np.abs(mag-mm)<=used_mag))
  row['matching_radius_limit_arcsec']=used_radius;row['matching_mag_limit']=used_mag
  subset=[]
  for j in rng.permutation(eligible):
   p=dict(id='DJA-NEP-'+str(int(C[idname][j])),ra=float(ra[j]),dec=float(dec[j]),group='nominal',stratum=row['id'],f444w_mag_ab=float(mag[j]),sep_arcsec=float(d[j]))
   if any(sep(p['ra'],p['dec'],x['ra'],x['dec'])<8 for x in new+subset):continue
   subset.append(p)
   if len(subset)>=23:break
  new.extend(subset)
 # Target 14, 13, 13 matched images. Reserves chosen in advance and used only on acquisition/footprint rejection.
 ordered=[r for r in special if r['group']!='exclusion_only']+new
 with concurrent.futures.ThreadPoolExecutor(8) as e: result=list(e.map(fetch_render,ordered))
 kept=[]; count={}
 for r in result:
  take=r['accepted']
  if r['group']=='nominal':
   k=r['stratum'];cap=14 if k==special[0]['id'] else 13
   take=take and count.get(k,0)<cap
   count[k]=count.get(k,0)+int(take)
  if take:kept.append(r)
  elif r['accepted']:(Path('test')/(r['id']+'.jpg')).unlink()
  r['inference_included']=bool(take)
 data=dict(catalog=str(path),catalog_sha256=sha(path),flux_column=fkey,catalog_rows=len(C),comparators_per_stratum=count,items=result)
 Path('inputs.json').write_text(json.dumps(data,indent=2)+'\n')
 print('accepted',len(kept),'comparators',count,flush=True)
if __name__=='__main__':prep(sys.argv[1])

