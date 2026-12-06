"""Deterministic synthetic scaling fixture; no science pixel or model inputs."""
import json, resource, time
from split_isolation_audit import audit
N=24000
fam=lambda i:f"synthetic:family-{i//4:05d}"
src=lambda i:("synthetic",f"source-{i:05d}")
asset=lambda i:f"astrodeep_jw99999-o{(i%255)+1:03d}_t001_nircam_clear-{i:05d}.png"
known={src(i):{"family_key":fam(i),"family_scope":"synthetic_fixture"} for i in range(N)}
a=[(src(i),asset(i),.09) for i in range(N)] + [(src(i),asset(i-1),.15) for i in range(1,N)]
t=time.perf_counter()
r=audit(known,a,{asset(0):"train",asset(N-1):"test"})
elapsed=time.perf_counter()-t
assert r["total_association_edges"]==2*N-1 and r["unique_release_files"]==N
assert r["isolation_groups"]==1 and r["groups_crossing_supplied_splits"]==1
assert r["parent_keys_crossing_supplied_splits"]==0
assert len(r["groups"][0]["family_keys"])==N//4 and r["physical_identities_merged_from_proximity"]==0
print("SYNTHETIC_SCALE",json.dumps(dict(components=N,physical_fixture_keys=N//4,edges=2*N-1,files=N,
      isolation_groups=r["isolation_groups"],group_conflicts=r["groups_crossing_supplied_splits"],
      parent_conflicts=r["parent_keys_crossing_supplied_splits"],
      wall_seconds_for_audit=round(elapsed,4),max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      synthetic_only=True)),flush=True)
