"""Summarize published source centers by parent JP observation, not exposure polygons."""
import csv,io,json,re,zipfile
from pathlib import Path
import pyarrow.parquet as pq
with zipfile.ZipFile('handoff.zip') as z:
    t=pq.ParquetFile(io.BytesIO(z.read('all_cutouts_df.parquet'))).read(use_threads=False)
out={}
exceptions=[]
for path,cat,ra,dec in zip(t['file_path'].to_pylist(),t['CATALOGUE'].to_pylist(),t['RA'].to_numpy(),t['DEC'].to_numpy()):
    name=Path(path).name
    match=re.match(r'^(.+?)_(jw\d+-[oc]\d+_t\d+)_nircam_clear-',name)
    if not match:
        exceptions.append(name);continue
    stem=match[2]
    key=(cat,stem)
    if key not in out:out[key]=[0,float(ra),float(ra),float(dec),float(dec)]
    row=out[key];row[0]+=1
    row[1]=min(row[1],float(ra));row[2]=max(row[2],float(ra))
    row[3]=min(row[3],float(dec));row[4]=max(row[4],float(dec))
with open('published-parent-exposure.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(["catalogue","parent_stem","source_centers","center_ra_min_deg","center_ra_max_deg","center_dec_min_deg","center_dec_max_deg"])
    for (cat,stem),s in sorted(out.items()):w.writerow([cat,stem,*s])
print(json.dumps({"matched_rows":sum(x[0] for x in out.values()),"observing_stems":len({s for cat,s in out}),
 "catalogue_stem_groups":len(out),"unparsed":len(exceptions),"exception_examples":exceptions[:10]},indent=2))
