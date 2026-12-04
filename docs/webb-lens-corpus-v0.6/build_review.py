import collections,csv,hashlib,io,json,math
from pathlib import Path
from zipfile import ZipFile
from PIL import Image,ImageDraw
with ZipFile('comparison.zip') as z:
 ids=set(); images=[]; outcomes=collections.Counter(); rows=[]
 for tile in ('A7','B7','B4'):
  for row in json.loads(z.read(tile+'/per-source.json')):
   assert row['id'] not in ids; ids.add(row['id']); assert row['label']=='unlabeled'
   rows.append(row)
   if row.get('file'):
    b=z.read(tile+'/'+row['file']); assert hashlib.sha256(b).hexdigest()==row['sha256']
    assert row['joint_support']==9216
    k=hashlib.sha256(('gravscope-comparison-blind-1130:'+tile+':'+row['id']).encode()).hexdigest()
    im=Image.open(io.BytesIO(b)).convert('RGB'); im.load(); images.append((k,im,row))
   else: assert row['joint_support']<9216
   outcomes[tile,bool(row.get('file'))]+=1
 assert len(rows)==461 and len(images)==419
 images.sort(key=lambda x:x[0])
 with open('blind-map.csv','w') as f:
  w=csv.writer(f); w.writerow(['review_id','tile','catalog_id','ra','dec','source_png_sha256'])
  for i,(_,_,r) in enumerate(images,1):w.writerow([i,r['tile'],r['id'],r['ra'],r['dec'],r['sha256']])
 for j in range(0,len(images),42):
  g=images[j:j+42]; page=Image.new('RGB',(6*156,math.ceil(len(g)/6)*177),(14,16,20)); d=ImageDraw.Draw(page)
  for k,(_,im,_) in enumerate(g):
   x=k%6*156;y=k//6*177;page.paste(im.resize((150,150),Image.Resampling.NEAREST),(x+3,y+3));d.text((x+5,y+156),f"{j+k+1:03}",fill=(227,230,235))
  page.save(f'review-{j//42+1:02}.jpg',quality=92)
 print({str(k):v for k,v in outcomes.items()})
 for band in ('f277w','f444w'):
  for key in ('core_mean_minus_local_median','annulus_pixel_sigma_mad'):
   vals=sorted(r['webb_core_diagnostic'][band][key] for _,_,r in images if math.isfinite(r['webb_core_diagnostic'][band][key]))
   print(band,key,len(vals),*[round(vals[round((len(vals)-1)*q)],5) for q in (.1,.25,.5,.75,.9)])
