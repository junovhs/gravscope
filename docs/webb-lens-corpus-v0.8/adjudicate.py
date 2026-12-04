import collections,csv,json
from pathlib import Path
second=json.load(open('second-pass-independent.json'))
names={'ordinary':'provisional_ordinary','look':'lookalike_review','low':'low_information','un':'unresolved'}
d={}
for k,lo,hi in [('reviewA',1,210),('reviewB',211,419)]:
 t=second[k]; q={i:names[g] for g in t for i in t[g]}
 assert len(q)==sum(len(t[g]) for g in t)
 assert set(q)==set(range(lo,hi+1))
 d.update(q)
matrix=collections.Counter()
with open('complete-first-pass.csv') as f:rows=list(csv.DictReader(f))
assert len(rows)==419
with open('adjudication.csv','w') as f:
 w=csv.writer(f);w.writerow(['review_id','tile','catalog_id','first_pass','independent_pass','agreement','scientific_label'])
 for r in rows:
  i=int(r['review_id']);j=r['disposition'];k=d[i];matrix[j,k]+=1
  w.writerow([i,r['tile'],r['catalog_id'],j,k,j==k,'unlabeled'])
refs=list(names.values())
m=[[matrix[a,b] for b in refs] for a in refs]
n=sum(map(sum,m));agre=sum(m[i][i] for i in range(4))
pe=sum(sum(m[i])*sum(r[i] for r in m) for i in range(4))/n**2
p_o=agre/n
data=dict(n=n, categories=refs, first_pass_rows_second_pass_cols=m, agreement_count=agre, discordant=n-agre, fraction_agree=p_o, cohen_kappa=(p_o-pe)/(1-pe), both_ordinary=m[0][0], both_lookalike=m[1][1], fit_grade_labels_admitted=0)
Path('adjudication-receipt.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data))
