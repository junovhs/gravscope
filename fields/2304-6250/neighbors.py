from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
import csv,json,numpy as np
C=fits.getdata('catalog.fits',1); co=SkyCoord(C['ra'].astype('float64'),C['dec'].astype('float64'),unit='deg')
I={int(k):j for j,k in enumerate(C['id'])}
Z={int(t['id']):t for t in Table.read('redshifts.zout',format='ascii.commented_header')}
targets=(25548,22812,31801)
B=['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W']
def sn(j):
 a=np.array([[C[j][f'{s}_JWST_NIRCAM_MULTIPLE_{b}'] for b in B] for s in ('flux_aper_1','fluxerr_aper_1')])
 return np.divide(a[0],a[1],out=np.full(8,np.nan),where=a[1]>0)
def props(j):
 t=C[j];o=int(t['id']); z=Z[o]
 return [o,float(t['ra']),float(t['dec']),float(t['MAG_AUTO']),z['z_spec'],z['z_a'],z['l68'],z['u68'],z['l95'],z['u95'],*sn(j)]
rows=[];geom=[]
for o in targets:
 a=I[o]; sep=co[a].separation(co).arcsec
 js=np.argsort(sep)
 for j in js:
  if sep[j]>5:break
  rows.append([o,float(sep[j]),*props(j)])
 for j in js:
  if sep[j]>3.15:break
  if j==a or C[j]['MAG_AUTO']>28 or Z[int(C[j]['id'])]['z_a']>=4.:continue
  h=co[j];ha=h.separation(co).arcsec;phi=h.position_angle(co).degree;angle=np.abs((phi-phi[a]+180)%360-180)
  for v in np.argsort(ha):
   if ha[v]>3.2:break
   if v in [j,a] or angle[v]<120:continue
   geom.append([o,int(C[j]['id']),float(C[j]['MAG_AUTO']),float(Z[int(C[j]['id'])]['z_a']),float(sep[j]),float(angle[v]),float(ha[v]),*props(v)])
cols='neighbor_id ra_deg dec_deg MAG_AUTO spec_z photo_z l68 u68 l95 u95'.split()+[f'sn_{b}' for b in B]
for f,h,r in [('neighbors.tsv',['anchor','separation_arcsec']+cols,rows),('potential-counterimages.tsv','anchor host host_mag host_photoz anchor_host_sep opening_angle_deg neighbor_host_sep'.split()+cols,geom)]:
 with open(f,'w') as fp:
  w=csv.writer(fp,delimiter='\t');w.writerow(h);w.writerows(r)
