from pathlib import Path
import json
from PIL import Image,ImageDraw
j=json.loads(Path('original/intake-receipt.json').read_text()); rows=j['rows'];print({k:v for k,v in j.items() if k not in ('rows','shards')})
j2=json.loads(Path('../gravscope-corpus-comparisons-0730/frozen-intake.json').read_text()); rs=j2.get('selected',j2.get('rows',[]))
print('comparisons',len(rs),type(rs))
if rs: print('comp keys',list(rs[0]))
rows.sort(key=lambda r:r['metadata_row'])
for start in (0,24):
 out=Image.new('RGB',(6*156,4*174),(14,17,26));d=ImageDraw.Draw(out)
 for i,r in enumerate(rows[start:start+24]):
  p=Path('original')/r.get('image','__missing__.png')
  x=(i%6)*156;y=(i//6)*174
  if p.is_file():out.paste(Image.open(p).resize((145,145)),(x+4,y+4))
  d.text((x+3,y+151),str(r['metadata_row'])+' '+str(round(r.get('png_black_fraction',0)*100,1))+'%',fill='white')
 out.save(f'review-{start//24+1}.jpg',quality=87)
