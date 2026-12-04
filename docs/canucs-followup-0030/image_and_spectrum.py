"""Standard aperture, color and spectrum QA of an already selected source; no sky search."""
import csv,hashlib,json,math
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import astropy.units as u
from astropy.coordinates import SkyCoord
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore",category=FITSFixedWarning)
A,B,C,D=1206387,1211711,1206364,1206378
ids=[A,B,C,D]
BASE='https://archive.stsci.edu/hlsps/canucs/dr1/macs0417/ncf/'
cat='../gravscope-corpus-2230/canucs-preflight/macs0417-ncf-photometry.fits'
with fits.open(cat) as f:
 z=f[1].data
 q={i:z[z['SOURCE']==i][0] for i in ids}
def fsha(path):
 with open(path,'rb') as j:return hashlib.file_digest(j,'sha256').hexdigest()
def open_image(p):
 h=fits.open(p,memmap=True)
 z=next(x for x in h if x.header.get('NAXIS')==2)
 return h,z.data,WCS(z.header).celestial,z.header
def coord(w,r):
 return tuple(map(float,w.world_to_pixel_values(r['RA'],r['DEC'])))
allf={}; receipt={}
for b in ('f277w','f335m','f360m'):
 p=next(Path('medium').glob('*'+b+'*_v1_bgsub-psfconv-sci.fits'))
 h,a,g,hd=open_image(p)
 allf[b]=(h,a,g)
 gz=Path(str(p)+'.gz')
 receipt[b]={"source_product":BASE+gz.name,"archive_sha256":fsha(gz),"bytes":gz.stat().st_size,"BUNIT":hd.get("BUNIT"),"pixel_shape":list(a.shape)}
g=allf['f335m'][2]
x,y=coord(g,q[A]); x0=int(round(x))-50;y0=int(round(y))-50
patch={}; input_pixel={}
for b,(h,a,w) in allf.items():
 xx,yy=coord(w,q[A])
 if math.hypot(x-xx,y-yy)>0.001:raise ValueError(f"unaligned WCS {b}")
 patch[b]=a[y0:y0+101,x0:x0+101].copy()
 if not np.isfinite(patch[b]).all():raise ValueError(f"nonfinite local input {b}")
 input_pixel[b]=(xx,yy)
with fits.open('segmentation.fits') as f:
 d=next(h for h in f if h.header.get('NAXIS')==2)
 w=WCS(d.header).celestial
 sx,sy=coord(w,q[A])
 if math.hypot(x-sx,y-sy)>.001:raise ValueError("unaligned SEP map")
 seg=d.data[y0:y0+101,x0:x0+101].copy()
receipt["segmentation"]={"source_product":BASE+"hlsp_canucs_jwst_nircam_macs0417-ncf-40mas_multi_v1_segmentation.fits.gz","sha256":fsha("segmentation.fits.gz")}
c=(3.35-2.77)/(3.60-2.77)
exc=patch['f335m']-((1-c)*patch['f277w']+c*patch['f360m'])
names={'f335m':'F335M: emission-sensitive','f277w':'F277W: comparison','f360m':'F360M: comparison'}
xy={i:(coord(g,q[i])[0]-x0,coord(g,q[i])[1]-y0) for i in ids}
palette={A:'#f5d24c',B:'#80eb9a',C:'#60dafe',D:'#f5a4ff'}
fig,ax=plt.subplots(1,4,figsize=(13,3.6),layout='constrained')
for a,b in zip(ax,('f277w','f335m','f360m','excess')):
 v=exc if b=='excess' else patch[b]
 z=np.percentile(v,[5,99.7])
 if b=='excess':
  hi=max(abs(z[0]),abs(z[1]));a.imshow(v,origin='lower',cmap='coolwarm',vmin=-hi,vmax=hi)
 else:a.imshow(v,origin='lower',cmap='gray',vmin=z[0],vmax=z[1])
 for ix,(u0,v0) in xy.items():
  col=palette[ix]
  a.add_patch(plt.Circle((u0,v0),.15/.04,fill=False,color=col,lw=.9))
  a.text(u0+4,v0+4,str(ix)[-4:],color=col,fontsize=6)
  if np.any(seg==(ix-1200000)):a.contour(seg==(ix-1200000),levels=(.5,),linewidths=.2,colors=[col])
 a.set_title(names.get(b,'F335M - linear continuum'));a.axis('off')
fig.savefig('matched-medium-diagnostic.jpg',dpi=165)
density=[]
Y,X=np.indices(exc.shape)
for ix,(u0,v0) in xy.items():
 m=((X-u0)**2+(Y-v0)**2)<=(.15/.04)**2
 r={b:float(np.sum(v[m])) for b,v in patch.items()}
 r.update(source=ix,aperture_pixels=int(m.sum()),f335_linear_continuum_residual_sum=float(np.sum(exc[m])),
          seg_value_at_center=int(seg[round(v0),round(u0)]),seg_pixel_count=int((seg==(ix-1200000)).sum()))
 density.append(r)
out={"products":receipt,"anchor_position_native":input_pixel,"local_cutout_shape":[101,101],"linear_continuum_f360m_weight":c,
     "aperture_pixel_diagnostic":density,"caution":"PSF-matched background-subtracted science, no independent line flux, no assumed errors for these correlated pixels."}
Path("matched-medium-receipt.json").write_text(json.dumps(out,indent=2)+"\n")
np.savez_compressed('matched-medium-pixels.npz',f277w=patch['f277w'],f335m=patch['f335m'],f360m=patch['f360m'],seg=seg,residual=exc)

p=Path('204208.spec.fits')
with fits.open(p,checksum=True) as f:
 r=f['SPEC1D'].data
 w=np.asarray(r['wave']);v=np.asarray(r['flux']);err=np.asarray(r['err'])
 d=f['SLITS'].data
 pos=list({(int(z['source_id']),float(z['source_ra']),float(z['source_dec'])) for z in d})
zspec=float(q[A]['Z_SPEC'])
aa={'Hbeta':.486268,'[O III]4959':.496030,'[O III]5007':.500824,'Halpha':.656461}
windows=[]
for name,rest in aa.items():
 observed=rest*(1+zspec)
 j=np.flatnonzero((np.abs(w-observed)<=.015)&np.isfinite(v)&np.isfinite(err)&(err>0))
 if len(j):
  k=j[np.argmax(v[j]/err[j])]
  windows.append({"line":name,"observer_micron_at_catalog_z":observed,"peak_bin_micron":float(w[k]),"peak_bin_flux_ujy":float(v[k]),
                  "peak_bin_err_ujy":float(err[k]),"peak_bin_flux_over_err":float(v[k]/err[k])})
receipt={"source_product":"https://s3.amazonaws.com/grizli-canucs/nirspec/macs0417-v4/macs0417-v4_prism-clear_1208_204208.spec.fits",
 "archive_bytes":p.stat().st_size,"sha256":fsha(p),"catalog_z_used_for_positions":zspec,
 "wavelength_samples":len(w),"slit_targets":pos,"expected_line_window_checks":windows,
 "caution":"Peak observed bins near catalog-z expected wavelengths, not independent redshift fitting or integrated line significance. One target in the released slit extraction."}
Path('spectrum-receipt.json').write_text(json.dumps(receipt,indent=2)+"\n")
with open('prism-window.csv','w',newline='') as f:
 ww=csv.writer(f);ww.writerow(['wavelength_um','flux_ujy','err_ujy']);ww.writerows(zip(w,v,err))
fig,axs=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
for a,(lo,hi) in zip(axs,((3.12,3.43),(4.22,4.48))):
 keep=(w>lo)&(w<hi);a.step(w[keep],v[keep],where='mid',color='#173e89');a.fill_between(w[keep],v[keep]-err[keep],v[keep]+err[keep],step='mid',alpha=.17,color='#2170d6')
 for label,rest in aa.items():
  k=rest*(1+zspec)
  if lo<k<hi:a.axvline(k,color='#ad4015',lw=.6);a.text(k+.002,.64,label,fontsize=6,rotation=90,va='top')
 a.set(xlim=(lo,hi),ylim=(-.3,.7),xlabel='Observed wavelength (μm)',ylabel='Released flux density (μJy)')
fig.suptitle('CANUCS 1206387 / NIRSpec source 204208; catalog z = 5.6453')
fig.savefig('prism-diagnostic.jpg',dpi=160)
print(json.dumps(density,indent=2));print(json.dumps(receipt,indent=2))
