import hashlib,json
from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as E
root=Path('.')
db={i.findtext('{*}Key').rsplit('/',1)[-1]:(i.findtext('{*}Key'),int(i.findtext('{*}Size'))) for i in E.parse('field.xml').findall('.//{*}Contents')}
rows=[]
for p in sorted(root.glob('field/*')):
 if p.name not in db:continue
 k,n=db[p.name]
 assert p.stat().st_size==n
 with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 rows.append(dict(path=p.name,url='https://beacon-jwst.s3.us-west-1.amazonaws.com/'+quote(k,safe='/'),size=n,sha256=sha))
Path('repo-export/native-inputs.json').write_text(json.dumps(rows,indent=2)+'\n')
