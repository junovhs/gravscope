import csv,collections
groups={
"provisional_ordinary": [1,3,4,7,9,11,12,13,14,16,18,20,23,24,28,29,30,31,32,38,42,44,45,46,47,49,50,51,52,53,54,55,59,61,65,66,69,70,72,74,76,78,81,83,84,85,86,88,92,93,94,95,96,98,101,102,103,104,105,108,109,112,113,116,117,118,119,120],
"lookalike_review": [5,8,10,19,21,22,25,33,34,35,36,40,43,60,63,67,73,75,77,79,80,87,89,90,91,100,107,110,122,123,124,125],
"low_information": [2,6,15,27,37,41,48,56,57,58,68,71,97,99,106,111,114,115,121,126]}
idx={j:k for k,seq in groups.items() for j in seq}; assert len(idx)==sum(map(len,groups.values())); source=list(csv.DictReader(open('blind-map.csv')))
note={"provisional_ordinary":"Apparent single central disk/spheroid or continuous galaxy morphology in browse RGB; not an adjudicated negative.","lookalike_review":"Neighbor, color-distinct component, or complex asymmetric/ring structure; needs native multi-band review, no label.","low_information":"Noise, edge/bright neighbor spill, or marginal structure prevents useful classification at this display.","unresolved":"First-pass view was not sufficient to assign ordinary or a specific lookalike disposition."}
with open('first-pass.csv','w') as f:
 w=csv.writer(f);w.writerow(['review_id','tile','catalog_id','disposition','scientific_label','observation'])
 for r in source[:126]:
  j=int(r['review_id']);k=idx.get(j,'unresolved');w.writerow([j,r['tile'],r['catalog_id'],k,'unlabeled',note[k]])
print(collections.Counter(idx.get(j,'unresolved') for j in range(1,127)))
