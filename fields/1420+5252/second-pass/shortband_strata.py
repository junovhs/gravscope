"""Inspect two explicitly difficult complementary strata not guaranteed by score-only review."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from second_pass import BANDS,get_data,extract,stretch_gray,score,bestmap

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for s in ('field','psf','out'):p.add_argument(s,type=Path)
 o=p.parse_args()
 hh,im,w,c,pix,K=get_data(o.field,o.psf)
 x,y=pix[0];by={int(q):j for j,q in enumerate(c['id'])}
 first=json.loads((o.out/'scan-receipt.json').read_text()); seen={r['id'] for r in first['observed']}
 pool=list(csv.DictReader((o.out/'all-scores.csv').open())); pool.sort(key=lambda r:float(r['joint277356']),reverse=True)
 samples={
    'weak_F150W_catalog_with_native_coverage':[r for r in pool if (not r['F150W_catalog_snr'] or float(r['F150W_catalog_snr'])<=5) and r['v2_150356']],
    'incomplete_F150W_native_patch':[r for r in pool if not r['v2_150356']],
 }
 candidates=[]
 for name,rows in samples.items():
    count=0
    for r in rows:
      ix=int(r['id'])
      if ix in seen:continue
      seen.add(ix);candidates.append((name,r));count+=1
      if count>=10:break
 d=145;n=65;rh=d+38
 info=[];pixels=[]
 for i,(name,row) in enumerate(candidates):
    if i%10==0:
       sheet=Image.new('RGB',(6*d,rh*10),(14,18,22));pp=ImageDraw.Draw(sheet)
    j=by[int(row['id'])];cx,cy=round(x[j]),round(y[j])
    data=[extract(v,cx,cy,n) for v in im];pixels.append(data)
    zz={b:np.nan_to_num(extract(im[BANDS.index(b)],cx,cy)) for b in ('F277W','F356W')}
    S,*_=score(zz,K);val,tid=S['joint277356'];dx,dy=bestmap(tid)
    cs=[]
    for k,(band,a) in enumerate(zip(BANDS,data)):
       xx,y0=k*d,i%10*rh
       panel=Image.fromarray(stretch_gray(a)[::-1]).resize((d,d))
       sheet.paste(panel,(xx,y0+12));pp.text((xx+4,y0),band,fill='white')
       cx0=xx+d//2+round((2*dx-.5)*d/(2*n+1));cy0=y0+12+d//2-round((2*dy-.5)*d/(2*n+1))
       pp.ellipse((cx0-3,cy0-3,cx0+3,cy0+3),outline='#67ebee')
       cs.append(float(np.mean(np.isfinite(a)&(a!=0))))
    pp.text((4,i%10*rh+d+14),f"{row['id']} | {name} | legacy rank {row['legacy_rank']} | blue coverage {cs[BANDS.index("F150W")]:.3f} | F150W S/N {row['F150W_catalog_snr']}",fill='white')
    info.append(dict(candidate=row,stratum=name,coverage=cs,selected_ridge_dxdy_arcsec=[.063*dx,.063*dy]))
    if i%10==9 or i==len(candidates)-1:sheet.save(o.out/f'strata-{i//10}.jpg',quality=90,optimize=True)
 (o.out/'strata.json').write_text(json.dumps(dict(pool_counts={n:len(v) for n,v in samples.items()},
    observed=info),indent=2)+'\n')
 np.savez_compressed(o.out/'strata.npz',ids=[r['candidate']['id'] for r in info],bands=BANDS,data=np.array(pixels,dtype='float32'))
 for h in hh:h.close()
if __name__=='__main__':main()
