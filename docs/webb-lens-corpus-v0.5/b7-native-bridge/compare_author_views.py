import hashlib,io,json,zipfile
from pathlib import Path
from PIL import Image,ImageDraw
root=Path('verified')
p=Path('../gravscope-corpus-release-0730/train-positive-exact-pngs.zip')
data=[('compact_b7','COSJ100018+022138','COWLS-jwst-17-11.png','9033533c8638de25eea47c44be10fb77126eca2751b63fc4f6a60232419777b3'),('double_b7','COSJ095950+022057','COWLS-jwst-17-5.png','4fe6c4c7700fb8785d462455b2c7625a64b9e16ddbd49d900824efc00525042f')]
sheet=Image.new('RGB',(490,505),(12,17,24));d=ImageDraw.Draw(sheet)
for i,(key,lens,src,sha) in enumerate(data):
 with zipfile.ZipFile(p) as f:a=f.read(src)
 assert hashlib.sha256(a).hexdigest()==sha
 (root/(key+'-author-original.png')).write_bytes(a)
 vals=[Image.open(io.BytesIO(a)).convert('RGB'),Image.open(root/(key+'-review-rgb.png')).convert('RGB').resize((224,224),Image.Resampling.NEAREST)]
 for j,im in enumerate(vals):sheet.paste(im,(12+245*j,15+i*252))
 d.text((12,241+i*252),lens+' author RGB',fill='white');d.text((257,241+i*252),'5.76 arcsec matched mosaic',fill='#9bd1e5')
sheet.save('paired-author-review.jpg',quality=92)
