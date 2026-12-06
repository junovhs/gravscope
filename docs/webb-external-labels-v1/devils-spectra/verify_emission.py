"""Fixed-wavelength spectral diagnostics on hashed archive samples, not physical label assignment."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
p=Path(sys.argv[1])
s=json.loads((p/"receipt.json").read_bytes())
CENTER=39627841599445149
Z={"DESI_D10_EDR":.629224315671265,"DEVILS_AAT_DR1":.717354688174039,
   "OIII_low_alias_of_DEVILS_OII":3727.092*(1+.717354688174039)/5008.240-1}
REST={"OII_doublet":(3727.092,3729.875),"Hb":(4862.68,),"OIII_4960":(4960.295,),
      "OIII_5008":(5008.240,),"Ha":(6564.61,)}
def fit_local(x,y,w,m,z,rr,sigma):
    lines=np.array(rr)*(1+z)
    l,r=lines.min()-14,lines.max()+14
    sel=(x>=l)&(x<=r)
    ok=sel&np.isfinite(y)&np.isfinite(w)&(w>0)&(m==0)
    if int(ok.sum())<18 or any(q<x[0]+14 or q>x[-1]-14 for q in lines):
        return dict(status="insufficient wavelength/valid coverage",n_valid=int(ok.sum()),wavelengths_a=lines.tolist())
    xx=x[ok];a=(xx-lines.mean())/14
    g=np.exp(-.5*((xx[:,None]-lines[None,:])/sigma)**2).sum(axis=1)/(sigma*np.sqrt(2*np.pi)*len(lines))
    if any(not np.any(np.abs(xx-q)<=sigma) for q in lines):
        return dict(status="masked core",n_valid=int(ok.sum()),wavelengths_a=lines.tolist())
    mat=np.column_stack([np.ones(len(xx)),a,g]);noise=np.sqrt(w[ok])
    A=mat*noise[:,None];Y=y[ok]*noise
    coeff,_,rank,_=np.linalg.lstsq(A,Y,rcond=None)
    if rank!=3:return dict(status="rank failure")
    inv=np.linalg.inv(A.T@A);sigma_flux=float(np.sqrt(inv[2,2]));dof=len(Y)-rank
    return dict(status="measured",n_valid=len(xx),wavelengths_a=lines.tolist(),sigma_template_a=sigma,flux=float(coeff[2]),
                formal_sigma=sigma_flux,snr=float(coeff[2]/sigma_flux),chi2_dof=float(np.sum((A@coeff-Y)**2)/dof))
# Synthetic checks on the actual fit formula, not lens or spectral evidence.
x=np.linspace(5980,6020,101);eps=np.exp(-.5*((x-6000)/1.7)**2)/(1.7*np.sqrt(2*np.pi))
y=2+0.05*(x-6000)+10*eps
o=fit_local(x,y,np.ones_like(x),np.zeros_like(x),0,[6000],1.7)
assert abs(o["flux"]-10)<1e-8
o2=fit_local(x,y,np.ones_like(x),np.where(np.abs(x-6000)<2,1,0),0,[6000],1.7)
assert o2["status"]=="masked core"

rows=[]
for edition,d in s["desi"].items():
    for r in d.get("spectra",[]):
        if int(r["targetid"])!=CENTER:continue
        src=p/r["file_name"]
        assert src.parent==p and hashlib.sha256(src.read_bytes()).hexdigest()==r["sha256"]
        with np.load(src,allow_pickle=False) as f:
            a=[f[k].astype(float) for k in ("wavelength","flux","ivar","mask")]
            hyp={}
            for label,z in {**Z,"native_sparcl_redshift":float(r["redshift"])}.items():
                hyp[label]=dict(z=z,lines={k:[fit_local(*a,z,wv,s) for s in (1.25,1.75,2.50)] for k,wv in REST.items()})
            rows.append(dict(release=edition,source_sha256=r["sha256"],targetid=r["targetid"],
                             reported_spectrum_redshift=r["redshift"],hypotheses=hyp))
v=dict(uses="formal, mask-aware local diagnostics only; editions may share exposures and errors may be correlated",
       recovered_source_spectra=len(rows),labels_added=0,rows=rows)
b=(json.dumps(v,indent=2,allow_nan=False)+"\n").encode()
Path(sys.argv[2]).write_bytes(b)
for q in rows:print("DESI_LINE_FIT",json.dumps(q,separators=(",",":")),flush=True)
print("DESI_LINE_FIT_SHA",hashlib.sha256(b).hexdigest(),flush=True)
