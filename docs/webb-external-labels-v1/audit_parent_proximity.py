"""Measure close Webb catalog centers across parent-association stems."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

PIN = "54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
RADII = (0.25, 0.5, 1., 2., 5.)
SOURCE = "https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
NAME = re.compile(r"(astrodeep|cosmos)_(jw\d{5}-[oc]\d+_t\d+_nircam_clear)-.+\.png")

def xyz(ra, dec):
    ra, dec = np.deg2rad(ra), np.deg2rad(dec)
    c = np.cos(dec)
    return np.column_stack((c*np.cos(ra), c*np.sin(ra), np.sin(dec)))

def chord(arcsec):
    return 2*np.sin(np.deg2rad(arcsec/3600)/2)

def graph(counts, links):
    parents = list(range(len(counts)))
    def root(i):
        while parents[i] != i:
            i = parents[i]
        return i
    for a,b in links:
        parents[root(a)] = root(b)
    sizes = Counter(root(i) for i in range(len(counts)))
    rows = Counter()
    for i,n in enumerate(counts):
        rows[root(i)] += int(n)
    return dict(components=len(sizes),single_parent_components=sum(v==1 for v in sizes.values()),
                largest_components=sorted((dict(parents=v,catalog_centers=rows[k])
                                            for k,v in sizes.items()),
                                          key=lambda z:(-z["parents"],-z["catalog_centers"]))[:5])

def main(path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=PIN:
        raise ValueError("Wrong or incomplete Parquet")
    t=pq.read_table(path,columns=["RA","DEC","CATALOGUE","file_path"])
    n=t.num_rows
    assert n==614015
    ra,dec=(np.asarray(t[k].to_numpy()) for k in ("RA","DEC"))
    assert np.all(np.isfinite(ra)) and np.all(np.isfinite(dec))
    assert np.all((ra>=0)&(ra<360)&(dec>=-90)&(dec<=90))
    rows=[NAME.fullmatch(v.rsplit("/",1)[-1]) for v in t["file_path"].to_pylist()]
    assert all(rows)
    raw_cat=t["CATALOGUE"].to_pylist()
    assert all(a[1]==b for a,b in zip(rows,raw_cat))
    names,stem=np.unique([a[2] for a in rows],return_inverse=True)
    cat=np.array([x=="cosmos" for x in raw_cat])
    pop=np.bincount(stem)
    coords=xyz(ra,dec)
    allpairs=cKDTree(coords).query_pairs(chord(RADII[-1]),output_type="ndarray")
    pairs=allpairs[stem[allpairs[:,0]]!=stem[allpairs[:,1]]]
    exact=len(set(zip(ra.tolist(),dec.tolist())))
    delta=coords[pairs[:,0]]-coords[pairs[:,1]]
    ds=np.einsum("ij,ij->i",delta,delta)
    results={}
    for rad in RADII:
        sel=pairs[ds<=chord(rad)**2]
        a,b=sel.T
        p,q=stem[a],stem[b]
        edge_arr=np.unique(np.column_stack((np.minimum(p,q),np.maximum(p,q))),axis=0)
        both_ast=np.count_nonzero(~cat[a]&~cat[b])
        both_cos=np.count_nonzero(cat[a]&cat[b])
        results[str(rad)]=dict(cross_parent_center_pairs=len(sel),distinct_centers=len(np.unique(sel)),
                               same_catalog_astrodeep_pairs=int(both_ast),same_catalog_cosmos_pairs=int(both_cos),
                               cross_catalogue_pairs=int(len(sel)-both_ast-both_cos),linked_stem_pairs=len(edge_arr),
                               parent_graph=graph(pop,edge_arr.tolist()))
    left,right=np.unique(stem[~cat]),np.unique(stem[cat])
    print(json.dumps(dict(source=SOURCE,sha256=digest,catalog_centers=n,
                          distinct_exact_coordinate_pairs=exact,
                          raw_parent_stems=len(names),astrodeep_centers=int((~cat).sum()),
                          cosmos_centers=int(cat.sum()),parents_with_both_catalogues=len(set(left)&set(right)),
                          all_center_pairs_through_5_arcsec=len(allpairs),radii_arcsec=results,
                          scope="Center proximity and filename association only. Not image-footprint overlap, duplicate physical sources, split assignment, or test certification.",
                          labels_added=0,images_opened=0,model_fits=0),indent=2))

if __name__=="__main__":
    main(Path(sys.argv[1]))
