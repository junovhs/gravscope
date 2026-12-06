"""Retrieve exact archive cutouts, all named COWLS images, and panel geometry metadata."""
import argparse, concurrent.futures, hashlib, io, json, struct, urllib.parse, urllib.request, zlib
from itertools import product
from pathlib import Path
import numpy as np
from PIL import Image
from acquire_cowls_cutouts import acquire, manifest_for_release, SIZE, UNIT, KNOWN_DIR

PINS={"COSJ095914+021219":{"length":51252,"blob":"67da0d88241c339c7625b926c0c22211eb60d316"},"COSJ095917+015424":{"length":46890,"blob":"bc713aec29b3b99de22cd26a3997c52b7e02654e"},"COSJ095920+015851":{"length":56172,"blob":"147c956c308b74a2be435051ac5ce24ad9462ab9"},"COSJ095921+020638":{"length":60331,"blob":"5c74eabf24256a268d83d92a2dbe36d054f3fe6a"},"COSJ095950+022057":{"length":59017,"blob":"9055d0174e5bf8facdbf442cb6f072e0359a7038"},"COSJ095953+023319":{"length":51356,"blob":"d30022d7a9d42d12e81f42a8da916e5cd024f413"},"COSJ095955+021900":{"length":52456,"blob":"c2d89308734756a05ac0dc97ed9d231218a8d332"},"COSJ100012+022015":{"length":60569,"blob":"11a87dea0763abd9c73ce0f513f0997b8927fdf1"},"COSJ100013+023424":{"length":54640,"blob":"d8b48f4eec41b3db8eb9feb38fd58ac8386e3a2f"},"COSJ100018+022138":{"length":46186,"blob":"b4bbe7f0c6a5f990db46cf18ec346bf96a0edfb8"},"COSJ100024+015334":{"length":49072,"blob":"44056119015b18a47419f1c41a59f686c99cb9b3"},"COSJ100024+021749":{"length":61616,"blob":"9fdce8660ecf1ccfbf478881a9c1e2f2283ed153"},"COSJ100025+015245":{"length":49079,"blob":"9f686284ede8d62ee888466f08235471e75f5d0c"},"COSJ100028+021928":{"length":58971,"blob":"c66c50e462d241164f6f397f6a75ec6ab17c3113"},"COSJ100047+015023":{"length":52331,"blob":"1b8adc77f4c2cf6beddfff496a0ca1947b4a36d3"},"COSJ100119+014849":{"length":49321,"blob":"1771a68c6a2214f1d624ed8c18a6b8892c9eb6b6"},"COSJ100121+022740":{"length":64753,"blob":"a9d1cb39ce17a79bc0d893eed1e69c33268c7810"}}
INTAKE="https://raw.githubusercontent.com/junovhs/gravscope/90197afccb37737da646fae9e444c6f2a8e2faa8/docs/webb-external-labels-v1/dima-training-figure-intake.json"
INTAKE_BLOB="951ebc442165ba2f10c124fd9dee1c9d5f3a40fc"
REFERENCE="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/c93d2889b82feabfe55f4c238ec782973aaa9e33/M25/"
FIGURE_SHA="0757a6fc7fc3645d96df06d4923107215c54d57f814e4b6c3c5e6948b78f2d1c"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def get(url,cap):
    with urllib.request.urlopen(url,timeout=32) as h:
        b=h.read(cap+1)
        assert len(b)<=cap
    return b
def chunks(b):
    assert b[:8]==b"\x89PNG\r\n\x1a\n"
    t=8;n_frames=0
    while t+12<=len(b):
        n,k=struct.unpack_from(">I4s",b,t)
        assert t+12+n<=len(b)
        assert zlib.crc32(b[t+4:t+8+n])==struct.unpack_from(">I",b,t+8+n)[0]
        n_frames+=1;t+=n+12
        if k==b"IEND":break
    assert t==len(b) and k==b"IEND"
    return n_frames

def named(name):
    pin=PINS[name]
    url=REFERENCE+urllib.parse.quote(name,safe="")+"/6_rgb.png"
    b=get(url,pin["length"])
    assert len(b)==pin["length"] and blob(b)==pin["blob"]
    with Image.open(io.BytesIO(b)) as im:
        assert im.format=="PNG" and im.mode=="RGBA" and im.size==(167,167)
        arr=np.asarray(im)
    return b,dict(system=name,bytes=len(b),sha256=sha(b),git_blob_sha1=blob(b),png_chunks_verified=chunks(b),
                  url=url,width=167,height=167,mode="RGBA",alpha_lt_255=int((arr[:,:,3]<255).sum()))

def seams(b):
    assert sha(b)==FIGURE_SHA
    with Image.open(io.BytesIO(b)) as im:
        assert im.size==(720,960) and im.mode=="RGB"
        a=np.asarray(im,dtype=float)
    axes={}
    for axis in [0,1]:
        d=np.abs(np.diff(a,axis=axis)).mean(axis=(1-axis,2))
        positions=list(range(240,a.shape[axis],240))
        axes[str(axis)]=dict(suspected_seams=[dict(index=i,mean_RGB_step=float(d[i-1]),
                           position_fraction_leq=float((d<=d[i-1]).mean())) for i in positions],
                           strongest_indices=[int(i)+1 for i in np.argsort(d)[-14:][::-1]])
    tiles=[]
    for row,col in product(range(4),range(3)):
        x=a[row*240:(row+1)*240,col*240:(col+1)*240]
        tiles.append(dict(row=row,col=col,box_xyxy=[col*240,row*240,(col+1)*240,(row+1)*240],
            mean=float(x.mean()),sigma=float(x.std()),p1=float(np.percentile(x,1)),
            p99=float(np.percentile(x,99)),rgb_equal_fraction=float(np.mean((x[:,:,0]==x[:,:,1])&(x[:,:,1]==x[:,:,2])))))
    return {"sha256":sha(b),"png_chunks_verified":chunks(b),"geometry_axes":axes,"provisional_grid_tiles":tiles}

ap=argparse.ArgumentParser()
ap.add_argument("--figure",type=Path,required=True)
ap.add_argument("--manifest",type=Path,required=True)
ap.add_argument("--out",type=Path,required=True)
a=ap.parse_args()
orig=a.figure.read_bytes()
geom=seams(orig)
a.out.mkdir(exist_ok=False)
(a.out/"figure.png").write_bytes(orig)
intake_raw=get(INTAKE,300_000);assert blob(intake_raw)==INTAKE_BLOB
intake=json.loads(intake_raw)
want={}
for system in intake["cowls_and_release"]["targets"]:
    for cand in system["release_centers_within_4arcsec"]:
        name=cand["filename"]
        assert name not in want
        want[name]=dict(filename=name,pool="release_coordinate",named_position_only=system["id"],center_offset_arcsec=cand["sep_arcsec"])
for n in intake["additional_previous_archive_inventory"]["zip_only_files"]:
    assert n not in want
    want[n]=dict(filename=n,pool="release_zip_only",named_position_only=None)
assert len(want)==77 and all(Path(n).name==n and n.endswith(".png") for n in want)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    nr=list(pool.map(named,sorted(PINS)))
(a.out/"named").mkdir()
for data,meta in nr:(a.out/"named"/(meta["system"]+".png")).write_bytes(data)
manifest,manifest_sha=manifest_for_release(a.manifest)
arch=Path.home()/".cache"/"gravscope-prep"/"dima-19147582-v1"/"training_images.zip"
receipt,imgs=acquire(arch,SIZE,UNIT,manifest,KNOWN_DIR,list(want.values()),set(),512)
if not receipt["complete"] or len(imgs)!=len(want):
    print("MONTAGE_ARCHIVE_FAILURE",json.dumps(receipt["failure"]),flush=True)
    raise ValueError("No selected release members accepted")
(a.out/"release").mkdir()
for n,raw in imgs.items():(a.out/"release"/n).write_bytes(raw)
out=dict(original_intake_sha256=sha(intake_raw),figure=geom,archive_blocks_sha256=manifest_sha,
     release_rows=receipt["member_receipts"],archive_read={k:v for k,v in receipt.items() if k!="member_receipts"},
     named_rows=[meta for _,meta in nr],training_identities_verified=0,labels_added=0)
p=a.out/"receipt.json";p.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
print("MONTAGE_INTAKE",json.dumps({k:v for k,v in out.items() if k not in ("release_rows","named_rows")},allow_nan=False),flush=True)
for k,rows in [("RELEASE_MEMBER",out["release_rows"]),("NAMED_RGB",out["named_rows"])]:
    for r in rows:print(k,json.dumps(r,allow_nan=False),flush=True)
print("MONTAGE_INTAKE_SHA256",sha(p.read_bytes()),flush=True)
