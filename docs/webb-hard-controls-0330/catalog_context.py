"""Crossmatch fixed published anchors and comparator cutouts against published tables."""
from pathlib import Path
import csv, hashlib,json
from astropy.coordinates import SkyCoord
import astropy.units as u
sources=[]
receipts=[]
for t in ('tablea1','tablea2','tablea3'):
 p=Path(t+'.tsv')
 lines=[l for l in p.read_text().splitlines() if l.strip() and not l.startswith('#')]
 tbl=list(csv.DictReader([lines[0],*lines[3:]],delimiter='\t'))
 assert tbl and {'Id','RA_ICRS','DE_ICRS','Class'}.issubset(tbl[0])
 for l in tbl:
  sources.append({'table':t,'id':l['Id'].strip(),'ra':float(l['RA_ICRS']),'dec':float(l['DE_ICRS']),'published_class':l['Class'].strip()})
 receipts.append({'table':t,'rows':len(tbl),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'url':f'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FA%2BA%2F696%2FA15%2F{t}&-out.all&-out.max=unlimited'})
p=Path('hlsp_canucs_jwst-hst_multi_macs0416-allmultim-cat_multi_v1_model.txt')
full=[]
for line in p.read_text().splitlines():
 if not line.strip() or line.startswith('#'):continue
 j=line.split()
 full.append({'id':j[0],'ra':float(j[1]),'dec':float(j[2]),'published_z':float(j[3]),'published_class':j[-1]})
source_url='https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/model/'+p.name
full_receipt={'rows':len(full),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'url':source_url}
sc=SkyCoord([r['ra'] for r in full]*u.deg,[r['dec'] for r in full]*u.deg)
s=SkyCoord([l['ra'] for l in sources]*u.deg,[l['dec'] for l in sources]*u.deg)
m=[]
for r in csv.DictReader(open('matched-scores.csv')):
 c=SkyCoord(float(r['ra_deg'])*u.deg,float(r['dec_deg'])*u.deg);v=c.separation(s).arcsec
 sel=[k for k in v.argsort() if v[k]<=2.68]
 vf=c.separation(sc).arcsec
 ks=[k for k in vf.argsort() if vf[k]<=2.68]
 m.append({'full_mast_nearest_arcsec':float(vf.min()),'full_mast_matches':[(full[k]|{'sep_arcsec':float(vf[k])}) for k in ks],'file':r['filename'],'pooled_rank':int(r['pooled_rank']),'nearest_arcsec':float(v.min()),
   'within_circumscribed_radius':[(sources[k]|{'sep_arcsec':float(v[k])}) for k in sel]})
o={'full_mast_catalogue':full_receipt,'vizier_appendix_tables':receipts,'radius_arcsec':2.68,'summary':m,
 'caution':'Circular context extends to square corners. VizieR appendix tables are a subset, not all 303 model constraints or every reported lens. A near row does not label the image center or prove a lens at the comparator.'}
Path('catalog-context.json').write_text(json.dumps(o,indent=2)+'\n')
print([(p['table'],p['rows']) for p in receipts]);print(full_receipt);print(*[(r['file'],r['pooled_rank'],r['full_mast_nearest_arcsec'],r['full_mast_matches']) for r in m if r['pooled_rank']<=5 or 'anchor' in r['file']],sep='\n')
