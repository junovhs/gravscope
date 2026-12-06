"""Geometry and edition provenance only, not pixel-coverage or labels."""
import hashlib, json, math, re, sys
from pathlib import Path

BANDS=("f115w","f150w","f277w","f444w")
FILES={
    "jwst_stage3_footprints.parquet": (357891,3663,"0a9238c2e0be3586d38fedc748854bf754873cb81e39fde4c243fe45064a5594"),
    "cosmos_footprint_matches.parquet": (7777891,393429,"aec2e3d5a3cdc0ec7a16724086c40b24f27f01b9834c66c60dd1357f523e6507"),
}
RX=re.compile(r"-(f\d+w)_i2d\.fits(?:\.gz)?$")
TARGET=re.compile(r"cosmos_(jw01727-o\d{3}_t\d{3}_nircam_clear)-\d+\.\d+-\d+\.\d+\.png")

def margin(world, ra, dec):
    """Approximate distances on a small tangent-plane patch, not a FITS boundary."""
    if not isinstance(world,list) or len(world)<3 or any(not isinstance(p,list) or len(p)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in p) for p in world):
        return "invalid",None
    proj=[(((r-ra+180)%360-180)*math.cos(math.radians(dec))*3600,(d-dec)*3600) for r,d in world]
    if not (min(x for x,y in proj)<=0<=max(x for x,y in proj) and min(y for x,y in proj)<=0<=max(y for x,y in proj)):
        return "outside",None
    crosses=0; distances=[]
    for (x,y),(x1,y1) in zip(proj,proj[1:]+proj[:1]):
        dx,dy=x1-x,y1-y
        if (y>0)!=(y1>0) and x-y*dx/dy>0:crosses+=1
        z=dx*dx+dy*dy
        k=min(1,max(0,-(x*dx+y*dy)/z)) if z else 0
        distances.append(math.hypot(x+k*dx,y+k*dy))
    if min(distances)<1e-8:return "boundary",min(distances)
    return ("inside",min(distances)) if crosses%2 else ("outside",None)

def load_pinned(folder,name,columns):
    import pyarrow.parquet as pq
    p=folder/name
    size,count,digest=FILES[name]
    if p.stat().st_size!=size or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        raise ValueError("Publisher bytes differ: "+name)
    table=pq.read_table(p,columns=columns,use_threads=False)
    if table.num_rows!=count:raise ValueError("Publisher row count differs: "+name)
    return table

def main(folder,selection,out):
    sky=load_pinned(folder,"jwst_stage3_footprints.parquet",["file_path","footprint"])
    tab=load_pinned(folder,"cosmos_footprint_matches.parquet",["RA","DEC","file_path","seg_area"])
    rows=json.loads(selection.read_text())
    if len(rows)!=6 or len({r["filename"] for r in rows})!=6 or any(not TARGET.fullmatch(r["filename"]) for r in rows):raise ValueError("Expected six pinned targets")
    sky_paths, polys=(sky[c].to_pylist() for c in ["file_path","footprint"])
    coordinates={(r["ra"],r["dec"]):[] for r in rows}
    ras,decs,paths,seg=(tab[c].to_pylist() for c in ["RA","DEC","file_path","seg_area"])
    for i,(a,b,p,s) in enumerate(zip(ras,decs,paths,seg)):
        if (a,b) in coordinates:coordinates[(a,b)].append({"table_row_zero_based":i,"basename":Path(p).name,"seg_area":s})
    for r in rows:
        code=TARGET.fullmatch(r["filename"])[1]
        catalog=coordinates[(r["ra"],r["dec"])]
        r["exact_catalog_rows"]=catalog
        r["catalog_rows_with_filename_stem"]=sum(q["basename"].startswith(code+"-") for q in catalog)
        r["historical_band_candidates"]={b:[] for b in BANDS}
        r["invalid_target_band_polygons"]=0
        half_diag={str(s):3.5*math.sqrt(r["plan_seg_area"]/math.pi)*s/math.sqrt(2) for s in (.03,.06)}
        r["conditional_half_diagonal_arcsec"]=half_diag
        for i,(p,polygon) in enumerate(zip(sky_paths,polys)):
            hit=RX.search(p) if isinstance(p,str) else None
            if not hit or hit[1] not in BANDS:continue
            status,dist=margin(polygon,r["ra"],r["dec"])
            if status=="invalid":r["invalid_target_band_polygons"]+=1
            if dist is None:continue
            name=Path(p).name
            r["historical_band_candidates"][hit[1]].append(dict(
                table_row_zero_based=i, basename=name, match= status,
                approx_edge_arcsec=round(dist,6),same_filename_stem=name.startswith(code+"-"),
                conditional_half_diag_clears_edge={s:dist>=m for s,m in half_diag.items()}))
    receipt=dict(source_doi="10.5281/zenodo.19147582",source_files=FILES,source_rows=rows,
        polygon_checks_upper_bound=6*sky.num_rows,publisher_catalog_rows_scanned=tab.num_rows,
        fits_downloads=0,labels_admitted=0,pixel_coverage_verified=False)
    out.write_text(json.dumps(receipt,indent=2)+"\n")
    for r in rows:
        print("PRODUCT_EVIDENCE "+json.dumps(r,separators=(",",":")),flush=True)

def tests():
    a=[[-.01,-.01],[.01,-.01],[.01,.01],[-.01,.01]]
    assert margin(a,0,0)[0]=="inside" and abs(margin(a,0,0)[1]-36)<1e-8
    assert margin(a,0,.02)[0]=="outside" and margin(a,0,.01)[0]=="boundary"
    assert margin([[1,2],[3,4]],0,0)==("invalid",None)
    b=[[(359.99 if x<0 else x),y] for x,y in a]
    assert margin(b,0,0)[0]=="inside"
    print("PASS: inside, exact edge, outside, RA wrap and malformed polygon.",flush=True)

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:tests()
    else:main(*map(Path,sys.argv[1:]))
