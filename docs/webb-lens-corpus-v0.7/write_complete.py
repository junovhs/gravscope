import collections,csv,json
with open('blind-map.csv') as f: rows=list(csv.DictReader(f))
with open('first-pass.csv') as f: prior=list(csv.DictReader(f))
d={'ordinary':'provisional_ordinary','look':'lookalike_review','low':'low_information'}
notes={'ordinary':'Apparent single or continuous galaxy in display; still provisional.', 'look':'Neighbor or complex structure; needs native review, no lens or non-lens label.', 'low':'Noise or neighboring spill prevents useful morphology reading.', 'unknown':'Insufficient evidence for a useful first-pass disposition.'}
groups=json.load(open('second-groups.json')); index={i:k for k,ids in groups.items() for i in ids}
assert len(index)==sum(len(v) for v in groups.values()) and set(index)<=set(range(127,420))
out=list(prior)
for a in rows[126:]:
 j=int(a['review_id']);k=index.get(j,'unknown')
 out.append(dict(review_id=j,tile=a['tile'],catalog_id=a['catalog_id'],disposition=d.get(k,'unresolved'),scientific_label='unlabeled',observation=notes[k]))
assert len(out)==419 and [int(a['review_id']) for a in out]==list(range(1,420))
with open('complete-first-pass.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print(collections.Counter(a['disposition'] for a in out))
print(collections.Counter(a['disposition'] for a in out[126:]))
