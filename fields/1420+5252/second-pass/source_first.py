"""Bounded separate source-first review beyond the published 1420+5252 anchors."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
from second_pass import BANDS,COL,get_data,extract,stretch_gray

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('field','psf','highz','out'):ap.add_argument(name,type=Path)
    o=ap.parse_args();o.out.mkdir(parents=True,exist_ok=True)
    hh,im,ww,cat,pix,K=get_data(o.field,o.psf)
    xx,yy=pix[0]
    ez={int(z[0]):z for z in np.loadtxt(next(o.field.glob('*master_eazy.zout')))}
    pub={int(s.split()[1].split('_')[-1]) for s in o.highz.read_text().splitlines() if s.startswith(('beacon_1420+5252 ','beacon_1420p5252 '))}
    idx={int(ix):i for i,ix in enumerate(cat['id'])}
    tree=cKDTree(np.c_[xx,yy]);out=[];crops=[];prior=sorted(pub)
    def sn(j,b):
        f,e=(cat[k+COL+b][j] for k in ('f_','e_'))
        return float(f/e) if e>0 and np.isfinite(f/e) else None
    pre=[]
    for ix,z in ez.items():
        if ix in pub or ix not in idx or not (6.5<=z[2]<=16.5 and z[15]>=5 and z[18]>=.65 and 0<=z[16]<=5 and z[9]>=5.0):continue
        j=idx[ix];ss=[sn(j,b) for b in BANDS]
        if any(q is None for q in ss) or min(ss[3],ss[4])<5 or max(ss[3],ss[4])<9 or ss[0]>3.5:continue
        pre.append((max(ss[3],ss[4]),ix,ss))
    pre.sort(reverse=True)
    for _,ix,ss in pre:
        j=idx[ix];n=72;x,y=round(xx[j]),round(yy[j])
        if x<n or y<n or x>=im[0].shape[1]-n or y>=im[0].shape[0]-n:continue
        data=np.asarray([extract(v,x,y,n) for v in im])
        co=np.mean((data!=0)&np.isfinite(data),axis=(1,2))
        if min(co[3:5])<.98:continue
        nb=[]
        for k in sorted(tree.query_ball_point([xx[j],yy[j]],81),key=lambda a:np.hypot(xx[a]-xx[j],yy[a]-yy[j])):
            if k==j or cat['MAG_AUTO'][k]>=26:continue
            oid=int(cat['id'][k]);z=ez.get(oid)
            if z is None or z[2]<=0:continue
            nb.append(dict(id=oid,distance_arcsec=.0315*float(np.hypot(xx[j]-xx[k],yy[j]-yy[k])),
                mag=float(cat['MAG_AUTO'][k]),zphot=float(z[2]),i=k))
        z=ez[ix]
        out.append(dict(id=ix,ra=float(cat['ra'][j]),dec=float(cat['dec'][j]),zphot=float(z[2]),
            z_68=[float(z[9]),float(z[10])],mag=float(cat['MAG_AUTO'][j]),sn=ss,coverage=co.tolist(),neighbors=nb))
        crops.append(data.astype('float32'))
        if len(out)>=12:break
    for i,r in enumerate(out):
        for nb in r['neighbors']:nb.pop('i')
    n=len(out)
    sheet=Image.new('RGB',(6*140,n*163),(18,18,18));d=ImageDraw.Draw(sheet)
    for i,(r,data) in enumerate(zip(out,crops)):
        for j,(b,g) in enumerate(zip(BANDS,data)):
            u,y=j*140,i*163
            sheet.paste(Image.fromarray(stretch_gray(g)[::-1]).resize((138,138)),(u,y+10)); d.text((u,y),b,fill='white')
        d.text((4,i*163+149),f"{r['id']}, nominal z={r['zphot']:.2f}, mag {r['mag']:.2f}; near bright IDs: "+str([(v['id'],round(v['distance_arcsec'],2)) for v in r['neighbors'][:3]]),fill='white')
    if n:sheet.save(o.out/'source-first.jpg',quality=90)
    np.savez_compressed(o.out/'source-first.npz',ids=np.asarray([r['id'] for r in out]),bands=np.asarray(BANDS),pixel_cutouts=np.asarray(crops))
    (o.out/'source-first.json').write_text(json.dumps(dict(previously_published_excluded=prior,eligible_before_wcs_n=len(pre),
        review_budget=12,reviewed=out),allow_nan=False,indent=2)+'\n')
    for h in hh:h.close()
if __name__=='__main__':main()
