"""Split-isolation audit only. Positional edges never make a label or merge physical identities."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, hashlib, json, math, re

SOURCE="bergamini-2023-a2744-table2"
JADES="jades-dr4-goods-s-deepjwst"
A600={f"600.{stem}{letter}" for stem,suffixes in ((1,"abcd"),(3,"abc"),(4,"abc"),(5,"abc")) for letter in suffixes}
A200={f"{letter}200.{stem}{suffix}" for letter,stem in (("A",1),("B",2),("C",3)) for suffix in "ab"}
DIMA_PATTERN=re.compile(r"(?:astrodeep|cosmos)_(jw\d{5}-(?:[oc]\d{3,4})_t\d{3})_nircam_clear-.+\.png")
CUTS=(.2,.5,1.)
SPLITS={"train","validation","test"}
JADES_MAX=.5

class Union:
    def __init__(self): self.root={}
    def find(self,v):
        self.root.setdefault(v,v)
        while self.root[v]!=v:
            self.root[v]=self.root[self.root[v]]
            v=self.root[v]
        return v
    def join(self,u,v):
        a,b=self.find(u),self.find(v)
        if a!=b: self.root[max(a,b)]=min(a,b)
    def components(self):
        r=defaultdict(list)
        for v in sorted(self.root):r[self.find(v)].append(v)
        return list(r.values())

def file_key(name):
    if not isinstance(name,str):raise ValueError("Invalid release filename")
    p=DIMA_PATTERN.fullmatch(name)
    if not p or Path(name).name!=name:raise ValueError("Invalid release filename")
    return p[1]

def auditable_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]+",value):
        raise ValueError("Invalid source identifier")
    return value

def make_family(i,stem):
    i,stem=auditable_id(i),auditable_id(stem)
    if stem!=i[:-1] or not i[-1].isalpha(): raise ValueError("Unexpected published table stem")
    if i in A600:return f"{SOURCE}:source-600","source_declared"
    if i in A200:return f"{SOURCE}:model-sys-200","source_declared_model"
    # Table 2 defines the shared numerical stems. No prefix generalization.
    return f"{SOURCE}:table-stem-{stem}","table_stem_only"

def rows_from_receipt(doc,th):
    b=doc["abell2744"]["table"]
    if len(b)!=149 or len({r["id"] for r in b})!=149:raise ValueError("Expected all 149 published rows")
    if not A600.union(A200)<=set(x["id"] for x in b):raise ValueError("Missing source-declared family")
    known={}
    edges=[]
    for row in b:
        key=(SOURCE,auditable_id(row["id"]))
        group,scope=make_family(row["id"],row["id_stem"])
        known[key]={"family_key":group,"family_scope":scope,"table_stem":row["id_stem"]}
        for match in row["all_within_1arcsec"]:
            sep=match["sep_arcsec"]
            if not isinstance(sep,(int,float)) or not math.isfinite(sep) or not 0<=sep<=1:
                raise ValueError("Release edge outside the source receipt declaration")
            if sep<=th:edges.append((key,match["file"],sep))
    j=doc["jades"]
    ids={a["id"] for a in j["published_sources"]}
    if ids!={"183348","183349"}:raise ValueError("Expected both JADES source IDs")
    for i in ids:
        known[(JADES,i)]={"family_key":f"{JADES}:component-{i}","family_scope":"separate_spectroscopic_components"}
    j_max=min(JADES_MAX,th)
    for match in j["webb_centers_within_either_0p5arcsec"]:
        if set(match["offsets_arcsec"])!=ids:raise ValueError("Expected offsets to both JADES components")
        for i,sep in match["offsets_arcsec"].items():
            if not isinstance(sep,(int,float)) or not math.isfinite(sep) or sep<0:raise ValueError("Bad JADES separation")
            if sep<=j_max:edges.append(((JADES,i),match["file"],sep))
    return known,edges

def read_assignment_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError(f"Duplicate filename assignment: {k}")
        out[k]=v
    return out

def audit(known,edges,assignments=None):
    if assignments is None: assignments={}
    if not isinstance(assignments,dict) or any(not isinstance(sp,str) or sp not in SPLITS for sp in assignments.values()):
        raise ValueError("Split values must be train, validation, or test")
    records={}
    by_file=defaultdict(set)
    by_source=defaultdict(set)
    for source,name,sep in edges:
        if source not in known:raise ValueError(f"Unregistered source {source}")
        file_key(name)
        if not isinstance(sep,(int,float)) or isinstance(sep,bool) or not math.isfinite(sep) or sep<0:
            raise ValueError("Invalid positional separation")
        if (source,name) in records: raise ValueError("Duplicate evidence edge")
        records[source,name]=float(sep)
        by_file[name].add(source);by_source[source].add(name)
    unknown=sorted(set(assignments)-set(by_file))
    if unknown:raise ValueError(f"Unknown assigned file: {unknown[0]}")
    uf=Union()
    family_parents=defaultdict(set)
    for (source,name),sep in sorted(records.items()):
        family=known[source]["family_key"]
        family_parents[family].add(file_key(name))
        uf.join(("source",*source),("file",name))
        uf.join(("source",*source),("family",family))
    all_groups=[]
    for members in uf.components():
        files=[m[1] for m in members if m[0]=="file"]
        family_keys=[m[1] for m in members if m[0]=="family"]
        sources=[tuple(m[1:]) for m in members if m[0]=="source"]
        picked={n:assignments[n] for n in files if n in assignments}
        all_groups.append({"files":files,"source_ids":[list(x) for x in sources],"family_keys":family_keys,
            "parents":sorted({file_key(n) for n in files}),
            "unresolved_proximity_edges":sum(len(by_source[src])>1 or len(by_file[n])>1 for src in sources for n in by_source[src]),
            "assigned":picked,"cross_split":len(set(picked.values()))>1})
    p=defaultdict(set)
    for name,split in assignments.items():p[file_key(name)].add(split)
    return {"total_catalogue_components":len(known),"total_association_edges":len(records),
        "source_ids_with_edges":len(by_source),"unique_release_files":len(by_file),
        "release_files_with_multiple_source_rows":sum(len(s)>1 for s in by_file.values()),
        "source_ids_with_multiple_release_files":sum(len(s)>1 for s in by_source.values()),
        "families_with_multiple_parent_keys":sum(len(v)>1 for v in family_parents.values()),
        "isolation_groups":len(all_groups),"multi_family_isolation_groups":sum(len(g["family_keys"])>1 for g in all_groups),
        "groups_crossing_supplied_splits":sum(g["cross_split"] for g in all_groups),
        "parent_keys_crossing_supplied_splits":sum(len(v)>1 for v in p.values()),
        "groups":all_groups,"evidence":[{"source_id":list(k),"family":known[k],"file":n,"sep_arcsec":v,
             "ambiguous_by_proximity":len(by_source[k])>1 or len(by_file[n])>1} for (k,n),v in sorted(records.items())],
        "labels_added":0,"physical_identities_merged_from_proximity":0}

def run(doc,assignments=None):
    return {str(t):audit(*rows_from_receipt(doc,t),assignments) for t in CUTS} if assignments is None else audit(*rows_from_receipt(doc,1.),assignments)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_receipt",type=Path)
    p.add_argument("--assignments",type=Path,help="Proposed filename-to-split JSON. Uses 1.0 arcsec Abell / 0.5 arcsec JADES edges conservatively.")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    raw=a.source_receipt.read_bytes()
    src=json.loads(raw)
    result=run(src,json.loads(a.assignments.read_text(),object_pairs_hook=read_assignment_pairs) if a.assignments else None)
    out={"inputs_sha256":hashlib.sha256(raw).hexdigest(),"result":result}
    a.out.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    if a.assignments:
        return 3 if result["groups_crossing_supplied_splits"] else 0
    return 0

if __name__=="__main__":raise SystemExit(main())
