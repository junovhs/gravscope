"""Inventory the published Bullet Cluster positions and match Dima v1 release centers. Never open science pixels."""
from pathlib import Path
import urllib.request, urllib.error, io, json, hashlib, re, sys, html
from collections import Counter
import numpy as np
import pyarrow.parquet as pq
PAPER="https://arxiv.org/html/2601.22245v1"
META="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(url,cap):
    with urllib.request.urlopen(url,timeout=60) as resp:r=resp.read(cap+1)
    if not 0<len(r)<=cap:raise ValueError("invalid byte count: "+url)
    return r
def flat(s):
    s=re.sub(r'<math\b[^>]*\balttext="([^"]*)"[^>]*>.*?</math>',r'\1',s,flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>","",s)).replace("−","-").replace("$","").split())
def vec(a,d):
    a,d=np.deg2rad(a),np.deg2rad(d)
    return np.stack([np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)],axis=-1)
def main(out):
    out.mkdir()
    paper=read(PAPER,9500000)
    records=[]
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",paper.decode(),re.S):
        cells=re.findall(r"<td\b[^>]*>(.*?)</td>",row,re.S)
        if len(cells)<3:continue
        n=flat(cells[0])
        m=re.fullmatch(r"([KN]\d+)([a-e]?)\.([1-9]\d*)",n)
        if not m:continue
        a,d=[flat(c).replace(" ","") for c in cells[1:3]]
        if not re.fullmatch(r"104\.\d{6}",a) or not re.fullmatch(r"-55\.\d{6}",d):continue
        records.append(dict(id=n,family=m[1],feature=m[1]+m[2],ra=a,dec=d,
                            nirspec=flat(cells[3]) if len(cells)>3 else None,
                            old=flat(cells[4]) if len(cells)>4 else None,
                            system_z=flat(cells[5]) if len(cells)>5 else None))
    print("BULLET_TABLE_DIAGNOSTIC "+json.dumps(dict(rows=len(records),unique_ids=len({r["id"] for r in records}),sample=records[:2],families=len({r["family"] for r in records})),sort_keys=True),flush=True)
    if len(records)!=199 or len({r["id"] for r in records})!=199:
        raise ValueError("Appendix table parse incomplete; no join")
    first=[r for r in records if r["id"]=="K1b.1"]
    assert len(first)==1 and first[0]["ra"]=="104.630175" and first[0]["dec"]=="-55.943430"
    (out/"paper.html").write_bytes(paper)
    payload=(json.dumps(records,sort_keys=True,separators=(",",":"))+"\n").encode()
    (out/"positions.json").write_bytes(payload)
    meta=Path.home()/".cache/gravscope-prep/dima-19147582-v1/all_cutouts_df.parquet"
    md=meta.read_bytes() if meta.is_file() else read(META,18399702)
    if len(md)!=18399702 or sha(md)!=PIN:raise ValueError("input mismatch")
    t=pq.read_table(io.BytesIO(md),columns=["RA","DEC","CATALOGUE","file_path"],use_threads=False)
    assert t.num_rows==614015
    coords=vec(t["RA"].to_numpy(),t["DEC"].to_numpy())
    assert np.isfinite(coords).all()
    control=dict(id="known_COSMOS_release_input",ra="150.100094",dec="2.297128")
    radii=(1,5,10,60)
    joined=[]
    for row in records+[control]:
        unit=vec(float(row["ra"]),float(row["dec"]))
        dots=coords@unit; k=int(np.argmax(dots)); v=coords[k]
        nearest=float(np.degrees(np.arctan2(np.linalg.norm(np.cross(v,unit)),v@unit))*3600)
        sums=[int(np.count_nonzero(dots>=np.cos(np.deg2rad(radius/3600)))) for radius in radii]
        joined.append(dict(**row,nearest_arcsec=nearest,nearest_row=k,nearest_name=Path(t["file_path"][k].as_py()).name,close=sums))
    assert joined[-1]["nearest_arcsec"]<1e-6 and joined[-1]["close"][0]>0
    report=dict(arxiv=PAPER,arxiv_bytes=len(paper),arxiv_sha256=sha(paper),coordinates_sha256=sha(payload),catalogue_rows=len(records),author_metadata_sha256=PIN,
                author_metadata_rows=t.num_rows,radii_arcsec=radii,rows_matched_at_radii=[sum(r["close"][i]>0 for r in joined[:-1]) for i in range(len(radii))],
                closest=min(joined[:-1],key=lambda r:r["nearest_arcsec"]),range_nearest_arcsec=[min(r["nearest_arcsec"] for r in joined[:-1]),max(r["nearest_arcsec"] for r in joined[:-1])],
                distinct_parent_galaxy_id_stems=len({r["family"] for r in records}),unique_feature_ids=len({r["feature"] for r in records}),
                all_class_caveat="Mixed gold/silver/bronze; K/N are naming eras, not quality. No label admission.",control=joined[-1],pixels_opened=0)
    (out/"join.json").write_text(json.dumps(joined,sort_keys=True)+"\n")
    (out/"summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("BULLET_JOIN "+json.dumps(report,sort_keys=True),flush=True)
if __name__=="__main__":main(Path(sys.argv[1]))
