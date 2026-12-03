"""Fixed Euclid DR1 deep_survey NEXUS pilot and optical matching. No image values used here."""
import csv, json, math, sys
from pathlib import Path
from itertools import permutations
from astropy.coordinates import SkyCoord
from astropy import units as u
pre=Path(sys.argv[1] if len(sys.argv)>1 else '../gravscope-nexus-preflight')
candidate_ids=['2684277795652560857','2684298258652562123','2684647824652495209']
alt={r['i']:r for r in json.loads((pre/'alternative-cones.json').read_text())}

def sn(p,b):
    a,e=map(lambda k: float(p[f'{k}_{b}_3fwhm_aper']),('flux','fluxerr'))
    return a/e if e>0 else -math.inf
def coord(p):return SkyCoord(float(p['ra'])*u.deg,float(p['dec'])*u.deg)
def pairrow(label,c,source,host,sep):
    return dict(label=label,cone=c,source=source,host=host,sep=sep,h_sn=sn(source,'h'),vis_sn=sn(source,'vis'))

cands=[]; controls=[]; stats=[]
for c in (2,3):
    a=alt[c]; rows=list(csv.DictReader((pre/f'deep-cone-{c}.csv').open()))
    good=[p for p in rows if p['tileid']=='101832245' and int(p['det_quality_flag'])==0]
    byid={p['object_id']:p for p in good}
    for p in a['pairs']:
        if p['source'] not in candidate_ids:continue
        s=byid[p['source']]; h=byid[p['neighbors'][0][1]]
        cands.append(pairrow('N'+str(len(cands)+1),c,s,h,coord(s).separation(coord(h)).arcsec))
    bright=[p for p in good if p['vis_det']=='1' and sn(p,'vis')>=10 and float(p['segmentation_area'])>=30]
    sources=[p for p in good if p['vis_det']=='1' and sn(p,'h')>=5]
    hco=SkyCoord([float(p['ra']) for p in bright]*u.deg,[float(p['dec']) for p in bright]*u.deg)
    nopt=0
    for p in sources:
        eligible=[(sep,h['object_id'],h) for sep,h in zip(coord(p).separation(hco).arcsec,bright) if .24<=sep<=2.4 and p['object_id']!=h['object_id']]
        if not eligible:continue
        d,_,h=min(eligible)
        controls.append(pairrow('',c,p,h,d));nopt+=1
    stats.append(dict(cone=c,rows=len(rows),clean=len(good),nir_h5=len([r for r in good if r['vis_det']=='0' and sn(r,'h')>=5]),optical_candidates=nopt))
used={c[k]['object_id'] for c in cands for k in ('source','host')}
opt=[p for p in controls if all(p[k]['object_id'] not in used for k in ('source','host'))]
def dist(a,b):return abs(math.log(a['h_sn']/b['h_sn']))+abs(math.log(a['sep']/b['sep']))
def solve(cands):
    # Global minimum, with one-to-one objects and same-cone comparisons.
    eligible=[[q for q in opt if q['cone']==p['cone']] for p in cands]
    best=None
    from itertools import product
    for combination in product(*eligible):
        ids=[q[k]['object_id'] for q in combination for k in ('source','host')]
        if len(set(ids))!=len(ids):continue
        d=tuple(dist(p,q) for p,q in zip(cands,combination))
        row=(sum(d),tuple(ids),combination,d)
        if best is None or row[:2]<best[:2]:best=row
    return best
sol=solve(cands)
if sol is None:raise ValueError("No complete distinct same-cone optical assignment")
comparators=[]
for i,(p,q,d) in enumerate(zip(cands,sol[2],sol[3]),1):
    comparators.append({**q,'label':f'V{i}','matched_to':p['label'],'match_dist':d})
result=dict(candidates=cands,controls=comparators,counts=stats,selection='same cone unique min total abs(log H S/N ratio)+abs(log sep ratio); nearest eligible bright neighbor')
Path('repo-export/sample.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print([(p['label'],p['cone'],p['source']['object_id'],p['host']['object_id'],round(p['sep'],2),round(p['h_sn'],1)) for p in cands+comparators],flush=True)
