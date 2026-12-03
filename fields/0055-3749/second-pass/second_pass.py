"""BEACON 0055−3749 complementary actual-image scan (not a completeness test).

Run: PYTHONPATH=<repo>/experiments/independent-arc-pilot:<packages> OPENBLAS_NUM_THREADS=1
python second_pass.py <mosaic-dir> <psf-dir> <output-dir>
Requires first-pass ranking.csv and pairs.csv as review exclusions, not as detection gates.
"""
import argparse, csv, hashlib, json, warnings
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
from gravscope_arc_pilot_v2 import X,Y,R,P,Sflat,ellipse_sub,whiten

BANDS=['F090W','F115W','F150W','F277W','F356W','F444W']
PIPE=('joint277356','v2_150356')
ANN=R>28
H=79
SAMPLES={'joint277356':(18,18),'v2_150356':(18,18),'scoreblind':(6,6)}
CENTER_BANDS=['F277W','F356W']
COL='JWST_NIRCAM_MULTIPLE_'
MRS=(slice(15,143),slice(15,143))

def mad(a):
    med=np.median(a)
    return max(1e-10,1.4826*np.median(np.abs(a-med)))

def bin2(a):
    return a[MRS].reshape(64,2,64,2).mean(axis=(1,3))

def align_pair(a,b,pa,pb):
    out=[bin2(fftconvolve(a,pb,mode='same')),bin2(fftconvolve(b,pa,mode='same'))]
    return [a/mad(a[ANN]) for a in out]

def bestmap(r):
    j=np.unravel_index(P[r].argmax(),R.shape)
    return float(X[j]),float(Y[j])

def extract(im, x,y,n=H):
    return np.array(im[y-n:y+n+1,x-n:x+n+1],float)

def cover(a):
    return float(np.mean(np.isfinite(a[MRS])&(a[MRS]!=0)))

def stretch_gray(a,hi=99.2):
    bg=np.nanmedian(a)
    v=np.nan_to_num(a-bg)
    sc=max(mad(v),np.percentile(v,hi)/9)
    return np.uint8(255*np.clip(np.arcsinh(v/sc)/np.arcsinh(9)*.9+.10,0,1))

def crop_panels(ims,x,y):
    return [extract(im,x,y,65) for im in ims]

def get_data(field,psf):
    hh=[fits.open(next(field.glob('*'+b+'_drz_sci.fits')),memmap=True) for b in BANDS]
    im=[h[0].data for h in hh]
    ww=[WCS(h[0].header).celestial for h in hh]
    cat=fits.getdata(next(field.glob('*master.fits')),1)
    pix=np.array([w.world_to_pixel_values(cat['ra'],cat['dec']) for w in ww])
    assert np.nanmax(abs(pix-pix[0]))<.1
    K={}
    for b in BANDS:
        K[b]={s:fits.getdata(psf/(b+'_psf'+s+'.fits')).astype(float) for s in ('','_split0','_split1')}
        K[b]={s:k/k.sum() for s,k in K[b].items()}
    return hh,im,ww,cat,pix,K

def score(data,K,suffix=''):
    a,b=align_pair(data['F277W'],data['F356W'],K['F277W'][suffix],K['F356W'][suffix])
    # Independent elliptical radial profile in each image, shape set by the F277W host core.
    el277,el356=ellipse_sub(a,a),ellipse_sub(a,b)
    A,B=whiten(el277),whiten(el356)
    pair=(Sflat@np.stack([A.ravel(),B.ravel()],axis=-1).astype('float32')).reshape(len(P),3,2)
    vals=np.median(pair,axis=1).min(axis=1)
    rz=int(vals.argmax())
    results={'joint277356':(float(vals[rz]),rz)}
    if 'F150W' in data:
        a2,b2=align_pair(data['F150W'],data['F356W'],K['F150W'][suffix],K['F356W'][suffix])
        # The existing benchmark's final (coherent ellipse+soft-veto) route only.
        V=whiten(ellipse_sub(a2,b2))-.55*np.maximum(whiten(ellipse_sub(a2,a2)),0)
        vals=(Sflat@V.ravel().astype('float32')).reshape(len(P),3)
        coh=np.median(vals,axis=1)
        iz=int(coh.argmax())
        results['v2_150356']=(float(coh[iz]),iz)
    return results,el277,el356

def main():
    warnings.filterwarnings('ignore',category=Warning)
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('field','psf','out'):ap.add_argument(name,type=Path)
    o=ap.parse_args();o.out.mkdir(parents=True,exist_ok=True)
    hh,im,ww,cat,pix,K=get_data(o.field,o.psf)
    rms_hh=[fits.open(next(o.field.glob('*'+b+'_drz_rms.fits')),memmap=True) for b in BANDS]
    rm=[h[0].data for h in rms_hh]
    for r,w,b in zip(rms_hh,ww,BANDS):
        assert r[0].data.shape==im[BANDS.index(b)].shape
        g=np.array([[1000,1000],[4200,2000],[5000,3600],[7100,3600]])
        assert np.max(abs(np.asarray(WCS(r[0].header).celestial.world_to_pixel_values(*w.pixel_to_world_values(*g.T))).T-g))<1e-3
    def data_and_mask(b,x,y):
        i=BANDS.index(b)
        science=extract(im[i],x,y)
        noise=extract(rm[i],x,y)
        m=np.isfinite(science)&np.isfinite(noise)&(noise>0)
        return np.where(m,science,np.nan),float(np.mean(m))
    xc,yc=pix[0]; indices={int(ix):i for i,ix in enumerate(cat['id'])}
    prior=list(csv.DictReader((o.field/'ranking.csv').open()))
    prank={int(r['id']):i+1 for i,r in enumerate(prior)}
    pids={int(r['id']) for r in list(csv.DictReader((o.field/'pairs.csv').open()))[:48]}
    pids|={int(r['id']) for r in prior[:108]}
    shape=im[0].shape
    fl=cat['f_'+COL+'F356W'];er=cat['e_'+COL+'F356W']
    fs=cat['f_'+COL+'F150W'];es=cat['e_'+COL+'F150W']
    fwhm=cat['flux_radius_'+COL+'F356W']
    # Use a bright/extended long-wave-center sample, with no F150W aperture gate.
    eligible=np.flatnonzero((cat['flag_detect']>0)&np.isfinite(xc+yc)&(xc>=H)&(yc>=H)&(xc<shape[1]-H)&(yc<shape[0]-H)
        &(er>0)&(fl>8*er)&(cat['MAG_AUTO']<27)&((cat['class_star']<.97)|(fwhm>4)))
    good=np.isfinite(xc+yc); ci=np.flatnonzero(good); tree=cKDTree(np.c_[xc[good],yc[good]])
    sample=[]; rejected=0; old=0
    for j in eligible:
        ix=int(cat['id'][j])
        if ix in pids: old+=1; continue
        x,y=int(round(xc[j])),int(round(yc[j]))
        duo={b:data_and_mask(b,x,y) for b in ('F150W','F277W','F356W')}
        data={b:v[0] for b,v in duo.items()}
        co={b:v[1] for b,v in duo.items()}
        if min(co[b] for b in CENTER_BANDS)<.98: rejected+=1;continue
        if co['F150W']<.98:del data['F150W']
        data={b:np.nan_to_num(v) for b,v in data.items()}
        scores,*_=score(data,K)
        p={}
        for route,(val,tid) in scores.items():
            dx,dy=bestmap(tid)
            # bin2 maps coordinates X=0, Y=0 to pixel center; nearest cross-identification is diagnostic only.
            dist,who=tree.query((x+2*dx-.5,y+2*dy-.5))
            p[route]={'score':val,'tid':tid,'ridge_xy':[x+2*dx-.5,y+2*dy-.5],
                'ridge_sep_from_center_arcsec':float(np.hypot(dx,dy)*.063),
                'nearest_catalog_id':int(cat['id'][ci[who]]),'catalog_sep_arcsec':float(.0315*dist)}
        sample.append({'id':ix,'i':int(j),'ra':float(cat['ra'][j]),'dec':float(cat['dec'][j]),'x':x,'y':y,'legacy_rank':prank.get(ix),
            'short_SNR':float(fs[j]/es[j]) if es[j]>0 else None,'long_SNR':float(fl[j]/er[j]),'valid':co,'routes':p})
    print('screened',len(sample),'eligible',len(eligible),'old valid cuts',old,'invalid LW',rejected,flush=True)
    # Freeze review budget by legacy-selection stratum and remove overlapping targets between queues.
    used=set()
    reviewed=[]
    for route in PIPE+('scoreblind',):
        for k,is_newhost in enumerate([False,True]):
            subset=[r for r in sample if (r['legacy_rank'] is None)==is_newhost and r['id'] not in used and
               (route=='scoreblind' or route in r['routes'])]
            if route=='scoreblind':
                subset=np.random.default_rng(190055+k).permutation(subset).tolist()
            else:subset.sort(key=lambda r:r['routes'][route]['score'],reverse=True)
            for row in subset[:SAMPLES[route][k]]:
                used.add(row['id'])
                reviewed.append({**row,'selected_by':route})
    np.savez_compressed(o.out/'review-cutouts.npz',
        rms=np.asarray([crop_panels(rm,r['x'],r['y']) for r in reviewed],dtype='float32'),
        band_order=np.asarray(BANDS),ids=np.asarray([r['id'] for r in reviewed]),
        cutouts=np.asarray([crop_panels(im,r['x'],r['y']) for r in reviewed],dtype='float32'))
    # Native images plus the two ranking-band residuals, alternately stacked to compare association.
    for page in range(0,len(reviewed),12):
        sel=reviewed[page:page+12]; dc=128;rh=dc+38
        sheet=Image.new('RGB',(8*dc,len(sel)*rh),(18,18,18)); pen=ImageDraw.Draw(sheet)
        for k,row in enumerate(sel):
            x,y,ix=row['x'],row['y'],row['id']
            display=crop_panels(im,x,y)
            native=[stretch_gray(v) for v in display]
            v={b:data_and_mask(b,x,y)[0] for b in ('F150W','F277W','F356W') if row['valid'][b]>=.98}
            v={b:np.nan_to_num(q) for b,q in v.items()}
            scores,rz1,rz2=score(v,K)
            route=row['selected_by'] if row['selected_by']!='scoreblind' else 'joint277356'
            p=row['routes'][route]
            row['panel_coverage']={b:float(np.mean(np.isfinite(q)&np.isfinite(r)&(r>0))) for b,q,r in zip(BANDS,display,crop_panels(rm,x,y))}
            row['split_psf']={s:{r:{'score':float(a),'ridge_xy':bestmap(t)} for r,(a,t) in score(v,K,s)[0].items()} for s in ('_split0','_split1')}
            panels=native+[stretch_gray(rz1),stretch_gray(rz2)]
            offs=k*rh
            for q,(h,lab) in enumerate(zip(panels,BANDS+['F277W residual','F356W residual'])):
                sc=Image.fromarray(h[::-1]).resize((dc,dc),Image.Resampling.BILINEAR)
                sheet.paste(sc,(q*dc,offs+14));pen.text((q*dc+4,offs+2),lab,fill='white')
                off=np.array(p['ridge_xy'])-[x,y]
                u=q*dc+int(63.5+off[0]*dc/len(h)*(.5 if q>=6 else 1))
                v=offs+14+int(63.5-off[1]*dc/len(h)*(.5 if q>=6 else 1))
                if row['selected_by']!='scoreblind':
                    pen.rectangle((u-4,v-4,u+3,v+3),outline=(41,208,241),width=1)
            pen.text((4,offs+145),f"{ix} | {row['selected_by']} | old rank {row['legacy_rank']} | peak {p['score']:.2f} | ridge-to-nearest catalog {p['catalog_sep_arcsec']:.2f} arcsec",fill='white')
        sheet.save(o.out/f'page-{page//12:02d}.jpg',quality=88)
    receipt={'total_catalog_rows':len(cat),'precoverage_eligible':len(eligible),'prior_visual_centers_excluded':old,
        'failed_native_mask':rejected,'actually_scored_centers':len(sample),'legacy_ranked_centers':len(prank),
        'old_rank_and_pair_exclusion_union':len(pids),'sampled':len(reviewed),
        'scored_below_legacy_top':sum(r['legacy_rank'] is not None for r in sample),
        'scored_legacy_omissions':sum(r['legacy_rank'] is None for r in sample),
        'scored_without_F150W_coverage':sum('v2_150356' not in r['routes'] for r in sample),
        'scored_center_F150W_le5':sum(r['short_SNR'] is None or r['short_SNR']<=5 for r in sample),
        'predeclared_review_budget':SAMPLES,'ranked_not_reviewed':len(sample)-len(reviewed),
        'psf_split_core':{b:{s:float(ker[np.hypot(*np.mgrid[-24:25,-24:25])<=2].sum()) for s,ker in K[b].items()} for b in BANDS},
        'observed':reviewed}
    (o.out/'scan-receipt.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
    with (o.out/'all-scores.csv').open('w') as f:
        wr=csv.writer(f);wr.writerow(['id','legacy_rank','F150W_catalog_snr','F356W_catalog_snr',*PIPE])
        for r in sample:wr.writerow([r['id'],r['legacy_rank'],r['short_SNR'],r['long_SNR']]+[r['routes'].get(k,{}).get('score') for k in PIPE])
    for h in hh+rms_hh:h.close()
if __name__=='__main__':main()
