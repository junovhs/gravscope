"""Decode original published cutouts and make an evidence contact sheet."""
import csv, hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw

root=Path('selective-images')
receipt=json.loads((root/'image-receipts.json').read_text())
assets=[x for x in receipt['members'] if x['status']=='verified']
if not assets: raise SystemExit("No verified archive member pixels available")
canvas=Image.new("RGB",(800,205*((len(assets)+3)//4)),(10,11,18))
draw=ImageDraw.Draw(canvas)
audit=[]
for i,x in enumerate(assets):
    a=root/x['saved_as'];raw=a.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==x['sha256']
    with Image.open(a) as img:
        img.load(); w,h=img.size; typ=img.format; mode=img.mode
        rgb=img.convert('RGB')
        bands=rgb.getextrema(); black=rgb.getcolors(224*224+64) or []
        black_count=next((c for c,p in black if p==(0,0,0)),None) if black else None
        image=rgb.resize((168,168),Image.Resampling.LANCZOS)
        gx,gy=(i%4)*200,(i//4)*205
        canvas.paste(image,(gx+16,gy+3))
        name=(x.get('source_id') or ("Comparison "+"%02d"%i))
        draw.text((gx+10,gy+175),name,fill=(225,230,242))
        draw.text((gx+10,gy+190),f"{i:02d} {typ} {w}x{h}",fill=(173,185,209))
        audit.append(dict(panel=i,status=x['status'],source_id=x.get('source_id'),filename=x['filename'],format=typ,mode=mode,width=w,height=h,
                          source_role=x['role'],black_pixels=black_count,channels_min_max=bands,sha256=x['sha256']))
canvas.save('original-cutout-qa.jpg', quality=91, optimize=True)
Path('pixel-audit.json').write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit,indent=2))
