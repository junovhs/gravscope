from pathlib import Path
import csv
p=Path('/tmp/lens/gravscope/src/scan.py')
exec(p.read_text().split('for folder in sys.argv[1:]:')[0])
d=Path('2304-6250')
ims=[]
for band in ('F150W','F356W','F277W'):
 h,im,w=read(glob1(d,f'*{band}_drz_sci.fits'));ims.append(im)
pairs=list(csv.DictReader((d/'pairs.csv').open()))
for j in range(48,len(pairs),24):
 page=Image.new('RGB',(6*172,4*193),(21,21,21));draw=ImageDraw.Draw(page)
 for k,row in enumerate(pairs[j:j+24]):
  cx,cy=(int(row[i]) for i in ('x','y')); ox=k%6*172;oy=k//6*193
  page.paste(plot(ims,cx,cy,80),(ox,oy))
  draw.text((ox+1,oy+163),f"{j+k+1} {row['id']} alts {row['id1']}, {row['id2']}",fill='white')
  draw.text((ox+1,oy+176),', '.join(f"{float(row[i]):.2f}" for i in ('zl','z1','z2')),fill='white')
  for xx,yy in [(float(row[f'dx{i}']),float(row[f'dy{i}'])) for i in (1,2)]:
   xx+=ox+80;yy=oy+80-yy;draw.line((xx-4,yy-9,xx+4,yy-9),fill=(255,240,120))
 page.save(d/f'pair{j//24}.jpg',quality=90)
