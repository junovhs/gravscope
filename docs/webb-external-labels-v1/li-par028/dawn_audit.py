"""Check all Table 1 positions against the complete released DAWN v4.4 spectra metadata."""
import csv,gzip,hashlib,json,math,sys,tempfile
from pathlib import Path
from urllib.request import Request,urlopen
P=Path(sys.argv[2]);P.mkdir()
data=json.loads(Path(sys.argv[1]).read_bytes())
T={str(o["id"]):(o["ra"],o["dec"]) for r in data for o in r["rows"]}
assert len(T)==24
T["known-COSMOS-control"]=(150.09505720952853,2.300495816930884)
URL="https://zenodo.org/records/15472354/files/dja_msaexp_emission_lines_v4.4.csv.gz"
PIN="728afcdd5ec4d164b9d816ea903e648b1d4937ae52c8a271056c9119cabf1ccf"
SIZE=133004545
def sep(a,b,c,d):
    a,b,c,d=map(math.radians,(a,b,c,d))
    q=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,q))))*3600
H={k:[] for k in T}
with tempfile.TemporaryFile() as f:
    s=hashlib.sha256();n=0
    with urlopen(Request(URL,headers={"User-Agent":"Gravscope/1.0 public archive verification"}),timeout=60) as r:
        assert r.status==200
        while True:
            b=r.read(1048576)
            if not b:break
            n+=len(b)
            if n>SIZE:raise ValueError("archive size cap")
            s.update(b);f.write(b)
    assert n==SIZE and s.hexdigest()==PIN
    f.seek(0)
    row_count=sky=0
    with gzip.open(f,"rt",newline="") as z:
        cr=csv.DictReader(z)
        assert {"ra","dec","root","file","z_best","grade"}<=set(cr.fieldnames)
        for o in cr:
            row_count+=1
            try:a,b=float(o["ra"]),float(o["dec"])
            except (ValueError,TypeError):continue
            if not (149<=a<=151 and 1<=b<=3):continue
            sky+=1
            for k,(c,d) in T.items():
                off=sep(a,b,c,d)
                if off<=15:
                    H[k].append(dict(sep_arcsec=off,**{j:o.get(j) for j in ("ra","dec","root","file","grade","objid","srcid","z_best","grating","exptime")}))
    assert row_count==80367 and sky==7370 and any(o["sep_arcsec"]<=6 for o in H["known-COSMOS-control"])
H={k:sorted(z,key=lambda o:o["sep_arcsec"]) for k,z in H.items()}
Y={k:v for k,v in H.items() if k!="known-COSMOS-control"}
out=dict(url=URL,sha256=PIN,bytes=n,rows=row_count,cosmos_rows=sky,control=H["known-COSMOS-control"],counts={str(t):sum(any(o["sep_arcsec"]<=t for o in a) for a in Y.values()) for t in (.25,.5,1,2,5,15)},matches=Y,images_opened=0,spectra_opened=0,labels_added=0)
raw=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(raw)
print("LI_DAWN",json.dumps(dict(receipt_sha256=hashlib.sha256(raw).hexdigest(),**out),separators=(",",":")),flush=True)
