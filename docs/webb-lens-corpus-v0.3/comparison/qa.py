import csv,json,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from scipy.ndimage import label
root=Path('acquired');fa=root/'image-receipts.json'; fr=Path('frozen-intake.json')
members=json.loads(fa.read_text())['members'] if fa.exists() else [json.loads(l) for l in (root/'received-live.jsonl').read_text().splitlines()]
byname={r['filename']:r for r in members}
selected=json.loads(fr.read_text())['selected']
qa=[]; em={}
for j,f in enumerate(selected,1):
 b=f['filename'];r=byname.get(b,{})
 a=f|dict(review_id=j,receipt_state=r.get('status','pending'))
 if a['receipt_state']=='verified':
  p=root/r['saved_as']
  assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
  i=Image.open(p); i.load(); m=np.asarray(i.convert('RGB'))
  mask=(m==0).all(axis=-1)
  co,n=label(mask,np.array([[0,1,0],[1,1,1],[0,1,0]]))
  h=np.bincount(co.ravel(),minlength=n+1);h[0]=0
  max_block=int(h.max())
  edge_labels=np.unique(np.concatenate([co[0],co[-1],co[:,0],co[:,-1]]));edge_labels=edge_labels[edge_labels>0]
  central=mask[56:168,56:168] if mask.shape==(224,224) else mask
  g=m.astype(float); v=np.median(np.abs(np.diff(g,axis=0)),axis=(1,2)); h1=np.median(np.abs(np.diff(g,axis=1)),axis=(0,2)); vm=float(np.median(v));hm=float(np.median(h1));
  seam_vertical_px=int(np.argmax(h1)+1);seam_horizontal_px=int(np.argmax(v)+1);
  seam_vertical_value=float(np.max(h1));seam_horizontal_value=float(np.max(v))
  a|={'original_mode':i.mode,'width_px':i.width,'height_px':i.height,'exactly_black_rgb_px':int(mask.sum()),
      'largest_black_component_px':max_block,'edge_connected_black_largest_px':int(h[edge_labels].max()) if len(edge_labels) else 0,'central_black_px':int(central.sum()),
      'measured_rgb_median_seam_vertical_px':seam_vertical_px,'measured_rgb_median_seam_horizontal_px':seam_horizontal_px,'measured_rgb_median_seam_vertical_jump':seam_vertical_value,'measured_rgb_median_seam_horizontal_jump':seam_horizontal_value,
      'sha256':r['sha256'],'crc32':r['crc32'],'bytes':int(r['bytes']),
      'composite_qa':'coverage_suspect' if i.size!=(224,224) or i.mode!='RGB' or (len(edge_labels) and h[edge_labels].max()>128) or max_block>450 else 'no_large_exact_black_region',
      'coverage_warning':'RGB image QA only; no true WCS, per-filter SCI/WHT or variance from rendered author composites'}
  em[j]=i.convert('RGB')
 qa.append(a)
Path('image-qa.json').write_text(json.dumps(qa,indent=2)+'\n')
for k,off in enumerate(range(0,len(qa),12),1):
 ss=qa[off:off+12]; canvas=Image.new('RGB',(4*202,math.ceil(len(ss)/4)*222),(12,15,22));d=ImageDraw.Draw(canvas)
 for t,a in enumerate(ss):
  j=a['review_id'];x=t%4*202;y=t//4*222;rgba=em.get(j)
  if rgba is not None: canvas.paste(rgba.resize((190,190)),(x+5,y+4))
  else:d.text((x+5,y+8),'not retrieved',fill='silver')
  label='ordinary draw' if 'nominal' in a['role'] else 'extended draw'
  z=a.get('edge_connected_black_largest_px',0)
  d.text((x+5,y+195),f'{j:02d} {label} · edge {z}px',fill='#f3f3ff')
 canvas.save(f'review-page-{k:02d}.jpg',quality=91)
print(len(qa),len(em),sum(x.get('composite_qa')=='coverage_suspect' for x in qa))

