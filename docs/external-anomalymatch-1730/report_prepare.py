import csv,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
name='jwst-external-03'
m={r['id']:r for r in json.load(open('manifest.json'))['items']}
rows=json.load(open(name+'-scores.json'))
fields=['rank','id','score','ra_deg','dec_deg','group','rendered_jpeg_sha256']
ranked=[]; img=Image.new('RGB',(900,660),'#111')
dr=ImageDraw.Draw(img)
historic={p.name: p for p in Path('../gravscope-1630-2325/staged').rglob('*.csv')}
print('historical CSV names',list(historic))
for r,row in enumerate(rows,1):
 fn=Path(row['filename']).name; a=m[fn]
 with open('test/'+fn,'rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
 group=a.get('field','PEARLS published holdout')
 ranked.append([r,fn,row['score'],a['ra'],a['dec'],group,sha])
 if r<=10 or 'PEARLS' in fn:
  i=r-1 if r<=10 else 10; x,y=(i%5)*180,(i//5)*220
  img.paste(Image.open('test/'+fn).resize((180,180)),(x,y));dr.text((x+3,y+184),f'{r}: {fn[:-4].split("-")[-1]}',fill='white');dr.text((x+3,y+199),f'{row["score"]:.6f}',fill='white')
with open('scored.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(fields);w.writerows(ranked)
img.save('external-review.jpg',quality=90)
