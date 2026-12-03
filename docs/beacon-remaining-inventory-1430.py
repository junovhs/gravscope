"""Check published-but-unreviewed fields for real public archive products."""
import concurrent.futures,json,re
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from xml.etree import ElementTree as E
fields=['1420+5253','0332-2749','0014-3025','0332-2745','1526+3559','1526+3560','2325-1216']
base='https://beacon-jwst.s3.us-west-1.amazonaws.com/'
def get(f):
    err=[]
    for slug in (f.replace('+','p'),f):
        url=base+'?'+urlencode(dict(prefix='beacon_'+slug+'/'))
        try:
            with urlopen(url,timeout=10) as r: raw=r.read(150000)
            top=E.fromstring(raw);rows=[(x.findtext('{*}Key'),int(x.findtext('{*}Size'))) for x in top.findall('.//{*}Contents')]
            if not rows:continue
            science={re.search(r'(F[0-9]+[A-Z])_drz_sci',k)[1]:[k,n] for k,n in rows if re.search(r'(F[0-9]+[A-Z])_drz_sci',k)}
            rms={re.search(r'(F[0-9]+[A-Z])_drz_rms',k)[1]:[k,n] for k,n in rows if re.search(r'(F[0-9]+[A-Z])_drz_rms',k)}
            return dict(field=f,listing=url,science=science,rms=rms,
                        legacy_inputs_present=all(b in science for b in ['F150W','F277W','F356W']),
                        note='Listings only; actual pixel footprint and registration checks pending.')
        except Exception as e:err.append(str(e))
    return dict(field=f,errors=err,note='No live verified listing; not absence of archive data.')
with concurrent.futures.ThreadPoolExecutor(6) as ex:Z=list(ex.map(get,fields))
Path('remaining-public-products.json').write_text(json.dumps(Z,indent=2)+'\n')
print(*[(r['field'],list(r.get('science',{})),r.get('legacy_inputs_present'),r.get('errors')) for r in Z],sep='\n')
