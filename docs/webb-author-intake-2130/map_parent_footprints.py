"""Geometric acceptance only: never convert footprint membership into SCI/WHT QA."""
import io,json,math,re,zipfile
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
BANDS=("f115w","f150w","f277w","f444w")
with zipfile.ZipFile('handoff.zip') as z:
    table=pq.ParquetFile(io.BytesIO(z.read('jwst_stage3_footprints.parquet'))).read(use_threads=False)
file_col=table['file_path'].to_pylist()
foot=table['footprint'].to_pylist()
frozen=json.load(open('frozen-image-request.json'))['selected']
out=[]
for item in frozen:
    a=item["ra_icrs_deg"]; b=item["dec_icrs_deg"]
    valid={c:[] for c in BANDS}
    bad=0
    for file,world in zip(file_col,foot):
        match=re.search(r"-(f\d+w)_i2d\.fits(?:\.gz)?$",file)
        if not match or match[1] not in valid:continue
        if len(world)<3 or any(len(v)!=2 for v in world):bad+=1;continue
        vertices=np.array(world)
        x=((vertices[:,0]-a+180)%360-180)*math.cos(math.radians(b))*3600
        y=(vertices[:,1]-b)*3600
        if not(x.min()<=0<=x.max() and y.min()<=0<=y.max()):continue
        x1=np.roll(x,-1);y1=np.roll(y,-1)
        crosses=(y>0)!=(y1>0)
        with np.errstate(divide="ignore",invalid="ignore"):
            ray=x-y*(x1-x)/(y1-y)
        if int(np.sum(crosses&(ray>0)))%2!=1:continue
        dx=x1-x;dy=y1-y
        with np.errstate(divide="ignore",invalid="ignore"):
            u=np.where((dx**2+dy**2)>0,np.clip(-(x*dx+y*dy)/(dx**2+dy**2),0,1),0)
        margin=float(np.min(np.hypot(x+u*dx,y+u*dy)))
        valid[match[1]].append({"product_basename":Path(file).name,"approx_polygon_edge_arcsec":round(margin,3)})
    for c in BANDS:valid[c].sort(key=lambda x:(-x["approx_polygon_edge_arcsec"],x["product_basename"]))
    out.append({"filename":item["filename"],"ra_icrs_deg":a,"dec_icrs_deg":b,
                "bands":valid,"bands_with_geometry":sum(bool(x) for x in valid.values()),
                "footprint_records_failing_polygon_shape":bad,"pixel_coverage_is_verified":False})
Path('geometric-parent-coverage.json').write_text(json.dumps(out,indent=2)+"\n")
for r in out:print(r["filename"],dict((k,len(v)) for k,v in r["bands"].items()))
