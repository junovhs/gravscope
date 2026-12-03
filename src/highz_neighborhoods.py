"""Source-first BEACON DR2 dropout neighborhoods; catalog priors, not lens claims."""
import argparse
import csv
from itertools import combinations
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
from PIL import Image, ImageDraw

BANDS = ('F090W', 'F115W', 'F150W', 'F200W', 'F277W', 'F356W', 'F444W')
KEY = '_JWST_NIRCAM_MULTIPLE_'


def dump(p, rows, names):
    with p.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(names)
        w.writerows(rows)


def tiles(d, subset, pairs, out):
    name = d.name
    c = fits.getdata(next(d.glob('*master.fits')), 1)
    t = Table.read(next(d.glob('*zout')), format='ascii.commented_header')
    lookup = {int(r['id']): r for r in t}
    ii = {int(q['object_id'].rsplit('_', 1)[1]) for q in subset}
    cc = SkyCoord(c['ra'], c['dec'], unit='deg')
    figs = [(str(q['object_id']).rsplit('_', 1)[1], float(q['R.A.']), float(q['Decl.']),
             float(q['zbest']), False) for q in subset]
    nearby = []
    for oid, ra, dec, red, _ in figs:
        match = SkyCoord(ra, dec, unit='deg')
        sep = match.separation(cc).arcsec
        for j in np.flatnonzero(sep <= 4):
            row = c[j]
            cid = int(row['id'])
            z = lookup.get(cid)
            cols = [z[k] if z is not None else np.nan for k in ('z_a', 'l68', 'u68')]
            sn = []
            for band in BANDS:
                f, e = 'f'+KEY+band, 'e'+KEY+band
                sn.append(float(row[f]/row[e]) if e in c.names and row[e]>0 else np.nan)
            nearby.append([oid, cid, sep[j], row['ra'], row['dec'], row['MAG_AUTO'],
                           int(cid in ii), *cols, *sn])
    for a, b, sep, overlap in pairs:
        if a['field_id'] == b['field_id'] == name and sep <= 4:
            pa, pb = [str(q['object_id']).rsplit('_', 1)[1] for q in (a, b)]
            figs.append((pa+' + '+pb, (a['R.A.']+b['R.A.'])/2,
                         (a['Decl.']+b['Decl.'])/2, sep, True))
    out.mkdir(parents=True, exist_ok=True)
    dump(out/'neighbors.csv', nearby, ['target','id','distance_arcsec','ra','dec','mag_auto',
                                       'is_published_highz','photoz','z16','z84',*BANDS])
    im = []
    for band in BANDS:
        pp = list(d.glob('*'+band+'_drz_sci.fits'))
        if pp:
            h = fits.open(pp[0], memmap=True)
            im.append((band, h, WCS(h[0].header).celestial))
    if not figs or not im:
        return
    n = 149
    evidence = {}
    for start in range(0,len(figs),6):
        rows = figs[start:start+6]
        page = Image.new('RGB', (n*len(im), (n+25)*len(rows)), '#20232a')
        draw = ImageDraw.Draw(page)
        for j,(oid,ra,dec,measure,pair) in enumerate(rows):
            for i,(band,h,w) in enumerate(im):
                x,y = map(float,w.world_to_pixel_values(ra,dec))
                lx,ly=round(x)-n//2,round(y)-n//2
                a = h[0].data
                v = np.full((n,n),np.nan,dtype=np.float32)
                x0,x1=max(lx,0),min(lx+n,a.shape[1])
                y0,y1=max(ly,0),min(ly+n,a.shape[0])
                if x0<x1 and y0<y1:
                    v[y0-ly:y1-ly,x0-lx:x1-lx] = a[y0:y1,x0:x1]
                evidence[oid.replace(' + ','_')+'_'+band]=v
                finite = v[np.isfinite(v)&(v!=0)]
                m = np.median(finite) if len(finite) else 0
                s=max(1e-10,1.4826*np.median(np.abs(finite-m))) if len(finite) else 1
                rgb= np.nan_to_num(np.clip((np.arcsinh((v-m)/(2*s))+1)/5,0,1))
                page.paste(Image.fromarray(np.uint8(255*rgb[::-1])).convert('RGB'), (i*n,j*(n+25)))
                for q in subset:
                    dx,dy=map(float,w.world_to_pixel_values(q['R.A.'],q['Decl.']))
                    u=dx-lx; k=n-1-(dy-ly)
                    if 8<=u<n-8 and 8<=k<n-8:
                        cx,cy=i*n+u,j*(n+25)+k
                        draw.ellipse((cx-7,cy-7,cx+7,cy+7),outline='#53dcff')
                desc=f'{oid} {measure:.2f}'+('"' if pair else 'z') if i==0 else band
                draw.text((i*n+3,j*(n+25)+n+4),desc,fill='white')
        page.save(out/f'highz-{start//6+1}.jpg',quality=93)
    np.savez_compressed(out/'highz-native-cutouts.npz',**evidence)
    for _,h,_ in im:
        h.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('catalog',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('fields',nargs='*',type=Path)
    o=p.parse_args()
    o.output.mkdir(parents=True,exist_ok=True)
    t=Table.read(o.catalog,format='ascii.ecsv')
    xyz=SkyCoord(t['R.A.'],t['Decl.'],unit='deg')
    pairs=[]
    for i,j in combinations(range(len(t)),2):
        dist=xyz[i].separation(xyz[j]).arcsec
        if dist>7:
            continue
        a,b=t[i],t[j]
        overlap=max(a['z16'],b['z16']) <= min(a['z84'],b['z84'])
        pairs.append((a,b,dist,bool(overlap)))
    pairs.sort(key=lambda p:p[2])
    dump(o.output/'catalog-pairs-within-7arcsec.csv',
         [(a['field_id'],b['field_id'],a['object_id'],b['object_id'],
           a['R.A.'],a['Decl.'],b['R.A.'],b['Decl.'],s,k,a['zbest'],b['zbest'],
           a['mF444W']-b['mF444W']) for a,b,s,k in pairs],
         ['field_a','field_b','id_a','id_b','ra_a','dec_a','ra_b','dec_b',
          'separation_arcsec','published_68pct_photoz_interval_overlap',
          'zbest_a','zbest_b','delta_mag_F444W'])
    for field in o.fields:
        tiles(field,t[t['field_id']==field.name],pairs,o.output/field.name)


if __name__=='__main__':
    main()
