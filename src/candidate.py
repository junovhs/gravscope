exec(open('scan.py').read().split('for folder in sys.argv[1:]:')[0])
from scipy.ndimage import map_coordinates
from astropy.coordinates import SkyCoord
from astropy import units as uu
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from astropy.table import Table
d=pathlib.Path('beacon_1138p5748')
c=fits.getdata(glob1(d,'*master.fits'),1)
zc=Table.read(glob1(d,'*zout'),format='ascii.commented_header')
coord={i:SkyCoord(float(c[c['id']==i][0]['ra'])*uu.deg,float(c[c['id']==i][0]['dec'])*uu.deg) for i in (5872,6328,6401,6280,5597)}
P=coord[5872]; aa={i:tuple(float(k.arcsec) for k in P.spherical_offsets_to(q)) for i,q in coord.items()}
for i in aa:print(i,aa[i],np.hypot(*aa[i]),P.position_angle(coord[i]).deg)
fms=['F115W','F150W','F277W','F356W','F444W']
p=97; n=2*p+1; r=np.linspace(-p*.0315,p*.0315,n); ex,ny=np.meshgrid(r[::-1],r);g=P.spherical_offsets_by(ex*uu.arcsec,ny*uu.arcsec)
stack=[]; stretch_stack=[]
for b in fms:
 paths=list(d.glob(f'*{b}*fits')); h,a,w=read(paths[0]); x,y=w.world_to_pixel(g)
 cx,cy=int(round(np.mean(x))),int(round(np.mean(y))); a=np.array(a[cy-160:cy+161,cx-160:cx+161],float)
 cube=map_coordinates(a,[y-(cy-160),x-(cx-160)],order=1)
 stack.append(cube)
 median=np.median(cube)
 sig=1.4826*np.median(np.abs(cube-median));st=np.arcsinh((cube-median)/(2*sig));stretch_stack.append(st)
 print(b,'median,mad',median,sig)
 
fig,axs=plt.subplots(2,3,figsize=(11.4,8.1),facecolor='#10141c'); ext=[r.max(),r.min(),r.min(),r.max()]
st=axs.ravel()
for ax,k,v in zip(st,fms,stretch_stack):
 ax.imshow(v,cmap='gray',vmin=0,vmax=4.3,extent=ext,origin='lower');ax.set_title(k,color='white',fontsize=11,pad=6)
rgb=np.stack([stretch_stack[4],stretch_stack[2],stretch_stack[1]],axis=-1)
st[-1].imshow(np.clip(rgb/4.3,0,1),extent=ext,origin='lower');st[-1].set_title('RGB composite and catalog positions',color='white',fontsize=11,pad=6)
for ax in st:
 ax.set_xticks([]);ax.set_yticks([]);ax.plot([2.47,1.47],[-2.58,-2.58],color='white',lw=2);ax.text(1.95,-2.43,'1″',ha='center',color='white',fontsize=9)
 for s in ax.spines.values():s.set_color('#415065')
for i,f,c0 in [(5872,'L','#e9d47b'),(6328,'A','#61e5f2'),(6401,'B','#61e5f2'),(6280,'C','#efb0ab')]:
 x,y=aa[i];ax=st[-1];ax.add_patch(Circle((x,y),.18,edgecolor=c0,facecolor='none',lw=1.3));ax.text(x-.22,y+.18,f,color=c0,fontweight='bold',fontsize=11)
st[-1].text(-2.68,2.50,'N ↑\nE ←',ha='right',va='top',color='white',fontsize=9)
fig.text(.045,.955,'Potential gravitational lens | BEACON 1138+5748',color='white',fontsize=19,fontweight='bold')
fig.text(.045,.914,'JWST/NIRCam · program 3990 · RA 174.384430°, Dec +57.787212° (ICRS)',color='#c0cada',fontsize=11)
fig.text(.045,.075,'L: possible foreground galaxy 5872   |   A/B: two peaks in the curved feature (6328/6401)   |   C: unverified, possibly unrelated',color='#c0cada',fontsize=9.5)
fig.text(.045,.048,'Science images: NASA/ESA/CSA, STScI MAST and BEACON DR2. Display stretches differ by filter. This is not a confirmed lens.',color='#c0cada',fontsize=9)
fig.subplots_adjust(left=.045,right=.965,top=.87,bottom=.121,wspace=.035,hspace=.106);fig.savefig('BEACON-1138p5748-candidate.png',dpi=155,facecolor=fig.get_facecolor())
