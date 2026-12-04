import hashlib,json,zipfile
from pathlib import Path
p=Path("Gravscope-Webb-corpus-2230-observed.zip")
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for base in ('expanded-receipt.json','expanded-pixel-audit.csv','native-segmentation-receipt.json',
              'native-no-guard-receipt.json','native-guard-receipt.json','segmentation-reconstruction-receipt.json','canucs-prism-receipt.json',
              'canucs-preflight/verified-prism-example.fits'):
  f=Path(base)
  if f.is_file():z.write(f,base)
 for pat in ('expanded-images/*.png','native-segmentation-pair/*.fits','native-original-windows/*.fits',
             'UDS49028*-segmentation-mtf.png'):
  for f in sorted(Path('.').glob(pat)):z.write(f,f.as_posix())
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
print(p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
