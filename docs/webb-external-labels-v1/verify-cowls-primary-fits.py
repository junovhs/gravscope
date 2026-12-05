"""Check the exact primary-band COWLS FITS header cards without decoding pixels."""
import hashlib,json,re,urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote,urlsplit
BASE="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/c93d2889b82feabfe55f4c238ec782973aaa9e33/S00/"
ITEMS=[
 ("COSJ100051+015724","F277W","3f5681f81cef8be45eff3848a49896c4e51c9837",209),
 ("COSJ100048+015412","F444W","02f52bef4a9d65999aaf28a11768b59fe928a834",209),
 ("COSJ100045+014712","F277W","b132e683a815d159d3e569f542daa5a0a45c7544",209),
 ("COSJ100021+014915","F150W","0cfb74995fc89babc159118acf8a70c491470c6e",419),
 ("COSJ095959+020105","F277W","e81ad5d71309498783eb4aa9f98659dcadf15b7f",209),
 ("COSJ095846+020304","F277W","a1781ed9d78aedf659e83edc6db9a5767f1f04de",209),
]
WCS=re.compile(r"^(WCSAXES|CTYPE\d|CUNIT\d|CRVAL\d|CRPIX\d|CDELT\d|CROTA\d|(?:CD|PC)\d+_\d+|LONPOLE|LATPOLE|RADESYS|EQUINOX)[A-Z]?$")
def run(args):
    code,band,blob,n=args
    url=f"{BASE}{quote(code,safe='')}/{band}/data.fits"
    rounded=lambda x: (x+2879)//2880*2880
    size=2880+rounded(n*n*8)
    req=urllib.request.Request(url,headers={"Accept-Encoding":"identity"})
    with urllib.request.urlopen(req,timeout=30) as r:
        if r.status!=200 or urlsplit(r.geturl()).hostname!="raw.githubusercontent.com":
            raise ValueError("Incorrect source")
        raw=r.read(size+1)
    if len(raw)!=size or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=blob:
        raise ValueError("Wrong pinned FITS")
    cards={}
    for i in range(0,2880,80):
        card=raw[i:i+80].decode("ascii"); k=card[:8].strip()
        if k=="END":break
        if k:cards[k]=card[10:].split("/",1)[0].strip()
    else: raise ValueError("No END FITS card")
    if int(cards["BITPIX"])!=-64 or int(cards["NAXIS1"])!=n or int(cards["NAXIS2"])!=n:
        raise ValueError("Wrong primary FITS shape")
    return dict(code=code,band=band,git_blob=blob,size_bytes=size,shape=[n,n],wcs_cards={k:v for k,v in cards.items() if WCS.fullmatch(k)},pixel_scale_card=cards.get("PIXSCALE"),header_keywords=list(cards),pixel_values_decoded=False)
with ThreadPoolExecutor(max_workers=6) as pool:
    print(json.dumps(list(pool.map(run,ITEMS)),indent=2))
