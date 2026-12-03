import json, numpy as np
from scipy.ndimage import fourier_shift
from scipy.optimize import least_squares, nnls
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from pathlib import Path
P=Path('/tmp/lens/agent-euclid-next')
T=fits.getdata('/tmp/lens/agent-euclid/beacon-catalog.fits',1)
C=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg')
ids=[14138,13811,14363,14321,14276,14314,14345,14203,14408,14113,14237,14321,14379]; ids=list(dict.fromkeys(ids))
I=[int(np.flatnonzero(T['id']==i)[0]) for i in ids]
mapping={}
for b in ('F444W','F356W','F410M'):
 data,h=fits.getdata(P/'stamps/14138-padded'/f'{b}.fits',header=True)
 W=WCS(h).celestial
 SX,SY=np.asarray(W.world_to_pixel(C[I]))
 lo=np.array([19,110]); dim=np.array([211,131]); dim=dim+(dim+1)%2
 s=np.array([SX,SY]).T-lo
 X,Y=np.meshgrid(np.arange(dim[0]),np.arange(dim[1]))
 D=np.nan_to_num(data[lo[1]:lo[1]+dim[1],lo[0]:lo[0]+dim[0]])
 good=np.isfinite(data[lo[1]:lo[1]+dim[1],lo[0]:lo[0]+dim[0]])&(D!=0)
 dist=lambda p:np.hypot(X-p[0],Y-p[1])
 train=good&(dist(s[1])<=61)&(dist(s[2])>45)
 test=good&(dist(s[2])<=11)
 wrap=lambda a,b,c: np.array([[a,b],[b,c]])
 fx,fy=np.meshgrid(np.fft.fftfreq(dim[0]),np.fft.fftfreq(dim[1]))
 fr=np.stack((fx,fy)); OM=-2*np.pi*np.pi
 def gausscov(v):
  u,z,k=v
  return wrap(u*u,k*u*z,z*z)
 emp=lambda z: 1.4826*np.median(np.abs(z-np.median(z)))
 intrinsic={}
 npars=10
 result={}
 for pp in ('','_split0','_split1'):
  PSF=fits.getdata(P/'empirical-psfs'/f'{b}_psf{pp}.fits')
  N=np.zeros_like(D); by,bx=(np.array(PSF.shape)-1)//2; N[:2*by+1,:2*bx+1]=PSF
  basis=np.fft.fft2(np.roll(N,(-by,-bx),axis=(0,1)))
  def beam(p,C):
   G=(C[0,0]*fx*fx+C[1,1]*fy*fy+2*C[1,0]*fx*fy)
   return np.fft.ifft2(basis*np.exp(OM*G+(-2j*np.pi)*(fx*p[0]+fy*p[1]))).real
  nuis=[j for j in range(3,len(ids)) if dist(s[j])[train].min()<17]
  outer=[i for i in range(len(ids)) if i>=3 and i not in nuis]
  fixed=np.stack([*(beam(s[j],np.eye(2)*(3.2 if ids[j] in (14276,14321) else 2.0)**2) for j in nuis),np.ones_like(D),(X-s[1][0])/65,(Y-s[1][1])/65],axis=-1)
  weight=np.where(dist(s[1])[train]<6,.30,1)
  sigma=emp(D[train&(dist(s[1])>32)&(dist(s[0])>17)])
  def get(p):
   pA=s[0]+p[:2]; pH=s[1]+p[5:7]; ca,ch=gausscov(p[2:5]),gausscov(p[7:10])
   mats=np.concatenate((np.stack([beam(pA,ca),*(beam(pH,ch*k*k) for k in (.37,1.0,2.6))],axis=-1),fixed),axis=-1)
   F=mats[train]*weight[:,None]; y=D[train]*weight
   # shift plane columns, which are signed, using a stable elimination prior to NNLS
   U=F[:,-3:]; Q=np.linalg.pinv(U); V=F[:,:-3]; z=y-U@(Q@y); A=V-U@(Q@V)
   v=nnls(A,z,maxiter=100)[0]; beta=np.r_[v,Q@(y-V@v)]
   return pA,pH,ca,ch,mats,beta,(F@beta-y)/sigma
  bounds=([-2.4,-2.4,.15,.15,-.90,-3,-3,1.4,1.4,-.91],[2.4,2.4,6.,6.,.90,3,3,22,22,.91])
  init=[0,0,1,1,0,0,0,7.,5.,0]
  fit=least_squares(lambda p:get(p)[-1],init,bounds=bounds,max_nfev=75,diff_step=0.002,xtol=4e-4,ftol=3e-5)
  pA,pH,ca,ch,mats,beta,z=get(fit.x)
  bg=mats@beta;pAimg=mats[:,:,0]*beta[0]
  res=D-bg
  # Post-reveal independent interloper fit, with A/H parameters frozen. Also fit local
  # plane and neighboring PSF component(s); no optimization of B position.
  mask=test; u=(X-s[2][0])/11;v=(Y-s[2][1])/11
  nq=[j for j in range(3,len(ids)) if dist(s[j])[mask].min()<16 and j not in nuis]
  F=np.stack([*[beam(s[j],np.eye(2)*2.0**2) for j in nq],np.ones_like(D),u,v],axis=-1)
  btests=[]
  for bsz in (0.,1.,2.,3.,4.,5.,6.):
   bt=beam(s[2],np.eye(2)*bsz**2)
   xx=np.concatenate((bt[:,:,None],F),axis=-1)[mask]
   x=np.linalg.lstsq(xx,res[mask],rcond=1e-7)[0]
   resB=res[mask]-xx@x
   sse=float(np.sum(resB**2))
   sse0=float(np.sum((res[mask]-F[mask]@np.linalg.lstsq(F[mask],res[mask],rcond=1e-7)[0])**2))
   btests.append([sse,float(x[0]),bsz,sse0])
  best=min(btests)
  J=W.pixel_scale_matrix*3600
  Hsky=W.pixel_to_world(*(pH+lo));Asky=W.pixel_to_world(*(pA+lo));Bsky=C[I[2]]
  pa=np.array([v.arcsec for v in Hsky.spherical_offsets_to(Asky)])
  pb=np.array([v.arcsec for v in Hsky.spherical_offsets_to(Bsky)])
  # Use empirical blocked residuals from 11 px local holdout-free windows for 1-band asymmetry diagnostic.
  FWHM=2.35482*np.sqrt(np.linalg.eigvalsh(J@ch@J.T)); hv=np.linalg.eigh(J@ch@J.T)[1][:,1]
  result[pp or 'main']=dict(fit_success=bool(fit.success),fit_nfev=fit.nfev,training_pixels=int(train.sum()),B_pixels=int(mask.sum()),
   B_core_coverage=float(mask.sum()/(dist(s[2])<=11).sum()),excluded_B_radius_pix=45,A_pixel=pA.tolist(),H_pixel=pH.tolist(),
   A_sky=pa.tolist(),B_sky=pb.tolist(),A_cov=(J@ca@J.T).tolist(),H_sky=[Hsky.ra.deg,Hsky.dec.deg],
   H_major_angle_rad=np.arctan2(hv[1],hv[0]), H_fwhm=FWHM.tolist(),A_flux=float(beta[0]),H_flux=float(beta[1:4].sum()),
   test_B_flux=best[1],test_B_width_pix=best[2],test_B_over_A=float(best[1]/beta[0]),test_SSE=best[0],test_null_SSE=best[3],
   null_RMSE=float(np.sqrt(best[3]/mask.sum())),compact_RMSE=float(np.sqrt(best[0]/mask.sum())),training_sigma=sigma,training_robust_residual=emp(res[train]),
   nuisance_ids=[ids[j] for j in nuis],holdout_nuisance_ids=[ids[j] for j in nq],alt_B_fits=btests)
  if pp=='':
   np.savez_compressed(f'{b}-holdout-arrays.npz',data=D,model_bg=bg-pAimg,model_A=pAimg,residual=res,train=train,holdout=test,PSF=PSF,catalog_pixels=s)
  print(b,pp or 'main',fit.nfev,pa,pb,beta[0],best,flush=True)
 mapping[b]=result
Path('host-A-only-fit.json').write_text(json.dumps(mapping,indent=2)+'\n')
