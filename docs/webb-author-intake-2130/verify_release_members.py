"""Cross-check owner bundle against the official Zenodo v1 record."""
import argparse, csv, hashlib, io, json, zipfile
from pathlib import Path
import pyarrow.parquet as pq
import pyarrow.compute as pc
from verify_handoff import EXPECTED, sha256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("handoff",type=Path)
    p.add_argument("official_metadata",type=Path)
    p.add_argument("report",type=Path)
    a=p.parse_args()
    assert sha256(a.handoff)==EXPECTED
    j=json.loads(a.official_metadata.read_bytes())
    assert j["doi"]=="10.5281/zenodo.19147582" and int(j["id"])==19147582
    off={f["key"]:f for f in j["files"]}
    result={"zenodo_doi":j["doi"],"zenodo_title":j["title"],"license":j["metadata"]["license"],
            "record_sha256":sha256(a.official_metadata),
            "release_files":[{k:f[k] for k in ["key","size","checksum"]} for f in j["files"]],
            "verified_members":[]}
    with zipfile.ZipFile(a.handoff) as z:
        manifest={v[1].lstrip("*"):v[0] for row in z.read("SHA256SUMS").decode().splitlines()
                  if (v:=row.split(maxsplit=1))}
        for filename, h in manifest.items():
            assert hashlib.sha256(z.read(filename)).hexdigest()==h, filename
        for name in z.namelist():
            if name not in off:continue
            b=z.read(name)
            m5=hashlib.md5(b).hexdigest()
            assert len(b)==off[name]["size"] and "md5:"+m5==off[name]["checksum"], name
            row={"member":name,"size_bytes":len(b),"md5":m5,
                 "sha256":hashlib.sha256(b).hexdigest(),"release_identity_match":True}
            if name.endswith(".parquet"):
                obj=pq.ParquetFile(io.BytesIO(b))
                row.update(rows=obj.metadata.num_rows,row_groups=obj.num_row_groups,columns=obj.schema_arrow.names)
                if name=="all_cutouts_df.parquet":
                    row["by_catalogue"]=pc.value_counts(obj.read(columns=["CATALOGUE"],use_threads=False)["CATALOGUE"]).to_pylist()
            else:
                row["rows"]=len(list(csv.DictReader(io.StringIO(b.decode()))))
            result["verified_members"].append(row)
    result["handoff_manifest_checks"]=len(manifest)
    a.report.write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()
