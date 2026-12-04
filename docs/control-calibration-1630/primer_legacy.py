"""Observed positive F150W/F356W transfer using the unchanged legacy pixel term."""
import argparse, csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates, gaussian_filter
from injection_pilot import score,core,back,rings,sectors

P=argparse.ArgumentParser(description=__doc__)
P.add_argument('inputs',type=Path)
o=P.parse_args()
target='DIMA-49028'
bands=('F150W','F356W')
z_target=0.646
scale=.0315
yy,xx=np.mgrid[-79:80,-79:80]

def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def extract(file):
    with fits.open(file,memmap=False) as h:
        out=[]
        for b in bands:
            pair=[a for a in h if a.header.get('FILTER','').upper()==b+'-CLEAR']
            if len(pair)!=2: return None
            a,w=pair
            if str(a.header.get('EXTVER','')).strip()!='SCI' or str(w.header.get('EXTVER','')).strip()!='WHT':
                raise ValueError((file,b,'not a verified SCI/WHT pair',a.header.get('EXTVER'),w.header.get('EXTVER')))
            valid=np.isfinite(a.data)&np.isfinite(w.data)&(w.data>0)
            aw,ww=WCS(a.header).celestial,WCS(w.header).celestial
            corners=[(0,0),(207,207),(103.5,103.5)]
            reg=max(float(np.hypot(*(np.asarray(ww.world_to_pixel_values(*aw.pixel_to_world_values(*c)))-c))) for c in corners)
            if a.data.shape!=w.data.shape or reg>1e-3: raise ValueError((file,b,'shape or registration'))
            out.append((aw,np.where(valid,a.data,0),valid,w.data))
        return out

def cut(pair,coord):
    a=[]; c=[]; dep=[]
    xy=coord.spherical_offsets_by(-xx*u.arcsec*scale,yy*u.arcsec*scale)
    for aw,sci,valid,weights in pair:
        xp,yp=aw.world_to_pixel(xy)
        v=map_coordinates(valid.astype(float),[yp,xp],order=1,mode='constant',cval=0)>=.999
        b=map_coordinates(sci,[yp,xp],order=1,mode='constant',cval=0)
        wn=map_coordinates(weights,[yp,xp],order=0,mode='constant',cval=0)
        a.append(np.where(v,b,0)); c.append(float(v.mean())); dep.append(float(np.median(wn[back&v])) if np.any(back&v) else None)
    return a,c,dep

def localize(S,L):
    a,b=gaussian_filter(S,1.9),gaussian_filter(L,.8)
    alpha=np.clip(a[core].sum()/max(b[core].sum(),1e-10),.025,5.)
    v=a-alpha*b; bg=v[back]; m=np.median(bg)
    sig=max(1e-9,1.4826*np.median(np.abs(bg-m)))
    best=None
    for ann in rings:
        q=v[ann];bins=sectors[ann];e=np.maximum((q-max(np.median(q),m))/sig,0)
        t=np.bincount(bins,weights=np.clip(e-1.7,0,10),minlength=16)/np.bincount(bins,minlength=16).clip(1)
        sm=t+np.roll(t,1);opp=np.minimum(sm,np.roll(sm,8))
        j,k=int(np.argmax(opp)),int(np.argmax(sm)); value=float(opp[j]+.3*sm[k])
        # Plot has north up, east left; use visually frozen east arc mask
        # 0.95–1.75 arcsec and published-image x<0, |position angle from east|<70 deg.
        radius=np.hypot(xx,yy)*scale
        arc=(radius>=.95)&(radius<=1.75)&(xx<0)&(np.abs(yy)<2.75*(-xx))
        top=ann&np.isin(sectors,[k,(k-1)%16]); opposite=ann&np.isin(sectors,[j,(j-1)%16,(j+8)%16,(j+7)%16]); meet=top&arc
        row=dict(score=value,radius_arcsec=[float(radius[ann].min()),float(radius[ann].max())],strongest_sector=k,
            opposite_sector=j,strongest_east_ridge_fraction=float(np.count_nonzero(meet)/np.count_nonzero(top)),
            opposite_east_ridge_fraction=float(np.count_nonzero(opposite&arc)/np.count_nonzero(opposite)),
            alpha=float(alpha),background_mad=float(sig))
        if best is None or value>best['score']: best=row
    assert abs(score(S,L)[0]-best['score'])<1e-10
    return best

anchors=list(csv.DictReader((o.inputs/'anchors.csv').open()))
n=next(r for r in anchors if r['id']==target)
center=SkyCoord(float(n['ra'])*u.deg,float(n['dec'])*u.deg)
tp=o.inputs/(target+'-wht.fits')
pair=extract(tp)
results={'test_family':'exact F150W/F356W legacy image term only, no catalog score, no PSF matching',
 'grid_arcsec':scale,'target':target,'spatial_truth':'Frozen by earlier public visual panel: east (left), 0.95–1.75 arcsec, abs angle to east ≤70 deg.',
 'target_sha256':digest(tp),'target_results':[],'catalog_comparisons':[]}
for dx,dy in ((0,0),(-.063,0),(.063,0),(0,-.063),(0,.063),(-.126,0),(.126,0)):
    d,c,dep=cut(pair,center.spherical_offsets_by(dx*u.arcsec,dy*u.arcsec))
    if min(c)<.98:raise ValueError(c)
    r=localize(*d)
    results['target_results'].append(dict(east_north_offset_arcsec=(dx,dy),coverage=c,median_annulus_wht=dep,**r))

photfile=o.inputs/'minerva-phot.fits'; eazyfile=o.inputs/'minerva-eazy.fits'
with fits.open(photfile,memmap=True) as p,fits.open(eazyfile,memmap=True) as e:
    p=p[1].data;e=e[1].data
    assert np.array_equal(p['id'],e['id'])
    ra,dec=p['ra'],p['dec']; dist=lambda c: np.hypot((ra-c.ra.deg)*np.cos(c.dec.radian),dec-c.dec.deg)*3600
    i=np.argmin(dist(center))
    flux=p['fauto_f277w+f356w+f444w']; mass=e['mass'];z=e['z_phot']
    with np.errstate(invalid='ignore',divide='ignore'):
        ld=np.abs(np.log10(mass/mass[i])) if mass[i]>0 else np.zeros(len(mass)); fd=np.abs(np.log10(flux/flux[i])); zd=np.abs(z-z_target)
    qual=(p['use_phot']>0)&(p['flag_star']==0)&(p['flag_artifact']==0)&(p['f_f150w']>5*p['e_f150w'])&(p['e_f150w']>0)&(p['f_f356w']>5*p['e_f356w'])&(p['e_f356w']>0)
    within=qual&(ld<=1.25)&(fd<=1.25)&(zd<=.55)
    similarity=(ld/1.25)**2+(fd/1.25)**2+(zd/.55)**2
    results['target_minerva']=dict(separation_arcsec=float(dist(center)[i]),id=int(p['id'][i]),ra=float(ra[i]),dec=float(dec[i]),photo_z=float(z[i]),flux=float(flux[i]),mass=float(mass[i]) if mass[i]>0 else None,flags_pass=bool(qual[i]))
    results['control_selection']='Missing target mass sentinel intentionally excluded from comparison distance. Within 3.5 arcsec of each upstream comparison stamp center; usable photometry, unflagged point source/artifact, S/N >5 in both bands; within 1.25 dex of F277W+F356W+F444W detection flux (and stellar mass if measured for target), within 0.55 of published deflector spec-z; choose minimum scaled squared mismatch per independent stamp with ≥98% coverage; no scores used to select.'
    failed={};used=set()
    for av in anchors:
        lab=av['id']
        if lab==target:continue
        pth=None;qp=None
        for m in ('wht','retry0','retry1','retry2','retry3','retry4'):
            pa=o.inputs/(lab+'-'+m+'.fits')
            if not pa.is_file():continue
            try:q_try=extract(pa)
            except (ValueError,OSError):continue
            if q_try is not None:pth=pa;qp=q_try;break
        if qp is None: failed[lab]='exact two paired weighted bands not present in one retained response';continue
        d0=dist(SkyCoord(float(av['ra'])*u.deg,float(av['dec'])*u.deg))
        candidates=np.flatnonzero(within&(d0<=3.5))
        failures=0
        for j in candidates[np.argsort(similarity[candidates],kind='stable')]:
            if int(p['id'][j]) in used:continue
            pos=SkyCoord(float(ra[j])*u.deg,float(dec[j])*u.deg)
            d,c,dep=cut(qp,pos)
            if min(c)<.98:failures+=1;continue
            used.add(int(p['id'][j]))
            r=localize(*d)
            results['catalog_comparisons'].append(dict(id=int(p['id'][j]),stamp=lab,stamp_file=pth.name,sha256=digest(pth),ra=float(ra[j]),dec=float(dec[j]),photo_z=float(z[j]),flux=float(flux[j]),mass=float(mass[j]) if mass[j]>0 else None,separation_stamp_arcsec=float(d0[j]),weighted_coverage=c,median_annulus_wht=dep,**r))
            break
        else: failed[lab]=dict(matched_before_coverage=len(candidates),failed_coverage=failures)
    results['rejected_comparison_stamps']=failed
    sc=results['target_results'][0]['score']
    results['comparators_above_target']=sum(x['score']>sc for x in results['catalog_comparisons']) if results['catalog_comparisons'] else None
print(json.dumps(results,indent=2,allow_nan=False))
