"""Audit all published Appendix A candidates; never convert exclusions to negatives.

Inputs: directory with paper.html (arXiv 2505.17318v2 HTML), dima.html
(arXiv 2605.03442v1 HTML), zenodo.json
(Zenodo record 15846915 API), the pinned prior0–prior3 CSVs listed below,
and the exact Webb all_cutouts_df.parquet (Zenodo record 19147582).
"""
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from lxml import html
import numpy as np
import pyarrow.parquet as pq

PAPER = "https://arxiv.org/html/2505.17318v2"
DIMA = "https://arxiv.org/html/2605.03442v1"
ZENODO = "https://zenodo.org/api/records/15846915"
WEBB = "https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
WEBB_SHA = "54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
PRIOR = [
    "https://raw.githubusercontent.com/junovhs/gravscope/9f4e874b5c969d82a1082d67d7d117a724b799f0/docs/external-anomalymatch-1730/model-inputs.csv",
    "https://raw.githubusercontent.com/junovhs/gravscope/9f4e874b5c969d82a1082d67d7d117a724b799f0/docs/external-anomalymatch-1730/scored.csv",
    "https://raw.githubusercontent.com/junovhs/gravscope/9f4e874b5c969d82a1082d67d7d117a724b799f0/docs/external-anomalymatch-1830/paired-scores.csv",
    "https://raw.githubusercontent.com/junovhs/gravscope/9f4e874b5c969d82a1082d67d7d117a724b799f0/docs/external-anomalymatch-1930/paired-scores.csv"
]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def sex(s, h=False):
    a, b, c = (float(t) for t in s.lstrip("+-").split(":"))
    return (a+b/60+c/3600)*(-1 if s.startswith("-") else 1)*(15 if h else 1)

def sep(ra, dec, a, b):
    dra, ddec = np.deg2rad(a - ra), np.deg2rad(b - dec)
    h = np.sin(ddec/2)**2+np.cos(np.deg2rad(dec))*np.cos(np.deg2rad(b))*np.sin(dra/2)**2
    return np.rad2deg(2*np.arcsin(np.sqrt(np.clip(h, 0, 1))))*3600

def cells(tr):
    return [" ".join(c.text_content().split()) for c in tr]

def main(path):
    page = html.parse(str(path / "paper.html"))
    rows = [cells(tr) for tr in page.xpath('//*[@id="A1.T4"]//tr')][2:]
    assert len(rows)==16 and len({x[0] for x in rows})==16
    assert Counter(x[5] for x in rows)=={"-":5,"lens model":4,"photo-z":3,"both":4}
    in_high_conf = {r[0] for r in map(cells,page.xpath('//*[@id="S4.T1"]//tr'))
                    if r and re.match(r"^(PEARLS|CEERS) J",r[0])}
    assert in_high_conf=={r[0] for r in rows if r[5]=="-"}
    dima = html.parse(str(path / "dima.html"))
    dima_rows = [r for r in map(cells, dima.xpath('//*[@id="S4.T2"]//tr'))
                 if len(r)==8 and re.fullmatch(r"\d+\.\d+", r[1])]
    assert len(dima_rows)==58
    release = json.loads((path / "zenodo.json").read_text())["files"]
    assert len(release)==16
    bundles=[]
    for item in release:
        m=re.fullmatch(r"(CEERS|PEARLS)(\d{2})(\d{2})(\d{2})([+-]\d{2})(\d{2})(\d{2})\.tar\.gz",item["key"])
        g,h,mi,s,d,am,asec=m.groups()
        bundles.append((g,sex(f"{h}:{mi}:{s}",True),sex(f"{d}:{am}:{asec}"),item))
    prior=[]
    for i, url in enumerate(PRIOR):
        f=path / f"prior{i}.csv"
        with f.open(newline="") as fp:
            raw=list(csv.DictReader(fp))
        assert len(raw)==(355,129,46,46)[i]
        prior.append(dict(url=url,sha256=sha(f),rows=raw))
    m=path / "all_cutouts_df.parquet"
    assert sha(m)==WEBB_SHA
    table=pq.read_table(m,columns=["RA","DEC","file_path"])
    skyra,skydec=(np.asarray(table[k].to_numpy()) for k in ("RA","DEC"))
    assert len(skyra)==614015
    records=[]
    for name,rah,decd,_,_,reason,comment in rows:
        ra,dec=sex(rah,True),sex(decd)
        candidates=[]
        for field,a,b,info in bundles:
            d=float(sep(ra,dec,a,b))
            if field==name.split()[0] and d<=10:
                candidates.append(dict(filename=info["key"],size_bytes=info["size"],
                                       declared_checksum=info["checksum"],
                                       filename_center_separation_arcsec=round(d,8)))
        assert len(candidates)==1,(name,candidates)
        matches=[]
        for i,p in enumerate(prior):
            for r in p["rows"]:
                s=float(sep(ra,dec,float(r.get("ra_deg") or r["ra"]),float(r.get("dec_deg") or r["dec"])))
                if s<=1:
                    matches.append(dict(prior_index=i,id=r["id"],separation_arcsec=round(s,8)))
        ds=sep(ra,dec,skyra,skydec)
        nearest=[]
        for ix in np.flatnonzero(ds<=5):
            nearest.append(dict(filename=Path(table["file_path"][int(ix)].as_py()).name,
                                separation_arcsec=round(float(ds[ix]),8)))
        nearest.sort(key=lambda x:x["separation_arcsec"])
        other = []
        for d in dima_rows:
            delta=float(sep(ra, dec, float(d[1]), float(d[2])))
            if delta<=1:
                other.append(dict(id=d[0], ra_deg=float(d[1]), dec_deg=float(d[2]),
                                  lens_redshift=d[4], redshift_type=d[5], grade=d[6],
                                  separation_arcsec=round(delta,8)))
        records.append(dict(system=name,ra_deg=round(ra,10),dec_deg=round(dec,10),
                            table_1_high_confidence=name in in_high_conf,
                            table_4_exclusion_reason=reason,appendix_comment_marker=comment,
                            bundle_metadata=candidates[0],prior_center_matches_within_1_arcsec=matches,
                            released_webb_centers_within_5_arcsec=nearest,
                            dima_table2_centers_within_1_arcsec=other,
                            binary_label_added=None,blind_test_admitted=False))
    assert len({r["bundle_metadata"]["filename"] for r in records})==16
    result=dict(paper=PAPER,paper_html_sha256=sha(path / "paper.html"),zenodo=ZENODO,
                zenodo_record_sha256=sha(path / "zenodo.json"),released_webb_manifest=WEBB,
                released_webb_manifest_sha256=WEBB_SHA,pinned_prior_tables=[
                    dict(url=x["url"],sha256=x["sha256"],rows=len(x["rows"])) for x in prior],
                breakdown=dict(Counter(x[5] for x in rows)),records=records,
                labels_added=0,images_opened=0,new_model_fits=0)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main(Path(sys.argv[1]))
