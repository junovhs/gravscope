from pathlib import Path
import csv
exec((Path(__import__('os').environ['GRAVSCOPE_SRC'])/'scan.py').read_text().split('for folder in sys.argv[1:]:')[0])
d=Path('.')
ims=[read(glob1(d,'*'+s+'_drz_sci.fits'))[1] for s in ['F150W','F356W','F277W']]
rr=list(csv.DictReader(open('pairs.csv')))[48:]
im=Image.new('RGB',(6*172,((len(rr)+5)//6)*193),(21,21,21));dr=ImageDraw.Draw(im)
for k,a in enumerate(rr):
 ox=k%6*172;oy=k//6*193
 im.paste(plot(ims,int(a['x']),int(a['y']),80),(ox,oy));dr.text((ox+2,oy+161),f"{k+49} {a['id']} / {a['id1']} / {a['id2']}",fill='white')
 dr.text((ox+2,oy+176),f"{float(a['zl']):.2f}, {float(a['z1']):.2f}, {float(a['z2']):.2f}",fill='white')
 for j in [1,2]:
  xx=ox+80+float(a[f'dx{j}']);yy=oy+80-float(a[f'dy{j}']);dr.line((xx-4,yy-9,xx+4,yy-9),fill=(255,240,120))
im.save('pair2.jpg',quality=90)
