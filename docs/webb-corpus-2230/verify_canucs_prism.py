"""Link high-quality CANUCS photometry anchors to current public prism table by ID."""
import csv,json,hashlib,re
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
import urllib.request
class A(HTMLParser):
 def __init__(self,text):super().__init__(); self.urls=[];self.feed(text)
 def handle_starttag(self,t,a):
  if t=='a':
   h=dict(a).get('href','')
   if h.startswith('https://s3.amazonaws.com/grizli-canucs/nirspec/') and h.endswith('.spec.fits'):self.urls.append(h)
path=Path("canucs-preflight/prism.json")
prism=json.loads(path.read_text())['data']
x=list(csv.DictReader(open("canucs-ncf-positive-redshifts.csv")))
kept=[a for a in x if a["redshift_reference"]=="SA25" and a["secure_paper_rule"]=="True" and a["not_catalog_excluded"]=="True" and a["unflagged_3_arcsec_aperture_four_bands"]=="True"]
by={}
for a in kept:
 rows=[]
 for r in prism:
  if str(r[16])==a["source"] and str(r[17])==a["id_specz"] and r[19] is not None and abs(float(r[19])-float(a["z_spec"]))<.0002 and str(r[20])==a["z_q_ref"]:
   ff=A(str(r[27])).urls
   if len(ff)==1:rows.append({"fits_url":ff[0],"root":r[0],"estimated_exposure_seconds":r[8]})
 by[a["source"]]=rows
best=max((r for r in kept if by[r["source"]]),key=lambda a:float(a["z_spec"]),default=None)
receipt={"prism_rows_all_fields":len(prism),"public_table_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
 "ncf_prism_eligible":len(kept),"ncf_prism_ids_with_matching_rows":sum(bool(v) for v in by.values()),
 "eligible_ncf_rows":by,"highest_z_verified_table_match":best}
if best:
 q=by[best['source']][0]
 try:
  with urllib.request.urlopen(q["fits_url"],timeout=25) as f:
   raw=f.read(3_000_001)
  assert 2880<=len(raw)<=3_000_000 and raw.startswith(b'SIMPLE')
  p=Path("canucs-preflight/verified-prism-example.fits")
  p.write_bytes(raw)
  receipt["example_spectrum_bytes"]=len(raw)
  receipt["example_spectrum_sha256"]=hashlib.sha256(raw).hexdigest()
  receipt["example_spectrum_url"]=q["fits_url"]
 except (OSError,AssertionError) as err:receipt["example_spectrum_retrieval_error"]=str(err)
Path("canucs-prism-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps({k:v for k,v in receipt.items() if k!="eligible_ncf_rows"},indent=2))
