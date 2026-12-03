"""Select Webb lens proposals using native per-band WCS coverage; sample after filtering."""
from pathlib import Path
import os
import csv, json
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
F=Path(os.environ.get('BEACON_OVERLAP_DIR','../gravscope-footprints'))
R=Path('1329+4709'); OUT=Path('review');OUT.mkdir(exist_ok=True)
SRC=Path(os.environ.get('GRAVSCOPE_SRC','../../src'))/'scan.py'
exec(SRC.read_text().split('for folder in sys.argv[1:]:')[0])

def reader(field,b):
    h=fits.open(next(F.glob(f'*p{field}*{b}_drz_rms.fits')),memmap=True)
    return h,h[0].data,WCS(h[0].header).celestial

def valid(HD,ra,dec):
    h,a,w=HD;x,y=w.world_to_pixel_values(ra,dec)
    i,j=np.rint(x).astype(int),np.rint(y).astype(int)
    ok=(i>=0)&(j>=0)&(i<a.shape[1])&(j<a.shape[0])&np.isfinite(x+y)
    q=a[j.clip(0,a.shape[0]-1),i.clip(0,a.shape[1]-1)]
    return ok&np.isfinite(q)&(q>0)

band=('F150W','F356W','F277W');ims0=[read(glob1(R,f'*{b}_drz_sci.fits')) for b in band]
ims=[p[1] for p in ims0]; ref=ims0[0][2]
for p in ims0[1:]:
    test=ref.world_to_pixel(p[2].pixel_to_world([0,4000,7800],[0,1500,4000]))
    assert np.max(np.hypot(test[0]-[0,4000,7800],test[1]-[0,1500,4000]))<0.01
cache={field:[reader(field,b) for b in ('F150W','F356W')] for field in ('4707','4709')}

def flags(x,y):
    ra,dec=ref.pixel_to_world_values(x,y)
    return tuple(np.logical_and.reduce([valid(a,ra,dec) for a in cache[field]]) for field in ('4707','4709'))

def coverage(rows):
    x,y=np.array([[float(r['x']),float(r['y'])] for r in rows]).T
    center7,center9=flags(x,y)
    off=np.arange(-80,81,16);dx,dy=np.meshgrid(off,off)
    g7=[];g9=[]
    for i in range(0,len(x),200):
        a,b=flags(x[i:i+200,None]+dx.ravel(),y[i:i+200,None]+dy.ravel());g7.append(a);g9.append(b)
    seven,nine=np.vstack(g7),np.vstack(g9)
    share=(seven&nine).sum(1)
    return [dict(r, own_center=bool(z9), shared_center=bool(z7 and z9),
          sampled_covered_points=int(nn),sampled_shared_points=int(shared),
          core_exclusive=bool(z9 and not z7 and nn>=115 and shared==0))
          for r,z7,z9,nn,shared in zip(rows,center7,center9,nine.sum(1),share)]

def sheets(name,rows,n):
    num=0
    for i in range(0,min(n,len(rows)),36):
        batch=rows[i:i+36]; ispair=name=='pairs'; high=193 if ispair else 181
        page=Image.new('RGB',(6*172,((len(batch)+5)//6)*high),(21,21,21));draw=ImageDraw.Draw(page)
        for j,r in enumerate(batch):
            ox=j%6*172;oy=j//6*high
            page.paste(plot(ims,int(r['x']),int(r['y']),80),(ox,oy))
            draw.text((ox+1,oy+162),f'{i+j+1}  {r["id"]}   {float(r["score"]):.3f}',fill='white')
            if ispair:
                draw.text((ox+1,oy+176),f'{r["id1"]} {r["id2"]}  z{float(r["zl"]):.2f}',fill='white')
                for k in (1,2):
                    xx=ox+80+float(r[f'dx{k}']);yy=oy+80-float(r[f'dy{k}'])
                    draw.line((xx-4,yy-7,xx+4,yy-7),fill=(255,240,120))
        page.save(OUT/f'{name}-{i//36+1}.jpg',quality=90)
        num+=len(batch)
    return num

def exact_rows(chosen, lim):
    # Every pixel on the native +4709 F150W lattice, not only coarse test points.
    xx,yy=np.meshgrid(np.arange(-80,81),np.arange(-80,81))
    selected=[]
    for ix in range(0,len(chosen),10):
        subset=chosen[ix:ix+10]
        x=np.array([int(r['x']) for r in subset]); y=np.array([int(r['y']) for r in subset])
        g7,g9=flags(x[:,None]+xx.ravel(),y[:,None]+yy.ravel())
        for row,m7,m9 in zip(subset,g7,g9):
            row['exact_native_coverage']=float(np.mean(m9))
            row['exact_native_shared_pixels']=int(np.sum(m7&m9))
            if row['exact_native_shared_pixels']==0 and row['exact_native_coverage']>=.95:
                selected.append(row)
        if len(selected)>=lim:break
    return selected[:lim]

result={}; sets={}
for name,file,lim in (('morphology','ranking.csv',108),('pairs','pairs.csv',48)):
    rows=coverage(list(csv.DictReader((R/file).open())))
    chosen=[r for r in rows if r['core_exclusive']]
    final=exact_rows(chosen,lim)
    result[name]={'ranked_all':len(rows),'native_shared_centers':sum(r['shared_center'] for r in rows),
       'native_exclusive_centers':sum(r['own_center'] and not r['shared_center'] for r in rows),
       'strict_exclusive_review_pool':len(chosen),'stamps_prepared':sheets(name,final,lim)}
    sets[name]={'ranked_receipt':rows,'fixed_review_ids':[int(r['id']) for r in final]}
result['different_fixed_reviews']=len(set(sets['morphology']['fixed_review_ids'])|set(sets['pairs']['fixed_review_ids']))
(OUT/'summary.json').write_text(json.dumps(result,indent=2))
(OUT/'coverage-selection.json').write_text(json.dumps(sets,indent=2))
print(json.dumps(result,indent=2))
