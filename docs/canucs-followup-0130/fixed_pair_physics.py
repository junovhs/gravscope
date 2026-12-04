"""Targeted SIS plus independently bounded smooth CANUCS shear consistency test."""
import json, numpy as np
from pathlib import Path
from astropy.cosmology import Planck18 as C
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import astropy.units as u
R=json.loads(Path('targeted-tests.json').read_text())
P={int(k):np.array(x) for k,x in R['positions_east_north_arcsec'].items()}
cat=json.loads(Path('catalog-rows.json').read_text())
r=cat[0]; fg=SkyCoord(r['RA']*u.deg,r['DEC']*u.deg); zc=.441
M={}
for kind in ('gamma','kappa'):
 f=next((Path('../gravscope-canucs-2330/model')).glob(f'*{kind}*.fits'))
 with fits.open(f) as file:
  h=next(x for x in file if x.header.get('NAXIS')==2)
  x,y=WCS(h.header).celestial.world_to_pixel(fg); M[kind]=float(h.data[int(round(float(y))),int(round(float(x)))])
def test(p,q,z,center_radius):
 a,b=P[p],P[q]
 stream=np.arange(-10,11)
 centers=np.zeros((1,2)) if center_radius==0 else np.array([(x,y) for x in stream for y in stream if x*x+y*y<=100])*center_radius/10
 ang=np.arange(360)*np.pi/180
 amp=np.linspace(0,1,4)
 f=(C.angular_diameter_distance_z1z2(zc,z)/C.angular_diameter_distance(z)).value
 k=M['kappa']*f; g=M['gamma']*f
 t1,t2=np.meshgrid(ang,amp,indexing='ij')
 shear_x=g*t2.ravel()*np.cos(t1.ravel());shear_y=g*t2.ravel()*np.sin(t1.ravel())
 shear=np.array([[shear_x,shear_y],[shear_y,-shear_x]]).transpose(2,0,1)
 L=(1-k)*np.eye(2)[None,:,:]-shear
 xa=a-centers;xb=b-centers
 ra=np.linalg.norm(xa,axis=1);rb=np.linalg.norm(xb,axis=1)
 ua=xa/ra[:,None];ub=xb/rb[:,None]; uab=ua-ub
 left=L@(a-b)
 theta=(left@uab.T)/(uab*uab).sum(axis=1)
 err=np.linalg.norm(left[:,None,:]-theta[:,:,None]*uab[None,:,:],axis=2)
 Ua=(np.eye(2)[None,:,:]-ua[:,:,None]*ua[:,None,:])/ra[:,None,None]
 Ub=(np.eye(2)[None,:,:]-ub[:,:,None]*ub[:,None,:])/rb[:,None,None]
 da=np.linalg.det(L[:,None,:,:]-theta[:,:,None,None]*Ua[None,:,:,:])
 db=np.linalg.det(L[:,None,:,:]-theta[:,:,None,None]*Ub[None,:,:,:])
 with np.errstate(divide='ignore',invalid='ignore'):
  ratio=np.abs(da/db)
 par=(da*db<0)&(theta>0); keep=par&(err<=.040)
 # grid points, not draws or probabilities; zero shear is duplicated by angle.
 out={'source_redshift_assumed':z,'center_disk_arcsec':center_radius,'cluster_scaling':f,'kappa':k,'max_gamma':g,'grid_points':int(err.size),
      'best_source_plane_separation_arcsec_opposite_parity':float(err[par].min()) if par.any() else None,
      'n_grid_points_under_0p04arcsec':int(keep.sum())}
 if keep.any():
  close=keep&(err<=.010)&(ratio>=3)&(ratio<=10)
  out['closed_and_ratio_3_to_10_grid_points']=int(close.sum())
  if q==1213414:
   out['closed_and_ratio_3_to_10_extra_image_tests']=[]
   ij=np.argwhere(close)
   for ii,jj in sorted(ij,key=lambda v:err[tuple(v)])[:40]:
    T=theta[ii,jj]
    center=centers[jj]
    beta=(L[ii]@(xa[jj]+xb[jj])-T*(ua[jj]+ub[jj]))/2
    eig,rot=np.linalg.eigh(L[ii]); bx,by=rot.T@beta
    U=np.polynomial.Polynomial([-eig[0],1]); V=np.polynomial.Polynomial([-eig[1],1])
    tt=np.polynomial.Polynomial([0,0,1])
    proots=(tt*(bx*bx*V*V+by*by*U*U)-T*T*U*U*V*V).roots()
    roots=[]
    for k2 in proots:
     if abs(k2.imag)>1e-8 or k2.real<=0 or min(abs(k2.real-eig))<1e-9:continue
     t=k2.real; vec=rot@(np.array([bx,by])/(eig-t))
     if np.linalg.norm(L[ii]@vec-T*vec/np.linalg.norm(vec)-beta)>1e-6:continue
     uu=vec/np.linalg.norm(vec)
     det=np.linalg.det(L[ii]-T*(np.eye(2)-np.outer(uu,uu))/np.linalg.norm(vec))
     roots.append([*(vec+center).tolist(),float(1/det)])
    out['closed_and_ratio_3_to_10_extra_image_tests'].append({'B_over_A_at_data_positions':float(ratio[ii,jj]),'source_plane_separation':float(err[ii,jj]),'theta_E_arcsec':float(T),'images_east_north_and_signed_mu':roots})
  out['theta_E_range_arcsec']=[float(theta[keep].min()),float(theta[keep].max())]
  out['ratio_B_A_range']=[float(ratio[keep].min()),float(ratio[keep].max())]
 return out
pairs={}
for b,zs in ((1213414,[3.03,6.74]),(1213415,[2.39,6.74])):
 pairs[str(b)]=[test(1214440,b,z,rad) for z in zs for rad in (0,.06,.15)]
Path('fixed-pair-physics.json').write_text(json.dumps({'cluster_redshift_assumed':zc,'normalized_map':M,'pairs_A1214440_Bnamed':pairs,
'caution':'A weak empirical stress test, not a fit to pixels. Foreground SIS with smooth constant cluster convergence and up to local predicted cluster shear, all orientations. Effective same-plane perturbation ignores lens-lens coupling. Source redshifts are alternative hypotheses. The 0.04 arcsec source-plane closure is a descriptive threshold, not a calibrated measurement error. Does not exclude ellipticity, higher-order shear, other mass or a different counterimage. Grid density is not probability.'},indent=2)+'\n')
