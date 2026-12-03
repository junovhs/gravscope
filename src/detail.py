exec(open('scan.py').read().split('for folder in sys.argv[1:]:')[0])
import matplotlib.pyplot as plt
from astropy.table import Table
for fld,i in [a.split(':') for a in sys.argv[1:]]:
 i=int(i); d=pathlib.Path(fld); table=fits.getdata(glob1(d,'*master.fits'),1)
 c=table[table['id']==i][0]
 h,b,w=read(glob1(d,'*F150W_drz_sci.fits')); h2,r,_=read(glob1(d,'*F356W_drz_sci.fits'))
 pixels=w.world_to_pixel_values(table['ra'],table['dec']); cx,cy=map(lambda f:int(round(float(f))),w.world_to_pixel_values(c['ra'],c['dec']))
 zv=Table.read(glob1(d,'*zout'),format='ascii.commented_header')
 ids={int(a['id']):a for a in zv} if 'id' in zv.colnames else {}
 near=np.hypot(pixels[0]-cx,pixels[1]-cy)<=105
 print(fld,i,c['ra'],c['dec'],'center',cx,cy,'n',np.sum(near),'z columns',zv.colnames[:8])
 for n in np.where(near)[0]:
  e=table[n]; z=ids.get(int(e['id'])); print(' ',e['id'],*[round(float(t),3) for t in [pixels[0][n]-cx,pixels[1][n]-cy,e['MAG_AUTO'],e['f_JWST_NIRCAM_MULTIPLE_F150W'],e['f_JWST_NIRCAM_MULTIPLE_F356W']]],round(float(z['z_a']),3) if z is not None and 'z_a' in z.colnames else '')
 fig,axs=plt.subplots(1,4,figsize=(14,3.8)); cut=98
 for ax,a,lab in zip(axs,[b,r,None,b],['F150W','F356W','RGB','F150W + catalog IDs']):
  if a is None:ax.imshow(plot([b,r],cx,cy,cut),extent=[-cut,cut,-cut,cut])
  else:
   u=np.array(a[cy-cut:cy+cut+1,cx-cut:cx+cut+1],float); sig=np.nanmedian(np.abs(u-np.nanmedian(u)))*1.4826
   ax.imshow(np.arcsinh(u/(3*sig+1e-9)),cmap='gray',vmin=-.4,vmax=4.,origin='lower',extent=[-cut,cut,-cut,cut])
  if 'catalog' in lab:
   for k in np.where(near)[0]:
    dx,dy=pixels[0][k]-cx,pixels[1][k]-cy;ax.plot(dx,dy,'+',color='yellow',ms=5);ax.text(dx+3,dy+3,str(table[k]['id']),color='cyan',fontsize=6)
  ax.set_title(lab);ax.set_xlim(-cut,cut);ax.set_ylim(-cut,cut);ax.set_xticks([]);ax.set_yticks([])
 fig.suptitle(f'{fld} | {i} | {c["ra"]:.6f}, {c["dec"]:.6f} | width ~6.2 arcsec')
 fig.tight_layout();fig.savefig(d/f'detail_{i}.jpg',dpi=105);plt.close(fig)
