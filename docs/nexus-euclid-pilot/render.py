"""Review native linked FITS neighborhoods, and independently audit data masks."""
from pathlib import Path
import json,sys
import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(sys.argv[1] if len(sys.argv)>1 else '../gravscope-nexus-preflight')
D=json.loads(Path('repo-export/sample.json').read_text())
C=fits.getdata(p/'nexus-cat.fits',1)
CW=SkyCoord(C['RA']*u.deg,C['DEC']*u.deg)
def coord(o):return SkyCoord(float(o['ra'])*u.deg,float(o['dec'])*u.deg)
rows=D['candidates']+D['controls']
controls={'RING':(268.3356869,65.2678774),'PROJ':(268.4829972,65.1608117)}
rows=rows+[dict(label=k,host=dict(ra=ra,dec=dec),source=None) for k,(ra,dec) in controls.items()]
extent=3.40
bands=['VIS','H','f090w','f150w','f356w','f444w']
grid=np.linspace(-extent,extent,181)
E,N=np.meshgrid(-grid,grid)
show=lambda bank,xp,yp,ord=0,cval=0:map_coordinates(np.asarray(bank,dtype=float),[yp,xp],order=ord,mode='constant',cval=cval)
fig,axs=plt.subplots(len(rows),len(bands),figsize=(12.6,15.5),dpi=143,facecolor='#06090e')
fig.subplots_adjust(wspace=.04,hspace=.055,left=.09,right=.995,bottom=.025,top=.974)
SNR_FIELDS=['F090W','F150W','F356W','F444W']
out={}
for i,r in enumerate(rows):
    label=r['label']; anc=coord(r['host']); sky=anc.spherical_offsets_by(E*u.arcsec,N*u.arcsec)
    if r['source']:
        src=coord(r['source']);ex,no=anc.spherical_offsets_to(src);ex=-ex.arcsec;no=no.arcsec
        near_source=src.separation(CW).arcsec
    else:src=None;ex=no=0
    sep=anc.separation(CW).arcsec;nc=np.where(sep<3.2)[0]
    n_near=sorted(nc,key=lambda j:sep[j])
    xj,yj=anc.spherical_offsets_to(CW[n_near]); sxj=(-xj).arcsec; syj=yj.arcsec
    result=dict(host=[anc.ra.deg,anc.dec.deg],bands={},webb_nearby=[],webb_nearest_to_host=int(C['ID'][np.argmin(sep)]),host_offset_arcsec=float(np.min(sep)))
    if src is not None:
        result.update(source=[src.ra.deg,src.dec.deg],webb_nearest_to_source=int(C['ID'][np.argmin(near_source)]),source_offset_arcsec=float(np.min(near_source)))
    for ix,xsky,ysky in zip(n_near,sxj,syj):
        row=C[ix]
        item=dict(id=int(row['ID']),radec=[float(row['RA']),float(row['DEC'])],sky_offset=[float(xsky),float(ysky)],sep_host=float(sep[ix]),snr={},ujy={},uncertainty_ujy={},usable={},size_pixels=[float(row[x]) for x in ('A_IMAGE','B_IMAGE')])
        if src is not None:item['sep_source']=float(near_source[ix])
        for b in SNR_FIELDS:
            f,e,m=[row[k+'_'+b] for k in ('FLUX_APER','FLUXERR_APER','MASK_FLUX_APER')]
            item['snr'][b]=float(f/e) if np.isfinite(f+e) and e>0 else None
            item['ujy'][b]=float(f) if np.isfinite(f) else None
            item['uncertainty_ujy'][b]=float(e) if np.isfinite(e) else None
            item['usable'][b]=bool(not m)
        result['webb_nearby'].append(item)
    mask_joint=None;flagged_joint=None
    for j,b in enumerate(bands):
        ax=axs[i,j];ax.set_axis_off();ax.set_xlim([-extent,extent]);ax.set_ylim([-extent,extent]);ax.set_facecolor('#222722')
        if i==0:ax.text(.5,1.055,b.upper(),transform=ax.transAxes,ha='center',color='white',fontsize=10)
        if j==0:
            ax.text(-.10,.5,label,transform=ax.transAxes,color='#fafafa',fontsize=10,ha='right',va='center')
        try:
            jf=b.startswith('f')
            if jf:
                with fits.open(Path('io')/f'{label}-{b}-jwst.fits',memmap=False) as h:
                    a,w=[hh.data for hh in h]; coord_grid=WCS(h[0].header).celestial; noise_limit=np.nanmedian(w[w>0]); rms=None
                good=np.isfinite(a)&np.isfinite(w)&(w>0)
                good_flag=good
                flag=None
            else:
                a,hd=fits.getdata(Path('io')/f'{label}-{b}-science.fits',header=True)
                rms,hr=fits.getdata(Path('io')/f'{label}-{b}-rms.fits',header=True)
                flag,hf=fits.getdata(Path('io')/f'{label}-{b}-flag.fits',header=True)
                coord_grid=WCS(hd).celestial
                for hdr in [hr,hf]:
                    wa=WCS(hdr).celestial
                    for rr in [anc,anc.spherical_offsets_by(3*u.arcsec,1*u.arcsec)]:
                        assert np.max(np.abs(np.subtract(wa.world_to_pixel(rr),coord_grid.world_to_pixel(rr))))<1e-5
                good=np.isfinite(a)&np.isfinite(rms)&(rms>0)
                # MER mosaic flags are input ORs: measure strict input-INVALID-cleared
                # diagnostics separately; a flagged individual exposure does not
                # by itself mean no coadd pixels, nor is that a non-detection.
                good_flag=good&((flag.astype(np.int64)&1)==0)
            xp,yp=coord_grid.world_to_pixel(sky)
            av=show(a,xp,yp,1,np.nan); m=show(good,xp,yp).astype(bool); mf=show(good_flag,xp,yp).astype(bool)
            av[~m]=np.nan
            if jf:
                mask_joint=m.copy() if mask_joint is None else mask_joint&m
            else:flagged_joint=mf.copy() if flagged_joint is None else flagged_joint&mf
            near=np.hypot(E+ex,N-no)<.20; host=np.hypot(E,N)<.25
            metrics=dict(valid=float(m.mean()),invalid_clear=float(mf.mean()),source_r020_valid=float(m[near].mean()),source_r020_clear=float(mf[near].mean()),host_r025_clear=float(mf[host].mean()))
            if flag is not None:
                f=show(flag,xp,yp).astype(np.int64);assert flag.shape==a.shape
                metrics.update(median_rms=float(np.median(rms[good])),source_flag_or=int(np.bitwise_or.reduce(f[near])),host_flag_or=int(np.bitwise_or.reduce(f[host])))
            result['bands'][b]=metrics
            # Shared display coordinates only; analysis keeps native pixels.
            hi=float(np.nanpercentile(av,99.5));cent=float(np.nanmedian(av));low=cent-2*float(np.nanmedian(np.abs(av-cent)))
            av=np.arcsinh(np.maximum(0,(av-low)/max(hi-low,1e-12))*7)/np.arcsinh(7)
            cm=plt.get_cmap('gray').copy();cm.set_bad('#402f39')
            ax.imshow(av,origin='lower',vmin=0,vmax=1,extent=(-extent,extent,-extent,extent),cmap=cm,interpolation='nearest')
            if src is not None:
                for dx,dy,color in ((ex,no,'#28d9d9'),(0,0,'#ffce70')):
                    ax.add_patch(plt.Circle((dx,dy),.19,fill=False,color=color,linewidth=.7,alpha=.87))
                if b=='f444w':
                    for ix,xs,ys in zip(n_near,sxj,syj):
                        if abs(xs)<extent-.20 and abs(ys)<extent-.20:
                            ax.annotate(str(C['ID'][ix]),(xs+.09,ys+.13),fontsize=6,c='#ffdf91')
        except Exception as ee:result['bands'][b]={'error':repr(ee)}
    result['webb_joint']=None if mask_joint is None or not all('valid' in result['bands'][b] for b in bands[2:]) else float(mask_joint.mean())
    if flagged_joint is None or not all('valid' in result['bands'][b] for b in bands[:2]):result['euclid_joint_invalid_clear']=None
    else:result['euclid_joint_invalid_clear']=float(flagged_joint.mean())
    out[label]=result
fig.savefig('repo-export/nexus-native-review.jpg',facecolor=fig.get_facecolor(),pil_kwargs={'quality':86})
Path('repo-export/pixel-audit.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
for k,v in out.items():
 print(k,v.get('webb_nearest_to_source'),v.get('source_offset_arcsec'),v['webb_joint'],v['euclid_joint_invalid_clear'],{q:tuple(round(x,3) for x in (w['valid'],w['invalid_clear'],w['source_r020_clear'])) if 'valid' in w else w for q,w in v['bands'].items()},flush=True)
