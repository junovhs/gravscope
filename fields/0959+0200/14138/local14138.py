from astropy.io import fits
from astropy.coordinates import SkyCoord
from pathlib import Path
import numpy as np,json,itertools
from highz_pair_test import flux,color_loss
T=fits.getdata('/tmp/lens/agent-euclid/beacon-catalog.fits',1)
S=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg')
P=Path('empirical-psfs')
R=Path('stamps/14138-padded')
R.mkdir(exist_ok=True)
for f in Path('stamps/14138').glob('*.fits'):
 if f.name[0]!='F': continue
 d,h=fits.getdata(f,header=True)
 h['CRPIX1']+=40;h['CRPIX2']+=40
 fits.writeto(R/f.name,np.pad(d.astype(float),40,constant_values=np.nan),h,overwrite=True)
O={}
arrays={}
for C in (14363,14321):
 ids=[14138,C,13811]
 ix=[int(np.where(T['id']==i)[0][0]) for i in ids]
 near=np.minimum(S[ix[0]].separation(S).arcsec,S[ix[1]].separation(S).arcsec)
 nn=[i for i in np.where((near<1.25)&(T['MAG_AUTO']<29.3))[0] if i not in ix]
 a=T[ix+nn]
 data={}
 for variant,rad,width in itertools.product(("","_split0","_split1"),(9,13),(0,.9)):
  key=f'{C}{variant}_{rad}_{width}'
  bands={}
  F=[];cov=[]
  for b in ('F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W'):
   ps=P/(b+'_psf'+variant+'.fits')
   if not ps.exists():continue
   q=flux(a['id'],a['MAG_AUTO'],a['ra'].astype(float),a['dec'].astype(float),fits.getdata(ps),R/(b+'.fits'),rad,width)
   if q is None:continue
   f,s,D,M,mask,ctr=q
   arrays[key+'_'+b+'_res']=D-M
   arrays[key+'_'+b+'_data']=D
   arrays[key+'_'+b+'_model']=M
   arrays[key+'_'+b+'_mask']=mask
   arrays[key+'_'+b+'_xy']=ctr
   s2=s+np.diag((.08*f)**2)
   bands[b]={'snr':(f/np.sqrt(s.diagonal())).tolist(),'B_over_A':float(f[1]/f[0]),'flux':f.tolist(),'block_covariance':s.tolist()}
   if b not in ('F090W','F115W'):
    F.append(f);cov.append(s2)
  data[key]=dict(bands=bands,shared_color=color_loss(np.array(F),np.array(cov)) if len(F)>=2 else None)
 O[f'14138-{C}']=dict(ids=ids,nuisance=[int(T['id'][i]) for i in nn],runs=data)
Path('14138-native-psf-photometry.json').write_text(json.dumps(O,indent=2)+'\n')
np.savez_compressed('14138-native-residual-arrays.npz',**arrays)
