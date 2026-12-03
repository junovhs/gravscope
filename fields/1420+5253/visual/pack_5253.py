from pathlib import Path
import hashlib, json, zipfile, io
import numpy as np
P=Path('archive');P.mkdir(exist_ok=True)
files=['native-inputs.json','manifest.xml','mast-products.json','selection.json','focused-native-receipt.json']
def zf(name, items, science={}):
 dst=P/name
 with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as out:
  for p in items:out.write(p)
  for k,v in science.items():
   buf=io.BytesIO();np.save(buf,v,allow_pickle=False);out.writestr('original-native-samples/'+k+'.npy',buf.getbuffer())
 with zipfile.ZipFile(dst) as z:assert z.testzip() is None
 return dict(name=name,bytes=dst.stat().st_size,sha256=hashlib.file_digest(dst.open('rb'),'sha256').hexdigest())
R=np.load('focused-original-arrays.npz')
ids=[4982,11263,3205,912,11956,11597,10989,7072,9700,9778,5810,1455]
a=[]
for j in range(2):
 active={str(x) for x in ids[6*j:6*j+6]}
 a.append(zf(f'BEACON-1420p5253-L1-native-{j+1}.zip',files+[f'focused-page{j+1}.jpg','inspect5253.py'],{k:R[k] for k in R.files if k.split('_')[0] in active}))
a.append(zf('BEACON-1420p5253-L1-visual-models.zip',files+[str(p) for p in Path('.').glob('*accepted*.jpg')]+[str(p) for p in Path('psf').glob('*')]+[str(p) for p in Path('source').glob('*.py')]+['field/ranking.csv','field/pairs.csv','select_5253.py','test_triplets.py','diagnostic.json','native-template-residuals.npz','shape_11597.py','shape-result.json','shape-residuals.npz','heldout_B_11597.py','heldout-B-result.json','heldout-B-residuals.npz','heldout_competitor.py','heldout-competitor.json','heldout-competitor-residuals.npz','11597-B-holdout.jpg','render_summary.py','candidate-crossmatch.json','archive-summary.json','candidate-archive-checks.json','archive5253.py','crossmatch5253.py','fetch.py','pack_5253.py']+['wide_11597-products.json','wide-original-linecheck.json','wide_11597.py','wide_original_linecheck.py','spectra-dawn-crossmatch.json','streamed_spectra.py']+[str(p) for p in Path('.').glob('*spec1d.fits')]))
Path('evidence-pack-receipt.json').write_text(json.dumps(a,indent=2)+'\n');print(a)
