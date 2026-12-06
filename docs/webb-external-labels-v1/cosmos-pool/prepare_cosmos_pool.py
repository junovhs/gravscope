"""Prepare a COSMOS engineering cohort; nothing here labels, assigns, or validates a split."""
import csv,gzip,hashlib,io,json,math,re,sys,urllib.request,zipfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
import pyarrow.parquet as pq
from PIL import Image
from verified_reader import VerifiedFile
from verified_member_audit import SIZE,UNIT,manifest_for_release,png_problem

REF="1002ca569b338994d300d23c5105bf9afc166c82"
ROOT=f"https://raw.githubusercontent.com/junovhs/gravscope/{REF}/docs/"
Z="https://zenodo.org/records/19147582/files/"
SEED="project-lookback-cosmos-unlabeled-20261206-v1"
NAME=re.compile(r"^cosmos_(jw01727-[oc]\d+_t\d+)_nircam_clear-.+\.png$")
IMG="training_images/"
N=20000
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,cap,pin,blob=False):
    with urllib.request.urlopen(url,timeout=35) as h: b=h.read(cap+1)
    dig=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest() if blob else sha(b)
    if not 0<len(b)<=cap or dig!=pin: raise ValueError("Input content pin mismatch")
    return b
def xyz(ra,dec):
    a,d=map(math.radians,(ra,dec))
    return (math.cos(a)*math.cos(d),math.sin(a)*math.cos(d),math.sin(d))
def chord(sec):return 2*math.sin(math.radians(sec/3600)/2)
def xy(row,ra,dec):
    a,b=float(row[ra]),float(row[dec])
    if not math.isfinite(a) or not math.isfinite(b) or not (0<=a<360 and -90<=b<=90): raise ValueError("Invalid coordinate")
    return a,b
def cell(v,width):return tuple(math.floor(k/width) for k in v)
def insert(g,v,width):g[cell(v,width)].append(v)
def nearby(g,v,width):
    a,b,c=cell(v,width)
    for i in range(a-1,a+2):
        for j in range(b-1,b+2):
            for k in range(c-1,c+2):
                if any(math.dist(u,v)<=width for u in g.get((i,j,k),())):return True
    return False
def safe_name(n):return isinstance(n,str) and PurePosixPath(n).name==n and n.endswith(".png")
d=get(Z+"all_cutouts_df.parquet",18500000,"54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b")
tab=pq.ParquetFile(io.BytesIO(d)).read(columns=["file_path","CATALOGUE","RA","DEC"],use_threads=False)
del d
assert tab.num_rows==614015
lab_bytes=get(Z+"lenses_confirmed.csv",26000,"763b6a3d527398f0ea06d857fd0b017e4436f18a4c8de6c60884776148b85287")
lab=list(csv.DictReader(io.StringIO(lab_bytes.decode("utf-8-sig"))))
st=[json.loads(l) for l in get(ROOT+"webb-lens-corpus-v0.3/pack/joined-staged.jsonl",150000,"921de4ce82bf1eb5eecd9cc1700136dc8d08b47c",True).splitlines()]
fig=json.loads(get(ROOT+"webb-external-labels-v1/dima-training-figure-intake.json",30000,"951ebc442165ba2f10c124fd9dee1c9d5f3a40fc",True))
targets=fig["cowls_and_release"]["targets"]
assert len(lab)==69 and len(st)==84 and len(targets)==17
print("COWLS_INPUT_KEYS",json.dumps(sorted(targets[0])),flush=True)
def target_xy(t):
    for a,b in [("ra_deg","dec_deg"),("ra_icrs_deg","dec_icrs_deg"),("ra","dec"),("RA","DEC")]:
        if a in t and b in t:return xy(t,a,b)
    raise ValueError("COWLS anchor coordinate names changed")
anchors=[xy(r,"RA","DEC") for r in lab]+[xy(r,"ra_deg","dec_deg") for r in st]+[target_xy(t) for t in targets]
ex={r["filename"] for r in lab}|{r["filename"] for r in st}
assert all(safe_name(n) for n in ex)
# Known archive failure and exact alias pairs are pinned to the prior release audit.
# Drop both copies of any known exact duplicate rather than favor a catalog namespace.
constraints=json.loads(Path("tools/audit-constraints.json").read_bytes())
for e in constraints["exclusions"]:ex.add(e["basename"])
for g in constraints["must_link_exact_duplicate_groups"]:ex.update(g["basenames"])
avoid=defaultdict(list); gap=chord(30)
for r in anchors:insert(avoid,xyz(*r),gap)
ids=set(); counts=Counter(); eligible=[]
pol=Counter(); parents=Counter()
for f,cat,ra,dec in zip(*(tab[c].to_pylist() for c in ("file_path","CATALOGUE","RA","DEC"))):
    n=PurePosixPath(f).name
    if n in ids or not safe_name(n): raise ValueError("Invalid or repeated metadata basename")
    ids.add(n); pol[cat]+=1
    m=NAME.fullmatch(n)
    if cat!="cosmos" or not m:counts["outside_catalogue_or_program_scope"]+=1;continue
    a,b=xy({"a":ra,"b":dec},"a","b")
    if not (149<=a<=151 and 1<=b<=3):counts["outside_coordinate_sanity_box"]+=1;continue
    if n in ex:counts["known_exact_exclusion"]+=1;continue
    v=xyz(a,b)
    if nearby(avoid,v,gap):counts["within_30arcsec_known_author_or_staged_anchor"]+=1;continue
    parent=m[1];parents[parent]+=1
    rank=sha((SEED+"\0"+n).encode("ascii"))
    eligible.append((rank,n,a,b,parent,v))
eligible.sort()
def choose(rows):
    picked=[]; used=defaultdict(list); close=0; sep=chord(1)
    for row in rows:
        if nearby(used,row[5],sep):close+=1;continue
        insert(used,row[5],sep)
        picked.append(row)
        if len(picked)==N:break
    if len(picked)!=N:raise ValueError("Not enough independent center positions for the requested engineering sample")
    return picked,close
picked,close=choose(eligible)
replicate,repclose=choose(sorted(reversed(eligible)))
assert picked==replicate and close==repclose and len({r[1] for r in picked})==N
m,blockpin=manifest_for_release(Path(sys.argv[1]))
a=Path.home()/".cache"/"gravscope-prep"/"dima-19147582-v1"/"training_images.zip"
print("COHORT_SELECTED",json.dumps(dict(counts=counts,catalogue_counts=pol,eligible=len(eligible),eligible_parents=len(parents),selected=len(picked),close_rejections=close)),flush=True)
p=Path("pool-output");p.mkdir(exist_ok=False)
digests={}; total=0
with VerifiedFile(a,SIZE,UNIT,m) as v:
    with zipfile.ZipFile(v) as z:
        wanted=[(z.getinfo(IMG+x[1]),x) for x in picked]
        assert len({i.header_offset for i,x in wanted})==N
        for i,(info,x) in enumerate(sorted(wanted,key=lambda q:q[0].header_offset)):
            if not 45<=info.file_size<=512*1024:raise ValueError("Member bytes out of bounds")
            b=z.read(info) # zipfile checks native CRC
            if (len(b)!=info.file_size or png_problem(b) is not None):raise ValueError("PNG structure mismatch")
            with Image.open(io.BytesIO(b)) as im:
                if im.mode!="RGB" or im.size!=(224,224) or im.format!="PNG":raise ValueError("Unexpected PNG representation")
                im.verify()
            with Image.open(io.BytesIO(b)) as im:im.load()
            d=sha(b)
            digests[x[1]]=(d,f"{info.CRC:08x}",len(b),info.header_offset)
            total+=len(b)
            if (i+1)%5000==0:print(f"COHORT_BYTES_VERIFIED {i+1}/{N}",flush=True)
    assert v.identity_unchanged()
    archive_read=dict(verified_blocks=len(v.loaded),actual_bytes_read=v.bytes_read,block_loads=v.loads)
assert len({x[0] for x in digests.values()})==N
out=io.StringIO(newline="")
w=csv.writer(out,lineterminator="\n")
w.writerow(["rank","filename","ra_deg","dec_deg","catalogue","parent_stem_hint","sha256","crc32","size","header_offset","label","split"])
for rank,(_,n,a,b,parent,_) in enumerate(picked,1):
    w.writerow([rank,n,a,b,"cosmos",parent,*digests[n],"",""])
raw=out.getvalue().encode("ascii")
gz=gzip.compress(raw,compresslevel=9,mtime=0)
(p/"unassigned-cosmos-20000.csv.gz").write_bytes(gz)
r=dict(scope="COSMOS only, immutable author PNGs, no labels, no split, no distance-to-field proof",
      seed=SEED,declared_region={"ra":[149,151],"dec":[1,3],"program":"01727","catalogue":"cosmos"},
      known_anchor_radius_arcsec=30,known_anchor_rows=len(anchors),chosen_pair_minimum_arcsec_exclusive=1,
      counts=counts,catalogue_counts=pol,eligible=len(eligible),near_selected_center_rejections=close,
      input_inventory_commit=REF,eligible_parent_counts=parents,
      sampled_parent_counts=Counter(r[4] for r in picked),sampled=N,source_png_crc_struct_decoded_and_hashed=N,
      sum_original_png_bytes=total,csv_sha256=sha(raw),gzip_sha256=sha(gz),gzip_bytes=len(gz),
      select_repeated_from_reversed_input=True,archive_read=archive_read,block_manifest_sha256=blockpin,
      scientific_labels_added=0,split_assignments_added=0,model_fit=False,full_scoring=False)
(p/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print("POOL_RECEIPT",json.dumps(r,sort_keys=True),flush=True)
print("POOL_RECEIPT_SHA256",sha((p/"receipt.json").read_bytes()),flush=True)
