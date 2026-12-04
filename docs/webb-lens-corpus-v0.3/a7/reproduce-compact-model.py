#!/usr/bin/env python3
"""Reproduce the exact compact COWLS model-image receipts, NOT parent native mosaic QA."""
import argparse,hashlib,io,json,urllib.request
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
p=argparse.ArgumentParser();p.add_argument("receipt",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
rows=json.loads(a.receipt.read_text())["compact_model_results"]
assert len(rows)==4
if a.out:a.out.mkdir(parents=True,exist_ok=True)
for ident,band,refs in sorted(rows):
 arrays={}
 for kind in ("data","noise_map"):
  q=refs[kind]
  with urllib.request.urlopen(q["url"],timeout=30) as r:
   raw=r.read(q["bytes"]+1);assert r.status==200 and len(raw)==q["bytes"]
  assert hashlib.sha256(raw).hexdigest()==q["sha256"]
  with fits.open(io.BytesIO(raw),memmap=False) as h:
   d=h[0].data; assert list(d.shape)==q["shape"]
   assert bool(WCS(h[0].header).has_celestial)==q["wcs_celestial"]
   arrays[kind]=d.copy()
  if a.out:(a.out/f"{ident}-{band}-{kind}.fits").write_bytes(raw)
 d,n=arrays["data"],arrays["noise_map"];assert d.shape==n.shape
 support=np.isfinite(d)&np.isfinite(n)&(n>0)
 assert int(support.sum())==refs["paired_center_sample"]["whole_pair_valid"]
 print(ident,band,int(support.sum()),d.size,flush=True)
