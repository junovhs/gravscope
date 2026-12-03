import csv,json,math
from pathlib import Path
import numpy as np
from imaging import load
A={a['id']:a for a in csv.DictReader(open('in/anchors.csv'))}
J=json.load(open('out/foreground-joins.json'))
P=list(csv.DictReader(open('out/minerva-neighbors.csv')))
bands='F090W F115W F150W F200W F277W F356W F410M F444W'.split()
def base_stats(t,ra,dec,rad, pix=None):
 i,w,sky,mask,rec=t;sc=rec['scale_arcsec']
 x,y=sky.world_to_pixel_values(float(ra),float(dec)) if pix is None else pix
 rmax=int(np.ceil(.46/sc))+1
 yl,yh,xl,xh=max(0,int(y)-rmax),min(i.shape[0],int(y)+rmax+1),max(0,int(x)-rmax),min(i.shape[1],int(x)+rmax+1)
 if yh<=yl or xh<=xl:return None
 yy,xx=np.mgrid[yl:yh,xl:xh]
 dd=np.hypot(xx-x,yy-y)*sc
 k=(dd<=rad);b=(dd>=rad+.07)&(dd<=rad+.22);v=mask[yl:yh,xl:xh]
 if not k.any() or not b.any() or (v&k).sum()!=k.sum() or (v&b).sum()<.8*b.sum() or xl==0 or yl==0 or yh==i.shape[0] or xh==i.shape[1]:return None
 z=i[yl:yh,xl:xh]
 fl=float((z[k]-np.median(z[v&b])).sum())
 wt=w[yl:yh,xl:xh][k]
 return fl,float(np.sqrt(np.sum(1/wt))),int(k.sum())
def aperture(t, ra,dec,rad,skycat):
 i,w,sky,mask,rec=t;sc=rec['scale_arcsec']
 x,y=sky.world_to_pixel_values(float(ra),float(dec))
 st=base_stats(t,ra,dec,rad)
 if st is None:return None
 # Sample a nonoverlapping mini-grid with centers 0.44 arcsec apart, max 1.25 arcsec
 # from aperture, rejecting registered MINERVA neighbors within 0.30.
 shifts=np.arange(-1.32,1.321,.44)/sc
 xy=[(float(u),float(v)) for u,v in (sky.world_to_pixel_values(float(q['ra']),float(q['dec'])) for q in skycat)]
 skyflux=[]
 for dx in shifts:
  for dy in shifts:
   if not .43/sc<=np.hypot(dx,dy)<=1.32/sc:continue
   if any(np.hypot(x+dx-u,y+dy-v)*sc<.30 for u,v in xy):continue
   p=base_stats(t,ra,dec,rad,pix=(x+dx,y+dy))
   if p is not None:skyflux.append(p[0])
 st=np.array(st)
 sig=float(1.4826*np.median(np.abs(np.array(skyflux)-np.median(skyflux)))) if len(skyflux)>=10 else None
 sig=max(float(st[1]),sig) if sig and np.isfinite(sig) else None
 return dict(flux=float(st[0]),formal_diag_err=float(st[1]),empirical_err_floor=sig,sky_apertures=len(skyflux),snr_floor=float(st[0])/sig if sig else None)
def offset(center, image, f, a):
 # Exact local WCS directions in 0.05" pixels; valid across these small stamps.
 w=T0[2]
 c=np.array(w.world_to_pixel_values(float(center['ra']),float(center['dec'])))
 d=np.array(w.world_to_pixel_values(float(image['ra']),float(image['dec'])))-c
 an=a*math.pi/180
 p=c-f*np.array([[math.cos(an),-math.sin(an)],[math.sin(an),math.cos(an)]])@d
 return list(map(float,w.pixel_to_world_values(*p)))
R=[]
for q in J:
 if q['sep']>3 or q['anchor']=='DIMA-49028':continue
 a=A[q['anchor']]; rr=load(a)
 T0=rr['F277W']
 skycat=[x for x in P if x['anchor']==q['anchor']]
 for rad in [.13,.18,.23]:
  fst={b:aperture(t,a['ra'],a['dec'],rad,skycat) for b,t in rr.items()}
  fore={b:aperture(t,q['ra'],q['dec'],rad,skycat) for b,t in rr.items()}
  for f in [.30,.45,.60,.75,.90]:
   for ang in [-30,-15,0,15,30]:
    lon,lat=offset(q,a,f,ang)
    snd={b:aperture(t,lon,lat,rad,skycat) for b,t in rr.items()}
    res={'id':a['id'],'foreground_srcid':q['srcid'],'foreground_z':q['z'],'sep':q['sep'],'expected_ba':f,'angle_deg':ang,'aperture_rad_arcsec':rad,'ra':lon,'dec':lat,'source_a':fst,'foreground':fore,'trial_b':snd}
    cmp={}
    for b in snd:
     s,sb=fst[b],snd[b]
     if s is None or sb is None or s['empirical_err_floor'] is None or sb['empirical_err_floor'] is None:continue
     rr0=sb['flux']/s['flux'] if s['flux']>0 else None
     sig=float(np.hypot(f*s['empirical_err_floor'],sb['empirical_err_floor']))
     cmp[b]={'ba_ratio':rr0,'predicted_b_flux':f*s['flux'],'delta_no_cov_snr':(sb['flux']-f*s['flux'])/sig, 'b_upper3_a_ratio':(max(0.,sb['flux'])+3*sb['empirical_err_floor'])/s['flux'] if s['flux']>0 else None}
    res['comparison']=cmp;R.append(res)
Path('out/sis-counterimage-screen.json').write_text(json.dumps(R,indent=1)+'\n')
for ai in sorted(set(r['id'] for r in R)):
 rr=[r for r in R if r['id']==ai and r['aperture_rad_arcsec']==.18]
 print(ai,'A',[(b,round(v['flux'],2) if v else None,round(v['snr_floor'],1) if v and v['snr_floor'] is not None else None) for b,v in rr[0]['source_a'].items()])
 print('trial all-band sig≥3 counts',len([r for r in rr if all(r['trial_b'].get(b) and r['trial_b'][b]['snr_floor'] and r['trial_b'][b]['snr_floor']>=3 for b in ['F200W','F277W','F356W','F444W'])]))
 for b in ['F200W','F277W','F356W','F444W']:
  li=[r['comparison'][b] for r in rr if b in r['comparison'] and r['comparison'][b]['ba_ratio'] is not None]
  if li:print(b,len(li), (round(min(v['ba_ratio'] for v in li),3),round(max(v['ba_ratio'] for v in li),3)), 'max upper',round(max(v['b_upper3_a_ratio'] for v in li),3))
 print('strict excluded two longwave',len([r for r in rr if sum(v['delta_no_cov_snr']<-3 for b,v in r['comparison'].items() if b in ['F200W','F277W','F356W','F444W'])>=2]))
