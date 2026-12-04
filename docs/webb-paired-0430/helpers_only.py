"""Prepare a catalog-matched diagnostic cohort using only standard native image QA."""
import csv,hashlib,json,sys,warnings
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import astropy.units as u
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path('../gravscope-canucs-2330').resolve()))
from audit_native import count
warnings.filterwarnings('ignore', category=FITSFixedWarning)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compose(planes):
 out=[]
 for a,alpha in zip(planes,(.27,.25,.25)):
  lo,hi=np.percentile(a,(2,99.8));assert hi>lo
  x=np.clip((a-lo)/(hi-lo),0,1); z=np.clip(x.mean(),1e-6,1-1e-6); m=z*(1-alpha)/(z*(1-2*alpha)+alpha)
  out.append((m-1)*x/((2*m-1)*x-m))
 return Image.fromarray(np.rint(np.clip(np.stack(out[::-1],axis=-1),0,1)*255).astype(np.uint8)[::-1])
