"""Preserve the author's published Figure 5 and export numbered text strips for transcription. No model data are read."""
import hashlib, io, json, sys, urllib.request
from pathlib import Path
from PIL import Image, ImageOps
URL="https://arxiv.org/html/2605.03442v1/mosaic_B.png"
out=Path(sys.argv[1])
out.mkdir()
with urllib.request.urlopen(URL,timeout=45) as r:
    raw=r.read(12000001)
if not 20<len(raw)<=12000000: raise ValueError("unexpected length")
im=Image.open(io.BytesIO(raw)).convert("RGB")
w,h=im.size
if not (300<=w<=6000 and 300<=h<=6000 and w%4==0 and h%4==0): raise ValueError(im.size)
cx,cy=w//4,h//4
(out/"mosaic_B.png").write_bytes(raw)
receipt={"url":URL,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"width":w,"height":h,"blocks":{}}
for index in [6,7,8,9,14]:
    col,row=(index-1)%4,(index-1)//4
    block=im.crop((col*cx,row*cy,(col+1)*cx,(row+1)*cy))
    n=min(62,cy//3)
    strip=Image.new("RGB",(cx,2*n))
    strip.paste(block.crop((0,0,cx,n)),(0,0))
    strip.paste(block.crop((0,cy-n,cx,cy)),(0,n))
    strip=strip.resize((cx*2,n*4),Image.Resampling.NEAREST)
    buf=io.BytesIO(); strip.save(buf,format="JPEG",quality=82,optimize=True)
    r=buf.getvalue()
    (out/f"strip-{index}.jpg").write_bytes(r)
    receipt["blocks"][index]={"grid_col":col,"grid_row":row,"text_strip_sha256":hashlib.sha256(r).hexdigest()}
(out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
print("FIG5_RECEIPT "+json.dumps(receipt,sort_keys=True),flush=True)
