#!/usr/bin/env python3
"""Cross-identify verified author label coordinates; never rewrite original labels."""
import argparse
import collections
import csv
import io
import json
import math
import zipfile
from pathlib import Path
from verify_handoff import EXPECTED, sha256, header_key


def sep(a, b):
    ra1,d1,ra2,d2 = map(math.radians,(*a,*b))
    x = math.sin((d2-d1)/2)**2 + math.cos(d1)*math.cos(d2)*math.sin((ra2-ra1)/2)**2
    return math.degrees(2*math.asin(min(1, math.sqrt(max(0,x)))))*3600


def columns(keys):
    m = {header_key(k):k for k in keys}
    def choose(names, required=True):
        found = [m[k] for k in names if k in m]
        if not found and required:
            raise ValueError(f"Missing coordinate field {names}: got {keys}")
        return found[0] if found else None
    return (choose(("raicrsdeg","radeg","ra","ra2000","raj2000","raicrs","alphaj2000")),
            choose(("decicrsdeg","decdeg","dec","de2000","dej2000","dec2000","deicrs","delta","deltaj2000")),
            choose(("votedclass","grade","category","classification","label"),False),
            choose(("filename","originalid","sourceid","id","name","objectid","systemid"),False))


def pos(row, k):
    ra,dec = (float(row[k[0]]),float(row[k[1]]))
    if not 0<=ra<360 or not -90<=dec<=90:
        raise ValueError(f"Invalid ICRS position {ra}, {dec}")
    return ra,dec


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip",type=Path)
    p.add_argument("author_member")
    p.add_argument("paper_table",type=Path)
    p.add_argument("corpus_systems",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    if sha256(a.zip)!=EXPECTED:
        raise ValueError("Unexpected archive checksum")
    with zipfile.ZipFile(a.zip) as z, z.open(a.author_member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig",newline="") as fd:
        rd=csv.DictReader(fd)
        author=list(rd)
        ac=columns(rd.fieldnames)
    with a.paper_table.open(newline="") as fd:
        paper=list(csv.DictReader(fd))
    with a.corpus_systems.open(newline="") as fd:
        cow=[r for r in csv.DictReader(fd) if r["provenance"]=="COWLS_II"]
    if (len(author),len(paper),len(cow))!=(69,58,17):
        raise ValueError(f"Unexpected table sizes: {len(author),len(paper),len(cow)}")
    pc=("ra_icrs_deg","dec_icrs_deg")
    paper_used=set()
    cow_used=set()
    resolved=[]
    for i,row in enumerate(author,1):
        xy=pos(row,ac)
        nearest=sorted((sep(xy,pos(r,pc)),j) for j,r in enumerate(paper))
        nearest_m25=sorted((sep(xy,pos(r,pc)),j) for j,r in enumerate(cow))
        d,j = nearest[0]
        d2,k = nearest_m25[0]
        row_grade=row[ac[2]].strip() if ac[2] else ""
        match_id=paper[j]["original_id"] or "paper-HTML-line-"+paper[j]["arxiv_html_line"]
        match_grade=paper[j]["dima_grade"]
        mb=""
        grade_matches=""
        role="unclassified_hold"
        if d<1 and nearest[1][0]>=1 and j not in paper_used:
            paper_used.add(j)
            grade_matches=(row_grade.upper().replace("CLASS ", "").rstrip(".")==match_grade.upper()) if row_grade else ""
            role="published_candidate_possible_training_exposure"
        elif d>=1 and d2<=0.0035 and nearest_m25[1][0]>0.0035 and k not in cow_used:
            cow_used.add(k)
            mb=cow[k]["system_id"]
            role="inferred_COWLS_seed_not_author_verified"
        resolved.append({"author_row":i,"author_id":row[ac[3]] if ac[3] else "",
                         "ra_icrs_deg":xy[0],"dec_icrs_deg":xy[1],"author_grade_unchanged":row_grade,
                         "nearest_paper_candidate":match_id,"paper_sep_arcsec":f"{d:.6f}",
                         "paper_grade":match_grade if d<1 else "",
                         "author_paper_grade_match":grade_matches,
                         "nearest_COWLS":cow[k]["system_id"],"cowls_sep_arcsec":f"{d2:.6f}",
                         "inferred_training_seed":mb,"intake_role":role,
                         "eligible_independent_author_model_transfer":False})
    with a.output.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=resolved[0].keys())
        writer.writeheader()
        writer.writerows(resolved)
    print(json.dumps({"resolved_roles":dict(collections.Counter(r["intake_role"] for r in resolved)),
                      "paper_unique_match":len(paper_used),"inferred_seed_unique_match":len(cow_used),
                      "seed_max_separation_arcsec":max([float(r["cowls_sep_arcsec"]) for r in resolved if r["inferred_training_seed"]],default=None),
                      "original_grades":dict(collections.Counter(r["author_grade_unchanged"] for r in resolved)),
                      "mismatched_paper_grade":sum(r["author_paper_grade_match"] is False for r in resolved)},indent=2))


if __name__=="__main__":
    main()

