from pathlib import Path
import csv,json,statistics,hashlib,zipfile
from PIL import Image,ImageDraw
base=Path('../gravscope-controls-0230')
man=json.loads(Path('smacs-paired-inputs.json').read_text())
def scores(p):
 return [(Path(x['filename']).name,x['score']) for x in json.loads(p.read_text()) if 'SMACS0723SL-' in x['filename']]
L=scores(base/'webb-native-controls-0230-scores.json')
S=scores(Path('smacs-paired-0530-scores.json'))
assert len(L)==len(S)==12 and {x[0] for x in L}=={x[0] for x in S}
data={r['filename']:r for r in man['inputs']}; rows=[]
for rank,(f,value) in enumerate(S,1):
 ol=next(i for i,x in enumerate(L,1) if x[0]==f); before=L[ol-1][1]
 rows.append({'filename':f,'class':data[f]['role'],'long_rank':ol,'short_rank':rank,'long_score':before,'short_score':value,'score_change':value-before,'baseline_sha256':data[f]['baseline_sha256'],'replacement_sha256':data[f]['replacement_sha256']})
with open('smacs-paired-scores.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
result={'n':12,'fixed_top_n':2,'known':next(x for x in rows if x['class']=='published_positive'),'median_comparison_change':statistics.median(x['score_change'] for x in rows if x['class']!='published_positive'),'rows_improved_score':sum(x['score_change']>0 for x in rows),'old_top2':L[:2],'new_top2':S[:2]}
print(json.dumps(result,indent=2))
Path('smacs-paired-result.json').write_text(json.dumps(result,indent=2)+'\n')
sheet=Image.new('RGB',(6*226,2*245),(13,17,28)); draw=ImageDraw.Draw(sheet)
for i,r in enumerate(rows):
 y,x=divmod(i,6); x*=226;y*=245; f=r['filename']; old=Image.open(base/'test'/f).resize((108,108));new=Image.open(Path('test')/f).resize((108,108))
 sheet.paste(old,(x+4,y+4));sheet.paste(new,(x+114,y+4))
 draw.text((x+4,y+119),f.removesuffix('.png'),fill='white');draw.text((x+4,y+140),f"rank {r['long_rank']} to {r['short_rank']}",fill=(100,210,245))
sheet=sheet.crop((0,0,6*226,245+168));sheet.save('smacs-comparison.jpg',quality=89)
with zipfile.ZipFile('smacs-paired-inputs.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for f in sorted(data):
  z.write(Path('test')/f,'short/'+f)
  z.write(base/'test'/f,'long/'+f)
 for f in ['smacs-paired-inputs.json','smacs-paired-scores.csv','smacs-paired-result.json','smacs-comparison.jpg']: z.write(f)
