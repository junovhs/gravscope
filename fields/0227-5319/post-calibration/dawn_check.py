from pathlib import Path
from astropy.io import fits
import concurrent.futures as cf
import subprocess,json,urllib.parse,csv
ids=(1200,15603,16860,17480,17485,13675,13883)
T=fits.getdata(next(Path('../beacon_0227-5319').glob('*master.fits')))
def work(k):
    a=T[T['id']==k][0]; u='https://grizli-cutout.herokuapp.com/nirspec_extractions?'+urllib.parse.urlencode({'coords':f"{float(a['ra']):.8f},{float(a['dec']):.8f}",'size':'5','output':'csv'})
    p=Path(f'dawn-{k}.csv')
    q=subprocess.run(['curl','-fLsS','--max-time','21',u,'-o',str(p)],capture_output=True,text=True)
    return [k,u,q.returncode,([] if p.read_text().startswith('Nothing found for') else [r for r in csv.DictReader(p.open())]) if q.returncode==0 else q.stderr]
with cf.ThreadPoolExecutor(max_workers=4) as e:
    a=list(e.map(work,ids))
Path('dawn-receipt.json').write_text(json.dumps(a,indent=2)+'\n')
for o,u,c,q in a:print(o,c,len(q), q if q else '')
