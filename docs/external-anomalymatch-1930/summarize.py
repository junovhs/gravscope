"""Read official ESA scores: fixed ranks, no new detector or post hoc weight."""
import csv,json,os,sys
from pathlib import Path
from scipy.stats import spearmanr
from PIL import Image,ImageDraw
data=json.load(open('inputs.json'))
inputs={r['id']:r for r in data['items'] if r['inference_included']}
models=sys.argv[1:]
def load(n):
 raw=json.load(open(f'{n}-scores.json'))
 rows={Path(r['filename']).stem:float(r['score']) for r in raw}
 assert set(rows)==set(inputs) and len(rows)==len(raw)
 ran=sorted([k for k in rows if inputs[k]['group'] not in ('red_ring_transfer','opened_regression')],key=lambda k:(-rows[k],k))
 ranked={k:i for i,k in enumerate(ran,1)}
 return rows,ranked,ran
runs={n:load(n) for n in models}
nr=len(runs[models[0]][2])
allpub={r['id'] for r in inputs.values() if r['group']!='nominal'}
ids=sorted(inputs.keys(),key=lambda k:(runs[models[0]][1].get(k,999),k))
info={'same_survey_ranking_denominator':nr,'review_budget':5,'model_summaries':{}}
with open('paired-scores.csv','w') as f:
 w=csv.writer(f)
 w.writerow(['id','group','ra_deg','dec_deg','same_survey_stratum','f444w_mag_ab','input_jpeg_sha256']+[x for n in models for x in (n+'_score',n+'_same_survey_rank',n+'_rank_vs_nominal_plus_target')])
 for k in ids:
  r=inputs[k]
  def cols(name):
   scores,ranks,_=runs[name]
   comparison=1+sum(v>scores[k] or (v==scores[k] and j<k) for j,v in scores.items() if j!=k and inputs[j]['group']=='nominal')
   return [scores[k],ranks.get(k,''),comparison]
  w.writerow([k,r['group'],r['ra'],r['dec'],r.get('stratum',''),r.get('f444w_mag_ab',''),r['jpeg_sha256']]+[x for n in models for x in cols(n)])
for n,(scores,ranks,ran) in runs.items():
 fresh={k:ranks[k] for k in ran if inputs[k]['group']=='fresh_positive'}
 info['model_summaries'][n]=dict(scored=len(scores),fresh_ranks=fresh,fresh_in_budget=sum(r<=5 for r in fresh.values()),critical_cutoff=scores[ran[4]],budget_rows=[{k:scores[k]} for k in ran[:5]],specials={k:dict(score=scores[k],same_survey_rank=ranks.get(k),group=inputs[k]['group']) for k in sorted(allpub)})
if len(models)==2:
 a,b=[runs[m][0] for m in models]
 info['spearman_same_survey']=float(spearmanr([a[k] for k in runs[models[0]][2]],[b[k] for k in runs[models[0]][2]]).statistic)
 info['top5_overlap']=len(set(runs[models[0]][2][:5])&set(runs[models[1]][2][:5]))
Path('summary.json').write_text(json.dumps(info,indent=2)+'\n')
for n in models:
 scores,ranks,ranked=runs[n]
 sel=ranked[:5]+[k for k in sorted(allpub) if k not in ranked[:5]]
 I=Image.new('RGB',(950,((len(sel)+4)//5)*224),'#0b111b');d=ImageDraw.Draw(I)
 for i,k in enumerate(sel):
  x=(i%5)*190;y=(i//5)*224
  I.paste(Image.open('test/'+k+'.jpg').resize((190,190)),(x,y));d.text((x+3,y+195),f'{ranks.get(k,"ext")} {k}',fill='#ffffff');d.text((x+3,y+209),f'{scores[k]:.6f} {inputs[k]["group"]}',fill='#b9d6fe')
 I.save(n+'-review.jpg',quality=85)
print(json.dumps(info,indent=2))
