from pathlib import Path
exec(Path(__file__).with_name('scan.py').read_text().split('for folder in sys.argv[1:]:')[0])
from astropy.table import Table
for folder in sys.argv[1:]:
 d=pathlib.Path(folder); h,t,w=read(glob1(d,'*F150W_drz_sci.fits')); h2,u,w2=read(glob1(d,'*F356W_drz_sci.fits')); ims=[t,u]
 if list(d.glob('*F277W_drz_sci.fits')): h3,v,_=read(glob1(d,'*F277W_drz_sci.fits'));ims.append(v)
 cat=fits.getdata(glob1(d,'*master.fits'),1); zt=Table.read(glob1(d,'*zout'),format='ascii.commented_header'); zD={int(a['id']):(float(a['z_a']),float(a['l68']),float(a['u68'])) for a in zt}
 za=np.array([zD.get(int(i),(np.nan,np.nan,np.nan)) for i in cat['id']]);names=[s[12:] for s in cat.names if s.startswith('flux_aper_0_JWST')]
 fs=np.array([cat['flux_aper_0_'+s] for s in names],float).T; es=np.array([cat['fluxerr_aper_0_'+s] for s in names],float).T
 fs[es<=0]=np.nan;es[es<=0]=np.nan
 m=np.sqrt(np.nansum((np.maximum(0,fs)/es)**2,axis=1)); nr=np.nansum(fs**2,axis=1)**.5
 tt=fs/nr[:,None];err=es/nr[:,None]
 x,y=w.world_to_pixel_values(cat['ra'],cat['dec']); iv=np.where(np.isfinite(x+y)&(m>16)&(cat['flag_detect']>0))[0]; kd=cKDTree(np.c_[x[iv],y[iv]])
 a=np.array(cat['a_image'],float); b=np.array(cat['b_image'],float);theta=np.deg2rad(cat['theta']); mag=cat['MAG_AUTO']
 npx,npy=t.shape[1],t.shape[0];valid=(x>85)&(x<npx-86)&(y>85)&(y<npy-86)&(cat['flag_detect']>0)&(mag>19.5)&(mag<25.8)&(cat['class_star']<.70)&(cat['flux_radius']>3)
 out=[]
 for i in np.where(valid)[0]:
  n=iv[kd.query_ball_point((x[i],y[i]),74)];dx=x[n]-x[i];dy=y[n]-y[i];rad=np.hypot(dx,dy)
  n=n[(rad>6)&(mag[n]>mag[i]-.5)&(mag[n]<28)&(cat['class_star'][n]<.95)]
  if len(n)<2:continue
  dx=x[n]-x[i];dy=y[n]-y[i];phi=np.arctan2(dy,dx);r0=np.hypot(dx,dy)
  colorD=tt[n,None,:]-tt[None,n,:]; nv=np.sum(np.isfinite(colorD),axis=-1)
  chi=np.nansum(colorD**2/(err[n,None,:]**2+err[None,n,:]**2+.045**2),axis=-1)/np.maximum(nv-1,1)
  angular=np.cos(phi[:,None]-phi[None,:]);rs=r0[:,None]+r0[None,:]
  valid2=(angular<-.80)&(rs>17)&(rs<125)&(nv>=3)
  tang=np.clip(-np.cos(2*(theta[n]-phi)),0,1)*np.clip(1-b[n]/np.maximum(a[n],.01),0,1)
  distinct=np.sqrt(np.nansum((tt[i]-tt[n])**2,axis=-1)); gd=np.clip((distinct-.12)/.40,0,1)
  zfactor=np.where(za[n,0]>za[i,0]+.15,1.18,.85)
  sc=np.where(valid2,np.exp(-chi/2)*(-angular)**3*np.exp(-.35*np.abs(np.log(r0[:,None]/r0[None,:])))*(.25+np.maximum(tang[:,None],tang[None,:]))*(.25+np.minimum(gd[:,None],gd[None,:]))*np.sqrt(zfactor[:,None]*zfactor[None,:]),0)
  i1,i2=np.unravel_index(np.argmax(sc),sc.shape)
  if sc[i1,i2]>.035:
   out.append((float(sc[i1,i2]),int(cat[i]['id']),float(cat[i]['ra']),float(cat[i]['dec']),round(x[i]),round(y[i]),int(cat[n[i1]]['id']),int(cat[n[i2]]['id']),round(float(chi[i1,i2]),3),float(za[i,0]),float(za[n[i1],0]),float(za[n[i2],0]),float(x[n[i1]]-x[i]),float(y[n[i1]]-y[i]),float(x[n[i2]]-x[i]),float(y[n[i2]]-y[i])))
 out.sort(reverse=True)
 with open(d/'pairs.csv','w') as f:
  z=csv.writer(f);z.writerow(['score','id','ra','dec','x','y','id1','id2','chi','zl','z1','z2','dx1','dy1','dx2','dy2']);z.writerows(out)
 print(folder,'pair-selected',len(out),flush=True)
 for j in range(0,min(len(out),48),24):
  page=Image.new('RGB',(6*172,4*193),(21,21,21));draw=ImageDraw.Draw(page)
  for k,row in enumerate(out[j:j+24]):
   val,i,ra,de,cx,cy,j1,j2,chi,zl,z1,z2,x1,y1,x2,y2=row;ox=k%6*172;oy=k//6*193
   page.paste(plot(ims,cx,cy,80),(ox,oy));draw.text((ox+1,oy+163),f'{j+k+1} {i} alts {j1}, {j2}',fill='white');draw.text((ox+1,oy+176),f'{zl:.2f}, {z1:.2f}, {z2:.2f}',fill='white')
   for xx,yy in [(x1,y1),(x2,y2)]:
    xx+=ox+80;yy=oy+80-yy; draw.line((xx-4,yy-9,xx+4,yy-9),fill=(255,240,120))
  page.save(d/f'pair{j//24}.jpg',quality=90)
