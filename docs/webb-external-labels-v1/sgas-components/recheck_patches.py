"""Reopen SGAS SCI/WHT patches and independently verify coverage receipts."""
import csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np

root, coordinates = map(Path, sys.argv[1:3])
source = (root / "receipt.json").read_bytes()
r = json.loads(source)
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(coordinates) == r["catalog_sha256"]
published = list(csv.DictReader(coordinates.open()))
assert len(published) == 38
assert len(r["products"]) == 8
assert len({p["basename"] for p in r["products"]}) == 8
n_patches = n_components = 0
for p in r["products"]:
    assert p["status"] == "component_pixels_audited", p.get("failure")
    rows = p["components"]
    expected = [q for q in published if q["system"] == p["system"]]
    assert [{k:q[k] for k in expected[0]} for q in rows] == expected
    verified = {}
    for read in p["reads"]:
        name = read["patch"]
        assert Path(name).name == name and name.endswith(".npy")
        f = root / name
        assert digest(f) == read["patch_sha256"]
        a, b, c, d = read["box_xyxy"]
        x = np.load(f, allow_pickle=False)
        assert x.shape == (d-b,c-a) and x.dtype.str == ">f4"
        group = verified.setdefault(read["group"], {})
        assert read["ext"] not in group
        group[read["ext"]] = (read["box_xyxy"], x)
        n_patches += 1
    checked = []
    for q in rows:
        ix, iy = math.floor(q["x"]), math.floor(q["y"])
        matches = []
        for g, pair in verified.items():
            assert set(pair) == {"SCI", "WHT"}
            assert pair["SCI"][0] == pair["WHT"][0]
            a, b, c, d = pair["SCI"][0]
            if a+1 <= ix and ix+2 < c and b+1 <= iy and iy+2 < d:
                si, wt = [pair[k][1][iy-b-1:iy-b+3,ix-a-1:ix-a+3] for k in ("SCI","WHT")]
                bits = [math.isfinite(float(s)) and math.isfinite(float(w)) and w>0 for s,w in zip(si.ravel(),wt.ravel())]
                mask = sum(1<<i for i,x in enumerate(bits) if x)
                matches.append((bool(all(bits[i] for i in (5,6,9,10))),int(sum(bits)),mask))
        if q["native_in_bounds"]:
            assert len(matches) >= 1 and len(set(matches)) == 1, (q,matches)
            bilinear,n,mask = matches[0]
            assert q["valid_bilinear"] is bilinear and q["valid_neighborhood"] == n
        else:
            assert not matches and q["valid_bilinear"] is None and q["valid_neighborhood"] is None
            bilinear,n,mask = None,None,None
        checked.append([q["component"],q["source"],q["x"],q["y"],q["east"],q["north"],q["separation_arcsec"],bilinear,n,mask])
        n_components += 1
    keep = {k:p.get(k) for k in ("basename","system","file_bytes","etag","version_id","last_modified","bucket_key","wht_grid","roundtrip_max_arcsec","fits_range_bytes")}
    keep["fits_headers"] = [[h["cards"].get("EXTNAME","PRIMARY"),h["header_offset"],h["header_bytes"],h["header_sha256"]] for h in p["headers"]]
    keep["cutout_ranges"] = p["reads"]
    keep["components"] = checked
    print("SGAS_PRODUCT",json.dumps(keep,separators=(",",":")),flush=True)
assert n_components==152
assert len(list(root.glob("*.npy")))==n_patches
print("SGAS_VERIFICATION",json.dumps(dict(receipt_sha256=hashlib.sha256(source).hexdigest(),
    catalog_sha256=digest(coordinates),path_lookup=r["path_lookup"],checked_at=r["checked_at"],
    products=len(r["products"]),reopened_patches=n_patches,coordinate_band_checks=n_components,
    labels_added=r["new_labels"],model_fit=r["model_fit"],model_scoring=r["model_scoring"]),separators=(",",":")),flush=True)
