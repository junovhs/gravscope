"""Compare nominal four-band product polygons with cutout-center matches."""
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from audit_parent_proximity import PIN, NAME, chord, graph, xyz

FP_SHA = "0a9238c2e0be3586d38fedc748854bf754873cb81e39fde4c243fe45064a5594"
BANDS = ("f115w","f150w","f277w","f444w")
PAT = re.compile(r"(jw\d{5}-[oc]\d+_t\d+_nircam_clear)-([^-_]+)(?:-([^_]+))?_i2d\.fits(?:\.gz)?")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def polygon(coords, anchor):
    pts=np.asarray(coords,dtype=float)
    assert len(pts)>=3 and pts.ndim==2 and pts.shape[1]==2
    assert np.all(np.isfinite(pts)) and np.all(np.abs(pts[:,1])<=90)
    ra=anchor+(pts[:,0]-anchor+180)%360-180
    assert np.ptp(ra)<90
    poly=Polygon(np.column_stack((ra,pts[:,1])))
    if not poly.is_valid or poly.area<=0:
        raise ValueError("Invalid nominal polygon")
    return poly

def geom_edges(polys):
    n=len(polys)
    shifted=[translate(poly,xoff=s) for s in (0,-360,360) for poly in polys]
    tree=STRtree(shifted)
    e=set()
    for i,poly in enumerate(polys):
        for j in tree.query(poly):
            k=int(j)%n
            if i!=k and poly.intersection(shifted[j]).area>0:
                e.add(tuple(sorted((i,k))))
    return e

def verify_edges(polys, expected):
    """Independently enumerate all pairs, aligning longitude by box midpoint."""
    reference=set()
    for i,a in enumerate(polys):
        amin,dmin,amax,dmax=a.bounds
        for j in range(i+1,len(polys)):
            b=polys[j]
            bmin,emin,bmax,emax=b.bounds
            shift=360*round((amin+amax-bmin-bmax)/720)
            if max(dmin,emin)>=min(dmax,emax) or max(amin,bmin+shift)>=min(amax,bmax+shift):
                continue
            if a.intersection(translate(b,xoff=shift)).area>0:
                reference.add((i,j))
    assert reference==expected
    return len(polys)*(len(polys)-1)//2

def main(cutouts, products):
    assert sha(cutouts)==PIN and sha(products)==FP_SHA
    ct=pq.read_table(cutouts,columns=["RA","DEC","file_path"])
    pt=pq.read_table(products,columns=["RA","DEC","file_path","footprint"])
    assert ct.num_rows==614015 and pt.num_rows==3663
    ids=[NAME.fullmatch(x.rsplit("/",1)[-1])[2] for x in ct["file_path"].to_pylist()]
    stems,idx=np.unique(ids,return_inverse=True)
    assert len(stems)==231
    pop=np.bincount(idx)
    anchor={}
    for row in pt.to_pylist():
        f=row["file_path"].rsplit("/",1)[-1]
        m=PAT.fullmatch(f)
        if m and m[1] in stems and m[2] in BANDS:
            anchor.setdefault(m[1],float(row["RA"])%360)
    sets=defaultdict(list)
    qualifiers=Counter()
    file_polygons=defaultdict(list)
    for row in pt.to_pylist():
        b=row["file_path"].rsplit("/",1)[-1]
        m=PAT.fullmatch(b)
        if m and m[1] in anchor and m[2] in BANDS:
            g=polygon(row["footprint"],anchor[m[1]])
            if all(not g.equals(old) for old in file_polygons[b]):
                sets[m[1],m[2]].append(g)
                file_polygons[b].append(g)
            qualifiers[m[3] or "none"]+=1
    polys=[]
    for s in stems:
        areas=[unary_union(sets[s,b]) for b in BANDS]
        p=areas[0]
        for a in areas[1:]:
            p=p.intersection(a)
        if p.is_empty or p.area<=0:
            raise ValueError("No positive four-band intersection for "+s)
        polys.append(p)
    pe=geom_edges(polys)
    verified_pair_count=verify_edges(polys,pe)
    ra,dec=(np.asarray(ct[col].to_numpy()) for col in ("RA","DEC"))
    x=xyz(ra,dec)
    pairs=cKDTree(x).query_pairs(chord(1),output_type="ndarray")
    ce={tuple(sorted((int(idx[a]),int(idx[b])))) for a,b in pairs if idx[a]!=idx[b]}
    out=dict(cutouts_sha256=PIN,footprints_sha256=FP_SHA,raw_footprint_rows=pt.num_rows,
             release_parent_stems=len(stems),matched_product_rows=sum(qualifiers.values()),
             matched_product_qualifiers=dict(qualifiers),
             unique_matched_basenames=len(file_polygons),
             same_basename_distinct_polygons={k:len(v) for k,v in file_polygons.items() if len(v)>1},
             multiple_product_stem_band_combinations=sum(len(g)>1 for g in sets.values()),
             four_band_nominal_polygons=len(polys),footprint_links=len(pe),
             independent_pair_enumeration_checked=verified_pair_count,
             center_links_1_arcsec=len(ce),links_shared=len(pe&ce),
             footprint_only_links=len(pe-ce),center_only_links=len(ce-pe),
             nominal_parent_graph=graph(pop,sorted(pe)),combined_parent_graph=graph(pop,sorted(pe|ce)),
             source_products="https://zenodo.org/records/19147582/files/jwst_stage3_footprints.parquet",
             footprint_only_pairs=[[stems[a],stems[b]] for a,b in sorted(pe-ce)],
             center_only_pairs=[[stems[a],stems[b]] for a,b in sorted(ce-pe)],
             scope="Nominal coordinates and angular bounds only. No SCI/WHT arrays, label creation, or independent split certification.")
    assert geom_edges([polygon([[359.99,0],[.01,0],[.01,.02],[359.99,.02]],359.99),
                       polygon([[0,.01],[.02,.01],[.02,.03],[0,.03]],0),
                       polygon([[3,0],[3.01,0],[3.01,.01],[3,.01]],3)])=={(0,1)}
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:3]))
