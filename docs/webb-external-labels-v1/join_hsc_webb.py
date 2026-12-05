"""Coordinate-only join of public HSC inspection grades to Webb cutout centers."""
import collections as c
import csv
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def points(ra, dec):
    a, d = np.deg2rad(ra), np.deg2rad(dec)
    return np.column_stack((np.cos(d)*np.cos(a), np.cos(d)*np.sin(a), np.sin(d)))

def main():
    t, m = map(Path, sys.argv[1:3])
    mh = sha(m)
    if mh != '54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b':
        raise ValueError('Incorrect JWST release table')
    lines = [x for x in t.read_text().splitlines() if x.strip() and not x.startswith('#')]
    full = list(csv.DictReader([lines[0]] + lines[3:], delimiter='\t'))
    if len(full) != 14152:
        raise ValueError('Wrong or truncated HSC table')
    grade_zero = [r for r in full if float(r['G']) == 0.0]
    display = pq.read_table(m, columns=['RA','DEC','CATALOGUE','file_path'])
    r, d = (np.asarray(display[k].to_numpy()) for k in ('RA','DEC'))
    cat = display['CATALOGUE'].to_pylist()
    assert len(r) == len(d) == 614015 and np.all(np.isfinite(r)) and np.all(np.isfinite(d))
    tree = cKDTree(points(r, d))
    cohorts = {}
    for cohort, rows in [('all_grade_0',grade_zero),('grade_0_and_at_least_4_graders',[r for r in grade_zero if int(r['Ngraders']) >= 4])]:
        b = points([float(z['RAJ2000']) for z in rows], [float(z['DEJ2000']) for z in rows])
        slices = {}
        for rad in (0.25,0.5,1.0,2.0,5.0):
            matches = tree.query_ball_point(b, 2*np.sin(np.deg2rad(rad/3600)/2))
            w = {j for a in matches for j in a}
            slices[str(rad)] = dict(hsc_centers_with_match=sum(bool(a) for a in matches),
                                    hsc_centers_with_multiple_webb_matches=sum(len(a)>1 for a in matches),
                                    distinct_webb_rows=len(w),
                                    webb_rows_by_catalogue=dict(c.Counter(cat[i] for i in sorted(w))))
        cohorts[cohort] = dict(source_rows=len(rows), matches_at_radius_arcsec=slices)
    b = points([float(z['RAJ2000']) for z in grade_zero],
               [float(z['DEJ2000']) for z in grade_zero])
    distances, indices = tree.query(b, k=1)
    arcsec = np.rad2deg(2*np.arcsin(np.clip(distances/2, 0, 1)))*3600
    nearby = sorted(np.flatnonzero(arcsec <= 0.25), key=lambda k: arcsec[k])
    files = display['file_path'].to_pylist()
    nearest_plus4 = min(float(arcsec[k]) for k, z in enumerate(grade_zero)
                        if int(z['Ngraders']) >= 4)
    out = dict(hsc_table_source='https://doi.org/10.26093/cds/vizier.36990350',
               hsc_table_raw_sha256=sha(t), hsc_table_data_sha256=hashlib.sha256(('\n'.join(lines[3:])+'\n').encode()).hexdigest(),
               webb_metadata_sha256=mh, webb_rows=len(r), hsc_rows=len(full),
               grade_zero_by_number_of_graders=dict(c.Counter(int(r['Ngraders']) for r in grade_zero)),
               result=cohorts, labels_created=0,
               caveat='HSC grade zero is an optical inspection judgment, not Webb truth. Center matches do not establish equal rendering, valid image footprint, or detector evaluation.')
    out.update(
        hsc_table_query='https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FA%2BA%2F699%2FA350%2Ftable2&-out.max=unlimited',
        hsc_grade_definition='https://arxiv.org/html/2503.07733#S4.SS2',
        nearest_plus4_arcsec=nearest_plus4,
        closest_rows=[dict(ra_deg=float(grade_zero[k]['RAJ2000']),
                           dec_deg=float(grade_zero[k]['DEJ2000']),
                           hsc_grade=0, graders=int(grade_zero[k]['Ngraders']),
                           separation_arcsec=float(arcsec[k]),
                           webb_basename=Path(files[indices[k]]).name)
                      for k in nearby])
    if out['hsc_table_data_sha256'] != 'dbccdee6cc0f6203dd441fac9caeb8ef5739b05973fe06163c3adadde224fd8c':
        raise ValueError('HSC data rows differ from the audited table')
    print(json.dumps(out,indent=2))

if __name__=='__main__':
    main()
