import json, hashlib
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
PTS={'17578':(53.037659,-27.711735),'17579':(53.037807,-27.711599),'8569':(53.053482,-27.765987),'8698':(53.053013,-27.765186),'8900':(53.053425,-27.765003),'north-bright-unassigned-peak':(53.03816164,-27.71175963)}
path=Path('jades-dr4.fits')
t=fits.getdata(path,'Obs_info')
C=SkyCoord(t['RA_TARG'],t['Dec_TARG'],unit='deg')
cols=('Unique_ID','PID','TIER','NIRSpec_ID','RA_TARG','Dec_TARG','z_phot','z_Spec','z_paper','z_FLAG','tExp_PRISM')
args={k.lower():k for k in t.names}
out={}
for k,coord in PTS.items():
 d=SkyCoord(*coord,unit='deg').separation(C).arcsec
 j=np.argsort(d)
 out[k]=dict(within_0p5=int(np.count_nonzero(d<.5)),within_20=int(np.count_nonzero(d<20)),nearest=[dict(distance_arcsec=d[i],**{n:t[i][args[n.lower()]].item() if hasattr(t[i][args[n.lower()]],'item') else t[i][args[n.lower()]] for n in cols if n.lower() in args and (not isinstance(t[i][args[n.lower()]],np.floating) or np.isfinite(t[i][args[n.lower()]]))}) for i in j[:6]])
 print(k,out[k])
Path('jades-crossmatch.json').write_text(json.dumps(dict(rows=len(t),source='https://jades.herts.ac.uk/DR4/Combined_DR4_external_v1.2.1.fits',source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),matches=out),indent=2)+'\n')
