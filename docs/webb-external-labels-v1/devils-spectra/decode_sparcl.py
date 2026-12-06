"""Verify direct public SPARCL JSON by pinned hashes before converting arrays for measurements."""
import json, hashlib, math, sys
from pathlib import Path
import numpy as np
p,out=map(Path,sys.argv[1:3]);out.mkdir()
spec={"DESI-EDR":(2368143,"fc1bd2876768676db142e5e9212799e2dac55417d17428b4c3bc660dec96b073",3),
      "DESI-DR1":(4729236,"941a95d2e20870268cdd7aa9abb22f94ac0d461ca25acb838feb4a562638afa9",6)}
wanted={39627841599445149,39627841599442369,39627841599442403}
records={}
def dg(b):return hashlib.sha256(b).hexdigest()
for release,(n,pin,count) in spec.items():
    raw=(p/f"{release}-original.json").read_bytes()
    assert len(raw)==n and dg(raw)==pin
    head,*rows=json.loads(raw)
    assert len(rows)==count and head["status"]["success"] is True
    assert head["UNITS"][release]["wavelength"]=="AA"
    parsed=[]
    for i,r in enumerate(rows):
        names=("wavelength","flux","ivar","mask","wave_sigma","model")
        a={k:np.asarray(r[k],np.int64 if k=="mask" else float) for k in names if r.get(k) is not None}
        assert set(a)>={"wavelength","flux","ivar","mask"} and len({len(v) for v in a.values()})==1
        wave=a["wavelength"];target=int(r["targetid"])
        assert target in wanted and 1000<len(wave)<=15000 and all(v.ndim==1 for v in a.values())
        assert np.isfinite(wave).all() and (np.diff(wave)>0).all()
        q=out/f"{release}-{target}-{i}.npz"
        np.savez_compressed(q,**a)
        finite=np.isfinite(a["flux"])&np.isfinite(a["ivar"])&(a["ivar"]>0)&(a["mask"]==0)
        fl=("targetid","specid","sparcl_id","ra","dec","data_release","redshift","redshift_err",
            "redshift_warning","specprimary","spectype","program","survey","file","extra_files")
        meta={k:r.get(k) for k in fl}
        for k in ("targetid","specid"):
            if meta[k] is not None:meta[k]=str(meta[k])
        parsed.append(dict(**meta,file_name=q.name,bytes=q.stat().st_size,sha256=dg(q.read_bytes()),
             pixels=len(wave),valid_pixels=int(finite.sum()),lambda_min=float(wave[0]),lambda_max=float(wave[-1]),
             arrays=sorted(a)))
    assert {int(v["targetid"]) for v in parsed}==wanted
    records[release]=dict(original_bytes=n,original_sha256=pin,spectra=parsed,units=head["UNITS"][release])
    for row in parsed:print("DESI_EXACT",release,json.dumps(row,separators=(",",":")),flush=True)
body=(json.dumps(dict(desi=records,labels_added=0),indent=2,allow_nan=False)+"\n").encode()
(out/"receipt.json").write_bytes(body)
print("DESI_VERIFIED_SHA256",dg(body),flush=True)
