"""Focused observed Webb cutouts with catalog centroids and fixed local sky.

Arguments: mosaic-dir PSF-dir output-dir. All image stamps are from original FITS;
no smoothing/foreground removal in this figure. Per-band display stretches.
The figure is a display product, not pixel-fitting input.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
from second_pass import BANDS,COL,get_data,extract,stretch_gray

CENTERS=[]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for s in ('field','psf','out'):p.add_argument(s,type=Path)
 p.add_argument('centers',nargs='+',type=int)
 o=p.parse_args(); CENTERS=o.centers
 hh,im,w,c,pix,K=get_data(o.field,o.psf)
 x,y=pix[0]; tree=cKDTree(np.c_[x,y])
 by={int(q):j for j,q in enumerate(c['id'])}
 ez={int(z[0]):z[[2,9,10]].tolist() for z in np.loadtxt(next(o.field.glob('*master_eazy.zout')))}
 cols=['F115W','F150W','F277W','F356W','F444W']
 d=176;n=63;rh=d+30
 sheet=Image.new('RGB',(len(cols)*d,rh*len(CENTERS)),(14,19,25));p=ImageDraw.Draw(sheet)
 rows=[]
 for i,ix in enumerate(CENTERS):
    j=by[ix];cx,cy=round(x[j]),round(y[j]);nb=[]
    for k in tree.query_ball_point([x[j],y[j]],n):
       oid=int(c['id'][k])
       fl=[(float(c['f_'+COL+b][k]),float(c['e_'+COL+b][k])) for b in BANDS]
       if max((f/e for f,e in fl if e>0),default=-1)<5:continue
       nb.append({'id':oid,'native_xy':[float(x[k]),float(y[k])],'ra':float(c['ra'][k]),'dec':float(c['dec'][k]),
          'mag':float(c['MAG_AUTO'][k]),'z_phot_68':ez.get(oid),'flux_err_f090_115_150_277_356_444':fl,
          'separation_arcsec':float(.0315*np.hypot(x[j]-x[k],y[j]-y[k]))})
    nb.sort(key=lambda q:q['separation_arcsec']);rows.append(dict(id=ix,neighbors=nb))
    for u,b in enumerate(cols):
       a=extract(im[BANDS.index(b)],cx,cy,n)
       st=Image.fromarray(stretch_gray(a)[::-1]).resize((d,d),Image.Resampling.BILINEAR)
       x0,y0=u*d,i*rh
       sheet.paste(st,(x0,y0+16));p.text((x0+3,y0+1),f"{b}",fill='white')
       for r in nb:
          xx,yy=r['native_xy']
          if r['id']!=ix and r['mag']>=28.6:continue
          ux=x0+d//2+round((xx-cx)*d/(2*n+1)); v=y0+16+d//2-round((yy-cy)*d/(2*n+1))
          color='#4bd9fa' if r['id']==ix else '#eed378'
          p.ellipse((ux-3,v-3,ux+3,v+3),outline=color)
          if u in (1,3):p.text((ux+3,v-9),str(r['id']),fill=color)
    p.text((4,i*rh+d+17),f"Neighborhood {ix} | 4.0 arcsec square | cyan = scan center | yellow = catalog neighbors",fill='white')
 (o.out/'focused.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
 for i in range(0,len(CENTERS),5):
    sheet.crop((0,i*rh,sheet.width,min(i+5,len(CENTERS))*rh)).save(o.out/f'focused-{i//5}.jpg',quality=90,optimize=True)
if __name__=='__main__':main()
