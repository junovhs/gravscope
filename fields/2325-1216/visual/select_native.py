"""Measure released 2325−1216 native masks and render the checked selection."""
import argparse,csv,gzip,json,sys
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
parser=argparse.ArgumentParser()
parser.add_argument('inputs',type=Path)
parser.add_argument('out',type=Path)
parser.add_argument('scan_source',type=Path)
a=parser.parse_args()
S={}
exec(a.scan_source.read_text().split('for folder in sys.argv[1:]:')[0],S)
P=a.inputs
out=a.out
bands=('F150W','F277W','F356W')
objs={}
for b in bands:
    for t in ('sci','rms'):
        p=next(P.glob(f'beacon_2325-1216*_{b}_drz_{t}.fits'))
        h=fits.open(p,memmap=True)
        v=next(x for x in h if x.header.get('NAXIS')==2)
        objs[b,t]=(h,v.data,WCS(v.header).celestial)
_,b,w=objs['F150W','sci']
ny,nx=b.shape
scale=float(np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix)))*3600)
t=np.linspace(0,1,7)
gx,gy=np.meshgrid(t*(nx-1),t*(ny-1))
ra,dec=w.pixel_to_world_values(gx,gy)
reg={}
for k,(_,v,p) in objs.items():
    x,y=p.world_to_pixel_values(ra,dec)
    d=float(np.nanmax(np.hypot(x-gx,y-gy)))
    reg[':'.join(k)]=d
    assert v.shape==(ny,nx) and d<.1,(k,v.shape,d)
valid=np.zeros((ny,nx),dtype=bool)
for y in range(0,ny,128):
    sl=slice(y,y+128)
    q=valid[sl]
    q[:]=True
    for k,(_,v,_) in objs.items():
        z=v[sl]
        q &= np.isfinite(z)&((z>0) if (k[1]=='rms') else (z!=0))
# Neighboring FITS header-only range supplies a prior field rectangular WCS bound.
# Unextended TAN edges are projected great-circle arcs; sample extremely dense edges and
# include native-grid center and a conservative 5-arcsec margin per cap.
def cap(w0,nx0,ny0):
    f=np.linspace(0,1,12001)
    xx=np.r_[f*(nx0-1),f*(nx0-1),f*0,f*0+nx0-1]
    yy=np.r_[f*0,f*0+ny0-1,f*(ny0-1),f*(ny0-1)]
    c=SkyCoord(*w0.pixel_to_world_values((nx0-1)*.5,(ny0-1)*.5),unit='deg')
    r0=float(np.max(c.separation(SkyCoord(*w0.pixel_to_world_values(xx,yy),unit='deg')).arcsec))
    return c,r0
buf=(P/'neighbor.header').read_bytes()
end=next(i for i in range(0,len(buf),80) if buf[i:i+8]==b'END     ')
q=fits.Header.fromstring(buf[:end+80].decode('ascii'),sep='')
qw=WCS(q).celestial
c1,d1=cap(w,nx,ny)
c2,d2=cap(qw,q['NAXIS1'],q['NAXIS2'])
gap=float(c1.separation(c2).arcsec-d1-d2-10)
if gap<0:
    raise SystemExit(f'Neighbor caps not proven disjoint: {gap}')
union=np.zeros_like(valid)
seen=set()
allr={}
over={}
ims=[objs['F150W','sci'][1],objs['F356W','sci'][1],objs['F277W','sci'][1]]
for prefix,fname,capn,step in [('morph','ranking.csv',108,36),('pair','pairs.csv',48,24)]:
    rows=list(csv.DictReader((P/fname).open()))
    chosen=[]; rejected=[]
    for i,r in enumerate(rows,1):
        r['raw_rank']=i
        x,y=int(r['x']),int(r['y'])
        cut=valid[y-80:y+81,x-80:x+81]
        if cut.shape!=(161,161) or float(cut.mean())<.82:
            rejected.append({'id':int(r['id']),'raw_rank':i,'full_stamp_valid_fraction':float(cut.sum()/161**2)})
            continue
        r['full_stamp_valid_fraction']=float(cut.mean())
        chosen.append(r);seen.add(int(r['id']))
        union[y-80:y+81,x-80:x+81]|=cut
        if len(chosen)>=capn:break
    for off in range(0,len(chosen),step):
        sub=chosen[off:off+step]; page=Image.new('RGB',(6*174,((len(sub)-1)//6+1)*192), '#181a20')
        dr=ImageDraw.Draw(page)
        for i,r in enumerate(sub):
            x,y=int(r['x']),int(r['y'])
            ox,oy=174*(i%6),192*(i//6)
            page.paste(S['plot'](ims,x,y,80),(ox,oy))
            dr.text((ox,oy+163),f"{r['raw_rank']} ID {r['id']} {r['full_stamp_valid_fraction']:.0%}",fill='white')
            if prefix=='pair':
                dr.text((ox,oy+176),f"{r['id1']}, {r['id2']}",fill='white')
                for j in ('1','2'):
                    tx=ox+80+float(r['dx'+j])
                    ty=oy+80-float(r['dy'+j])
                    dr.line((tx-4,ty-8,tx+4,ty-8),fill=(255,240,140))
        page.save(out/f'{prefix}{off//step}.jpg',quality=92)
    allr[prefix]=dict(uncut_rank_count=len(rows),chosen=chosen,rejected_before_cutoff=rejected)
res={'field':'2325-1216','shape_yx':[ny,nx],'bands':list(bands),'pixel_scale_as':scale,'wcs_registration_max_pixels':reg,'common_pixels':int(valid.sum()),'common_area_arcmin2':float(valid.sum()*scale**2/3600),'review_pixels':int(union.sum()),'review_area_arcmin2':float(union.sum()*scale**2/3600),'unique_reviewed_centers':len(seen),'selection':allr,'separation_proof':{'neighbor':'2325-1203','wcs_spherical_centers_icrs_deg':[[float(c1.ra.deg),float(c1.dec.deg)],[float(c2.ra.deg),float(c2.dec.deg)]],'wcs_spherical_center_separation_arcsec':float(c1.separation(c2).arcsec),'edge_caps_arcsec':[d1,d2],'conservative_gap_arcsec_after_10_arcsec_padding':gap}}
with gzip.open(out/'selection.json.gz','wt') as f:json.dump(res,f,indent=2)
print(json.dumps({k:v for k,v in res.items() if k!='selection'},indent=2))
for p,v in allr.items():
    print(p,len(v['chosen']),v['uncut_rank_count'],[x['id'] for x in v['chosen']])

