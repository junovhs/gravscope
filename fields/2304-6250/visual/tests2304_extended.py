"""Fixed post-visual astrometry and PSF extraction checks, not a lens fit."""
import csv, json, sys, warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy.cosmology import FlatLambdaCDM
from highz_pair_test import test_geometry,flux
warnings.filterwarnings('ignore',category=FITSFixedWarning)
P=Path(sys.argv[1]);S=Path(sys.argv[2]);C=fits.getdata(next(P.glob('*master.fits')))
I={int(a):i for i,a in enumerate(C['id'])}
W=WCS(fits.getheader(next(P.glob('*F150W_drz_sci.fits')))).celestial
r,d=W.pixel_to_world_values(C['x'].astype(float)-1,C['y'].astype(float)-1)
z=Table.read(next(P.glob('*zout')),format='ascii.commented_header')
Z={int(a['id']):float(a['z_a']) for a in z if np.isfinite(a['z_a']) and a['z_a']>0}
sky=SkyCoord(r,d,unit='deg')
trip0={int(r['id']):(int(r['id1']),int(r['id2'])) for r in csv.DictReader((P/'pairs.csv').open())}
trip0.update({33978:(35990,36268),18741:(20097,20356),26081:(26345,26593)})
trips=[(int(i),*trip0[int(i)]) for i in sys.argv[3:]]
B=['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W']
results={}
arrays={}
co=FlatLambdaCDM(H0=67.4,Om0=.315)
for host,a,b in trips:
 ii=[I[i] for i in (a,b,host)]; tr=C[ii]
 xy=sky[ii]
 vals=test_geometry(r[ii],d[ii])
 dr=xy[2].separation(xy[:2]).arcsec
 off=xy[2].spherical_offsets_to(xy[:2]); pos=np.array([off[0].arcsec,off[1].arcsec]).T
 opening=float(np.degrees(np.arccos(np.clip(np.dot(*pos)/np.prod(dr),-1,1))))
 photo=[Z.get(i) for i in (host,a,b)]
 w=results[str(host)]={'ids':[host,a,b],'positions_icrs':np.c_[r[ii],d[ii]].tolist(),'opening_deg':opening,
        'distances_arcsec':dr.tolist(),'geometry':vals,'nominal_photoz':photo,'bands':{},'psf_checks':{}}
 for band in B:
  fv=tr['f_JWST_NIRCAM_MULTIPLE_'+band][:2].astype(float); ev=tr['e_JWST_NIRCAM_MULTIPLE_'+band][:2].astype(float)
  v=w['bands'][band]={'flux':fv.tolist(),'catalog_err':ev.tolist()}
  if (fv>0).all() and (ev>0).all():
   v['catalog_B/A']=float(fv[1]/fv[0]);v['catalog_independent_error']=float(v['catalog_B/A']*np.hypot(*(ev/fv)))
 # Include local scene objects in the PSF nuisance fit. Avoid the wrong estimate
 # on very near edge by checking extractability rather than silently padding data.
 near=((sky.separation(xy[0]).arcsec<.60)|(sky.separation(xy[1]).arcsec<.60))
 keep=[j for j in np.where(near & (C['MAG_AUTO']<29))[0] if j not in ii]
 fit_ids=ii+keep
 if all(v is not None for v in photo) and min(photo[1:])>photo[0] and vals['best_conditional_models']:
  zs=float(np.mean(photo[1:]));zl=photo[0]
  g=1-(co.comoving_distance(zl)/co.comoving_distance(zs)).value
  if g>0:
   a_th=np.array([v['theta_E'] for v in vals['best_conditional_models']]); thrange=[float(a_th.min()),float(a_th.max())]
   sv=[float(299792.458*np.sqrt(t*np.pi/648000/(4*np.pi*g))) for t in thrange]
   dk=[float(t*np.pi/648000*(co.angular_diameter_distance(zl).to('kpc').value)) for t in thrange]
   mm=[float(np.pi*rad*sig**2/4.30091727003628e-6) for rad,sig in zip(dk,sv)]
   w['conditional_SIS']=dict(nominal_common_z=zs,assumed_radius_arcsec=thrange,required_SIS_sigma_km_s=sv,required_projected_mass_solar=mm,radii_kpc=dk)
 for band in ('F150W','F277W','F356W'):
  file=next(P.glob('*'+band+'_drz_sci.fits'))
  for split in ('','_split0','_split1'):
   K=fits.getdata(S/(band+'_psf'+split+'.fits'))
   for size,broad in ((9,0),(12,.9),(15,1.7)):
    key=f'{band}:{split or "median"}:{size}:{broad}'
    try:qq=flux(C,C['MAG_AUTO'][fit_ids],r[fit_ids],d[fit_ids],K,file,size,broad)
    except ValueError as e:
     w['psf_checks'][key]={'failure':str(e)};continue
    if qq is None:
     w['psf_checks'][key]={'failure':'insufficient native core samples'};continue
    m,cov,obs,model,mask,xy=qq
    if split=='' and size==12:
     arrays.update({f'{host}_{band}_{name}':np.asarray(v) for name,v in zip(('observed','model','mask','xy'),(obs,model,mask,xy))})
    w['psf_checks'][key]=dict(f=m.tolist(),s=np.sqrt(np.diag(cov)).tolist(),ratio=float(m[1]/m[0]) if m[0]>0 else None)
 print(host,a,b,np.round(dr,3),round(opening,2),vals['n_opposite_parity'],vals['min_misalignment'],flush=True)
def clean(v):
 if isinstance(v,dict):return {k:clean(w) for k,w in v.items()}
 if isinstance(v,(list,tuple)):return [clean(w) for w in v]
 if isinstance(v,(float,np.floating)) and not np.isfinite(v):return None
 return v.item() if isinstance(v,np.generic) else v
Path('diagnostics.json').write_text(json.dumps(clean(results),indent=2,allow_nan=False)+'\n')
np.savez_compressed('focused-psf-qa-arrays.npz',**arrays)
