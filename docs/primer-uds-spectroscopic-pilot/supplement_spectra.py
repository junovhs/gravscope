from astropy.io import fits
from pathlib import Path
import numpy as np,json,hashlib
S='https://s3.amazonaws.com/msaexp-nirspec/extractions'
products=[
 ('valentino-obs19-v4','valentino-obs19-v4_g235m-f170lp_3567_159340.spec.fits',2.256302,{'OIII_5008':.500824,'Ha':.656461,'SIII_9533':.953321}),
 ('rubies-uds33-v4','rubies-uds33-v4_g395m-f290lp_4233_833482.spec.fits',9.299092,{'Hb':.486272,'OIII_4960':.49603,'OIII_5008':.500824}),
 ('rubies-uds33-v4','rubies-uds33-v4_prism-clear_4233_833482.spec.fits',9.303556,{'Hb':.486272,'OIII_4960':.49603,'OIII_5008':.500824}),
]
R=[]
for root,name,z,lines in products:
 p=Path('in',name)
 r={'file':name,'fixed_redshift':z,'url':f'{S}/{root}/{name}'}
 try:
  d=fits.getdata(p,'SPEC1D')
  r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
  w,y,e=map(lambda j:np.array(d[j],float),['wave','flux','err'])
  valid=np.isfinite(y)&np.isfinite(e)&(e>0)&(d['npix']>0)
  r['line_checks']={}
  for l,v in lines.items():
   c=v*(1+z);k=np.argmin(abs(w-c));s=float(np.median(np.diff(w[max(k-2,0):k+3])))
   ix=(abs(w-c)<6*s)&valid
   if ix.sum()<6:continue
   x=(w[ix]-c)/s;err2=1/e[ix]**2
   X=np.column_stack((np.ones_like(x),x,np.exp(-.5*(x/1.1)**2)))
   cov=np.linalg.pinv((X.T*err2)@X)
   beta=cov@((X.T*err2)@y[ix])
   r['line_checks'][l]={'center_um':c,'samples':int(ix.sum()),'formal_template_snr':float(beta[2]/np.sqrt(cov[2,2]))}
 except Exception as e: r['error']=str(e)
 R.append(r)
Path('repo-export/supplement-spectra.json').write_text(json.dumps(R,indent=2)+'\n')
print(json.dumps(R,indent=2))
