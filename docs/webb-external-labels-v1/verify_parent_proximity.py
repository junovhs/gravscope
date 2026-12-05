"""Independent sampled verification of the unit-sphere neighbor query.

Uses a vectorized all-centers Haversine search for each sampled anchor,
plus an exact synthetic right-ascension wrap case.
"""
from pathlib import Path
import sys
import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree
from audit_parent_proximity import chord, xyz

def main(path):
    t=pq.read_table(path,columns=["RA","DEC"])
    a,b=(np.asarray(t[key].to_numpy()) for key in ("RA","DEC"))
    pts=xyz(a,b)
    radius=5
    tree=cKDTree(pts)
    rng=np.random.default_rng(25601)
    checked=[]
    for i in rng.choice(len(a),size=96,replace=False):
        x,y=np.deg2rad(a-a[i]),np.deg2rad(b-b[i])
        term=np.sin(y/2)**2+np.cos(np.deg2rad(b[i]))*np.cos(np.deg2rad(b))*np.sin(x/2)**2
        angle=np.rad2deg(2*np.arcsin(np.sqrt(np.clip(term,0,1))))*3600
        direct=np.flatnonzero(angle<=radius)
        near=tree.query_ball_point(pts[i],r=chord(radius))
        assert sorted(near)==direct.tolist()
        checked.append(len(near)-1)
    assert cKDTree(xyz([359.9999,0.0001,180],[0,0,0])).query_pairs(chord(1))=={(0,1)}
    print(f"96/96 anchor sets agree at 5 arcsec; {sum(checked)} non-self neighbors; RA wrap fixture passed.")

if __name__=="__main__":
    main(Path(sys.argv[1]))
