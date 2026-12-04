"""Run from project workspace: python make_positive_bundle.py manifest.csv ../gravscope-corpus-2230/expanded-images ."""
import csv,hashlib,io,json,sys,zipfile,zlib
from pathlib import Path
from PIL import Image
manifest, source, output = map(Path,sys.argv[1:])
rows=list(csv.DictReader(manifest.open()))
assert len(rows)==27 
confirmed_ids={38,59,60,61,62,63,64,65,66,68}
adm=[];seen=set()
for r in rows:
 b=(source/r['receipt_file']).read_bytes()
 assert b.startswith(b'\x89PNG\r\n\x1a\n') and len(b)==int(r['exact_png_bytes']) and hashlib.sha256(b).hexdigest()==r['source_sha256'] and f'{zlib.crc32(b)&0xffffffff:08x}'==r['zip_crc32']
 with Image.open(io.BytesIO(b)) as im:
  assert (im.format,im.mode,im.size)==('PNG','RGB',(224,224))
  im.verify()
 if r['admission']=='admitted':
  s=r['physical_system_id_or_quarantine_group']
  assert r['declared_split']=='train' and r['field_group']=='COSMOS' and r['positive_role']=='published_model_backed' and s not in seen
  assert float(r['image_black_edge_fraction'])==0.
  adm.append((r,b));seen.add(s)
assert {int(r['author_row']) for r,b in adm}==confirmed_ids and len(seen)==10
output.mkdir(parents=True,exist_ok=True)
p=output/'exact-author-positive-10.zip'
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as q:
 for r,b in adm:
  z=zipfile.ZipInfo('train-positives/'+r['archive_member']);z.compress_type=zipfile.ZIP_DEFLATED;q.writestr(z,b)
with zipfile.ZipFile(p) as q:assert q.testzip() is None and len(q.namelist())==10
summary={'previously_acquired_pngs_reverified':27,'previously_acquired_bytes_reverified':sum(int(r['exact_png_bytes']) for r in rows),'new_png_downloads_this_batch':0,'visually_reviewed':27,'unique_train_admitted_physical_systems':10,'train_admitted_images':10,'retained_dev_references':3,'provisional':3,'withheld':11,'independent_final_holdout':0,'zip_bytes':p.stat().st_size,'zip_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(output/'positive-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
