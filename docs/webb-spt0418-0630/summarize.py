import json,csv,statistics,zipfile
from pathlib import Path
from PIL import Image,ImageDraw
m=json.loads(Path('frozen-inputs.json').read_text()); specs={r['filename']:r for r in m['inputs']}
def rank(arm):
 j=json.loads(Path(f'spt0418-{arm}-0630-scores.json').read_text())
 return {Path(r['filename']).name:(i,r['score']) for i,r in enumerate(j,1)}
x=rank('long');y=rank('short')
assert set(specs)==set(x)==set(y) and len(x)==12
rows=[{'filename':f,'class':specs[f]['role'],'long_rank':x[f][0],'long_score':x[f][1],'short_rank':y[f][0],'short_score':y[f][1],'delta':y[f][1]-x[f][1]} for f in sorted(x,key=lambda f:x[f][0])]
with open('matched-scores.csv','w') as fp:
 w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
result={'fields':1,'inputs_per_arm':len(rows),'fixed_top_n':2,
        'known':next(r for r in rows if r['class']=='published_positive'),
        'median_unlabeled_delta':statistics.median(r['delta'] for r in rows if r['class']=='unlabeled_comparison'),
        'long_top_2':rows[:2],'short_top_2':sorted(rows,key=lambda r:r['short_rank'])[:2]}
Path('result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
sheet=Image.new('RGB',(6*226,2*146),(13,17,28));d=ImageDraw.Draw(sheet)
for i,r in enumerate(rows):
 yy,xx=divmod(i,6);xx*=226;yy*=146
 for j,a in enumerate(['long','short']):sheet.paste(Image.open(Path(a)/r['filename']).resize((108,108)),(xx+4+110*j,yy+4))
 d.text((xx+4,yy+114),r['filename'][:-4],fill='white')
 d.text((xx+4,yy+129),f"rank {r['long_rank']} to {r['short_rank']}",fill=(100,210,245))
sheet.save('paired-review.jpg',quality=87)
with zipfile.ZipFile('spt0418-inputs.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for a in ['long','short']:
  for f in sorted(Path(a).glob('*.png')):z.write(f,str(f))
