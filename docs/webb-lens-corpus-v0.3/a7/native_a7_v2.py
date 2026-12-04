#!/usr/bin/env python3
"""Strict bounded IRSA FITS intake for the public COSMOS-Web v0.8 A7 products."""
import argparse,concurrent.futures,csv,hashlib,io,json,math,re,urllib.request,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw
warnings.filterwarnings('ignore', category=FITSFixedWarning)
P=[dict(id='COSJ095917+015424',role='published_model_backed_positive',ra=149.821462195,dec=1.906873033,einstein_arcsec=.578),
 dict(id='COSJ095920+015851',role='published_model_backed_positive',ra=149.833887486,dec=1.980927007,einstein_arcsec=.448)]
BASE='https://irsa.ipac.caltech.edu/data/COSMOS/images/COSMOS-Web_Jan24/NIRCam/v0.8/sci_mosaics/'
B={'f115w':'30mas','f150w':'30mas','f277w':'60mas','f444w':'60mas'}
N=96;pix=.06; CAP=24*1024**2
def sha(b):return hashlib.sha256(b).hexdigest()
def get(u,lo,hi,identity=None):
 assert 0<=lo<=hi and hi-lo+1<=CAP,(lo,hi)
 with urllib.request.urlopen(urllib.request.Request(u,headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'}),timeout=23) as r:
  rg=r.headers.get('Content-Range',''); m=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',rg)
  assert r.status==206 and m and tuple(map(int,m.groups()[:2]))==(lo,hi), (u,r.status,rg)
  assert r.headers.get('Content-Encoding','identity').lower()=='identity'
  this=(int(m[3]),r.headers.get('ETag'),r.headers.get('Last-Modified'))
  assert identity is None or identity==this,(identity,this)
  d=r.read(hi-lo+2);assert len(d)==hi-lo+1
  return d,this,dict(http=206,content_range=rg,sha256=sha(d),bytes=len(d))
def header(k):
 b,kind=k; u=f'{BASE}mosaic_nircam_{b}_COSMOS-Web_{B[b]}_A7_v0_8_{kind}.fits'
 d,e,rr=get(u,0,23039)
 offs=next(i for i in range(0,len(d),80) if d[i:i+8]==b'END     ')
 start=(offs+80+2879)//2880*2880
 h=fits.Header.fromstring(d[:start].decode('ascii'),sep='')
 w=WCS(h).celestial
 assert h['NAXIS']==2 and h['BITPIX']==-32 and h.get('BSCALE',1)==1 and h.get('BZERO',0)==0 and not h.get('ZIMAGE',False)
 assert start+4*h['NAXIS1']*h['NAXIS2']<=e[0]
 rec=dict(url=u,kind=kind,filter=b,shape_yx=[h['NAXIS2'],h['NAXIS1']],units=h.get('BUNIT'),fits_data_offset=start,
          original_bytes=e[0],etag=e[1],last_modified=e[2],header_sha256=sha(d[:start]),header_range=rr)
 return h,w,e,rec
def grid(r,w):
 g=WCS(naxis=2);g.wcs.crpix=[(N+1)/2]*2;g.wcs.crval=[r['ra'],r['dec']];g.wcs.cdelt=[-pix/3600,pix/3600];g.wcs.ctype=['RA---TAN','DEC--TAN']
 yy,xx=np.mgrid[:N,:N];x,y=w.world_to_pixel_values(*g.pixel_to_world_values(xx,yy))
 return g,x,y
def inside(h,w,r):
 try:
  _,x,y=grid(r,w)
  return min(x.min(),y.min())>=1 and x.max()<h['NAXIS1']-2 and y.max()<h['NAXIS2']-2
 except Exception:return False
def crop(k,meta,r):
 h,w,e,s=meta;assert inside(h,w,r)
 g,x,y=grid(r,w);ra,dec=w.pixel_to_world_values(x,y);x2,y2=g.world_to_pixel_values(ra,dec)
 yy,xx=np.mgrid[:N,:N];closure=float(np.max(np.hypot(x2-xx,y2-yy)));assert closure<1e-3,closure
 ix=int(np.floor(x.min()));ex=int(np.ceil(x.max()))+1;iy=int(np.floor(y.min()));ey=int(np.ceil(y.max()))+1
 nx=h['NAXIS1'];base=s['fits_data_offset'];lo=base+4*(iy*nx+ix);hi=base+4*((ey-1)*nx+ex)-1
 blob,_,q=get(s['url'],lo,hi,e)
 raw=np.ndarray((ey-iy,ex-ix),dtype='>f4',buffer=blob,strides=(nx*4,4)).copy()
 rec=dict(x0=ix,y0=iy,width=ex-ix,height=ey-iy,native_big_endian_sha256=sha(raw.tobytes()),row_span=q,wcs_closure_grid_pixels=closure)
 return raw,x-ix,y-iy,rec
def percentile_mtf(v,alpha):
 lo,hi=np.percentile(v,[2.,99.8]); assert hi>lo
 x=np.clip((v-lo)/(hi-lo),0,1);mu=np.clip(x.mean(),1e-6,1-1e-6);m=mu*(1-alpha)/(mu*(1-2*alpha)+alpha)
 return (m-1)*x/((2*m-1)*x-m)
def controls(meta):
 p=Path('../gravscope-corpus-comparisons-0730/comparison-manifest.csv')
 def dist(a,b):
  return math.hypot((a['ra']-b['ra'])*math.cos(math.radians(a['dec'])),a['dec']-b['dec'])*3600
 found=[]
 for q in csv.DictReader(p.open()):
  if q['review_decision']!='nominal_visual':continue
  x=dict(id='comparison-'+q['review_id'],role='provisional_visual_nominal',ra=float(q['ra_icrs_deg']),dec=float(q['dec_icrs_deg']),
   original_author_png=q['filename'],original_author_sha256=q['sha256'],author_seg_area=float(q['seg_area_px']))
  if all(inside(h,w,x) for h,w,_,_ in meta.values()) and min(dist(x,y) for y in P)>18:found.append(x)
 pick=[]
 for t in P:
  use=next((r for r in sorted(found,key=lambda r:dist(t,r)) if all(dist(r,q)>12 for q in pick)),None)
  if use:pick.append(use|dict(matched_to=t['id'],separation_arcsec=dist(t,use)))
 return pick,found
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--headers-only',action='store_true');a=p.parse_args()
 if a.out:a.out.mkdir(parents=True,exist_ok=True)
 ks=[(b,k) for b in B for k in ('sci','wht')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
  tasks={k:pool.submit(header,k) for k in ks};meta={k:t.result() for k,t in tasks.items()}
  # Separate WHT files lack independent WCS. Require matched dimensions and empirical mask registration.
  def audit(b):
   sh,sw,se,sr=meta[b,'sci'];wh,ww,we,wr=meta[b,'wht']
   assert sh.get('EXTNAME')=='SCI' and wh.get('EXTNAME')=='WHT' and ww.naxis==0
   assert sr['shape_yx']==wr['shape_yx']
   ny,nx=sr['shape_yx']; checks=[]
   for yy in (round(.15*ny),round(.50*ny),round(.85*ny)):
    vv=[]; ranges=[]
    for rec,e in ((sr,se),(wr,we)):
     lo=rec['fits_data_offset']+4*yy*nx;raw,_,rr=get(rec['url'],lo,lo+4*nx-1,e)
     vv.append(np.frombuffer(raw,dtype='>f4'));ranges.append(rr)
    sv=np.isfinite(vv[0])&(vv[0]!=0);wv=np.isfinite(vv[1])&(vv[1]>0)
    checks.append(dict(y=yy,pixels=nx,sci_declared_nonzero=int(sv.sum()),wht_positive=int(wv.sum()),
                       mismatch=int(np.count_nonzero(sv!=wv)),SCI=ranges[0],WHT=ranges[1]))
   n=sum(q['pixels'] for q in checks); active=sum(q['wht_positive'] for q in checks)
   agree=1-sum(q['mismatch'] for q in checks)/n
   evidence=dict(wht_native_celestial_axes=ww.naxis,wht_wcs_source='companion SCI same-pixel convention, not separate WCS',
                 registration_probe=checks,mask_agreement=agree,probe_has_positive_and_blank=active>=32 and n-active>=32)
   print('MASK_REGISTRATION',b,json.dumps(evidence),flush=True)
   assert agree>=.999 and evidence['probe_has_positive_and_blank'],(b,evidence)
   return wh,sw,we,wr|evidence
  audits={b:pool.submit(audit,b) for b in B}
  for b,t in audits.items():meta[b,'wht']=t.result()
  c,all_c=controls(meta); rows=P+c
  products={'.'.join(k): z[3] for k,z in meta.items()}
  print('A7_HEADERS',json.dumps(products),flush=True)
  print('COHORT',json.dumps(dict(in_bounds_nominal_count=len(all_c),selected=rows)),flush=True)
  if a.headers_only:return
  result=[]; gallery=[]
  for row in rows:
   try:
    cis={k:pool.submit(crop,k,meta[k],row) for k in ks};data={k:t.result() for k,t in cis.items()}
    native={k[0]+'_'+k[1]:v[0] for k,v in data.items()}
    qc={}; rendered=[]
    for b,alpha in zip(B,(.27,.25,.23,.25)):
     s,x,y,sr=data[b,'sci'];w,wx,wy,wr=data[b,'wht'];valid=np.isfinite(s)&np.isfinite(w)&(w>0)
     aligned=(sr['x0'],sr['y0'],s.shape)==(wr['x0'],wr['y0'],w.shape) and np.max(np.hypot(x-wx,y-wy))<1e-3
     assert aligned,f'{row["id"]} {b} SCI/WHT alignment failed'
     yy=np.floor(y).astype(int);xx=np.floor(x).astype(int)
     supported=valid[yy,xx]&valid[yy+1,xx]&valid[yy,xx+1]&valid[yy+1,xx+1]
     n=int(supported.sum());qc[b]=dict(grid_valid=n,grid_total=N*N,native_valid=int(valid.sum()),native_total=int(valid.size),
              SCI=sr,WHT=wr)
     if n==N*N:rendered.append(percentile_mtf(map_coordinates(s.astype(float),[y,x],order=1,mode='constant',cval=np.nan),alpha))
    passed=len(rendered)==4;rg=None
    if passed:
     v1,v2,v3,v4=rendered
     rgb=np.rint(255*np.stack([v4,v3,.3*v1+.7*v2],axis=-1)[::-1]).astype(np.uint8)
     im=Image.fromarray(rgb).resize((224,224),Image.Resampling.BILINEAR)
     buff=io.BytesIO();im.save(buff,format='PNG');rg=sha(buff.getvalue())
     if a.out:(a.out/(row['id']+'.png')).write_bytes(buff.getvalue())
     gallery.append((row['id'],im))
    if a.out:
     np.savez_compressed(a.out/(row['id']+'-native.npz'),**native)
    result.append(row|dict(cohort='matched_native_QA_only',four_band_grid_gate=passed,matched_rgb224_sha256=rg,bands=qc))
    print('ROW',json.dumps(row|dict(complete=passed,valid={k:v['grid_valid'] for k,v in qc.items()})),flush=True)
   except Exception as e0:
    result.append(row|dict(four_band_grid_gate=False,error=str(e0)))
    import traceback;traceback.print_exc();print('ROW_ERROR',row['id'],repr(e0),flush=True)
  out=dict(dataset='COSMOS-Web NIRCam IRSA v0.8',tile='A7',reviewed_state='native image QA, no binary-label admission or inference',
   render=dict(grid_shape=[N,N],arcsec_per_pix=pix,scale='2-99.8 percentile MTF each band', RGB=['F444W','F277W','0.3*F115W+0.7*F150W'],rescale='96 to 224 bilinear'),
   selection=dict(exact_model_rows=P,prior_visual_nominals_in_bounds=len(all_c),nominals=c),products=products,rows=result)
  if a.out:
   (a.out/'native-a7.json').write_text(json.dumps(out,indent=2)+'\n')
   (a.out/'parent-fits-headers.json').write_text(json.dumps({'.'.join(k):h[0].tostring() for k,h in meta.items()},indent=2)+'\n')
   if gallery:
    sheet=Image.new('RGB',(224*len(gallery),250),(16,20,32));d=ImageDraw.Draw(sheet)
    for i,(id,im) in enumerate(gallery):sheet.paste(im,(224*i,0));d.text((224*i+5,230),id,fill='white')
    sheet.save(a.out/'native-a7-review.jpg',quality=92)
  print('FINAL',sum(x['four_band_grid_gate'] for x in result),'of',len(rows),flush=True)
if __name__=='__main__':main()
