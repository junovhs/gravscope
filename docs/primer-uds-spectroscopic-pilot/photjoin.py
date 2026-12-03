import csv, json
from pathlib import Path
from astropy.io import fits
import numpy as np
D=fits.getdata('in/minerva-phot.fits'); Z=fits.getdata('in/minerva-eazy.fits')
zidx={int(i):k for k,i in enumerate(Z['id'])}
def csvwrite(path, rows):
 if not rows:return
 with open(path,'w',newline='') as h:
  w=csv.DictWriter(h,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def sv(v):
 v=v.item() if hasattr(v,'item') else v
 return v if not isinstance(v,float) or np.isfinite(v) else None
bands='f090w f115w f150w f200w f277w f356w f410m f444w'.split()
pa, pd=np.deg2rad(D['ra']),np.deg2rad(D['dec'])
N=[]
for a in csv.DictReader(open('in/anchors.csv')):
 ra,dec=np.deg2rad([float(a['ra']),float(a['dec'])])
 u=np.sin((pd-dec)/2)**2+np.cos(pd)*np.cos(dec)*np.sin((pa-ra)/2)**2
 sep=np.rad2deg(2*np.arcsin(np.sqrt(u)))*3600
 js=np.flatnonzero(sep<=5)
 t=[]
 for j in js[np.argsort(sep[js])]:
  if int(D['id'][j]) not in zidx:continue
  z=zidx[int(D['id'][j])]
  r=dict(anchor=a['id'],anchor_z=float(a['z']),sep_arcsec=float(sep[j]),**{k:sv(D[k][j]) for k in ['id','ra','dec','z_spec','use_phot','flag_star','flag_artifact','flag_kron','flux_radius']+[f'{v}_{b}' for b in bands for v in ['f','e','w']]})
  r.update({k:sv(Z[k][z]) for k in ['z_phot','z025','z160','z500','z840','z975','z_phot_chi2','nusefilt']})
  r['f444w_snr']=r['f_f444w']/r['e_f444w'] if r['f_f444w'] is not None and r['e_f444w'] is not None and r['e_f444w']>0 else None
  if r['sep_arcsec']<0.25:r['role']='anchor coordinate match'
  elif r['z_spec'] and 0<r['z_spec']<r['anchor_z']-0.15:r['role']='catalog spectroscopic foreground'
  elif r['use_phot']==1 and r['flag_star']!=1 and r['flag_artifact']!=1 and r['z840'] and 0<r['z840']<r['anchor_z']-0.15:r['role']='photometric foreground hypothesis'
  else:r['role']='unqualified neighbor'
  t.append(r)
 print(a['id'],[(r['id'],round(r['sep_arcsec'],3),round(r['z_spec'],3),round(r['z_phot'],3),r['role']) for r in t if r['sep_arcsec']<=2])
 N+=t
csvwrite('out/minerva-neighbors.csv',N)
print('rows',len(N),'targets',len(set(q['anchor'] for q in N)))
for radius in [1,2,3,5]:
 print(radius, {r:len([q for q in N if q['role']==r and q['sep_arcsec']<=radius and q['anchor']!='DIMA-49028']) for r in set(q['role'] for q in N)})
