"""Compare public ZIP64 member basenames with published table rows."""
import collections, csv, io, json, zipfile
from pathlib import Path
import pyarrow.parquet as pq
with zipfile.ZipFile('handoff.zip') as z:
    table=pq.ParquetFile(io.BytesIO(z.read('all_cutouts_df.parquet'))).read(use_threads=False)
    labels=list(csv.DictReader(io.StringIO(z.read('lenses_confirmed.csv').decode())))
meta=collections.Counter(Path(x).name for x in table['file_path'].to_pylist())
labeled={x["filename"] for x in labels}
arch=collections.Counter()
dirs=[]
with open('sparse-public-list/members.jsonl') as f:
    for line in f:
        a=json.loads(line)
        if a['member'].endswith('/'):
            dirs.append(a['member'])
            continue
        arch[Path(a['member']).name]+=1
out={"archive_file_entries":sum(arch.values()),"archive_directory_entries":len(dirs),
     "archive_distinct_file_basenames":len(arch),"metadata_rows":sum(meta.values()),
     "metadata_distinct_basenames":len(meta),"label_rows":len(labels),
     "label_distinct_filenames":len(labeled),"metadata_rows_missing_from_archive":sum(n for b,n in meta.items() if b not in arch),
     "duplicate_meta_basenames":sum(n>1 for n in meta.values()),"duplicate_archive_basenames":sum(n>1 for n in arch.values()),
     "archive_files_outside_metadata":sorted(arch.keys()-meta.keys()),
     "label_filenames_missing_from_archive":sorted(labeled-arch.keys()),
     "label_filenames_outside_metadata":sorted(labeled-meta.keys())}
Path('archive-table-join.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
