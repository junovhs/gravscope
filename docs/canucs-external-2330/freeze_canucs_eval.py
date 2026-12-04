"""Freeze release/coverage-defined masks and top-ten review budget before any field scoring."""
from pathlib import Path
import csv,json,shutil,hashlib
f=json.load(open("native-coverage.json"))
out=Path('canucs-test');out.mkdir(exist_ok=True)
rows=[]
for r in f["sources"]:
 z=r["anchor"]
 q=(z["secure_paper_rule"]=="True" and z["not_catalog_excluded"]=="True" and r["catalog_aperture_ok"])
 if not (q and r["pixel_square_3p78arcsec_ok"] and r.get("image")):continue
 src=Path("rgb")/r["image"]
 assert hashlib.sha256(src.read_bytes()).hexdigest()==r["sha256"]
 name="CANUCS-NCF-"+r["image"]
 shutil.copyfile(src,out/name)
 rows.append(dict(filename=name,sha256=r["sha256"],source=z["source"],ra_icrs_deg=float(z["ra_icrs_deg"]),
                  dec_icrs_deg=float(z["dec_icrs_deg"]),z_spec=float(z["z_spec"]),possible_lens_label="unknown"))
assert rows and len(rows)==len(list(out.glob('*.png')))
doc={"held_sample_type":"exploratory spectrum-selected independent sky, not a lens control or valid prevalence sample",
     "native_window_arcsec":3.78,"maximum_review_count":10,"truth_labels":0,"rule":"prior-qualified 65 AND strict four-band output support; no lens or redshift ranking",
     "source_order":"All passed rows; ESA rank only selects reviews. No scientific threshold assigned.", "inputs":rows}
Path("canucs-fixed-review.json").write_text(json.dumps(doc,indent=2)+"\n")
print("FROZEN",len(rows),hashlib.sha256(Path("canucs-fixed-review.json").read_bytes()).hexdigest())
