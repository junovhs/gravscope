"""Verify ESO spectrum and catalogue rows and run fixed signed absorption tests."""
import hashlib, json, math, sys, re, html
from pathlib import Path
import numpy as np
from astropy.io import fits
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

native,desi=map(Path,sys.argv[1:3])
def sha(v):return hashlib.sha256(v).hexdigest()
def read_record(p,l,h):
    b=p.read_bytes()
    assert len(b)==l and sha(b)==h
    return p
def conv(v):
    if isinstance(v,bytes):return v.decode()
    if isinstance(v,np.generic):v=v.item()
    return None if isinstance(v,float) and not math.isfinite(v) else v

table=read_record(native/"lega-c-120120-3.fits",2016000,"584bc0da2265c464a7d68a2f8b5edef2707da1bcb58e9dad433e6faf9dc258ae")
spectrum=read_record(native/"lega-c-120120-0.fits",155520,"4f8d32cec5e9984af9cc0adda83ec41546a6d496321f7796eabf39f87ef648cc")
fields=("OBJECT","SPECT_ID","RAJ2000","DECJ2000","Filename","FLAG_PRIMARY","Z","SIGMA_STARS_PRIME",
        "SIGMA_STARS_PRIME_ERR","SIGMA_GAS_PRIME","SIGMA_GAS_PRIME_ERR","FLAG_MORPH","FLAG_SPEC","SN","SN_RF_4000",
        "OII_3727_FLUX","OII_3727_ERR","OIII_4959_FLUX","OIII_4959_ERR","OIII_5007_FLUX","OIII_5007_ERR",
        "LICK_D4000_N","LICK_D4000_N_ERR","LICK_HD_A","LICK_HD_A_ERR","LICK_HG_A","LICK_HG_A_ERR",
        "LICK_G4300","LICK_G4300_ERR","LICK_HB","LICK_HB_ERR")
with fits.open(table,memmap=False) as h:
    h.verify("exception")
    d=h[1].data;assert len(d)==4081
    rows=[{k:conv(row[k]) for k in fields} for row in d if row["OBJECT"]==120120]
assert len(rows)>=1
lega=next(r for r in rows if r["SPECT_ID"].strip().lstrip("M")=="8_120120")
Z={"LEGA_C_catalogue":lega["Z"],"AAT_DR1":.717354688174039,"AAT_OIII_low_alias":.2780415713815543}
REST={"Ca_K_3935":(3934.777,),"Ca_H_3970":(3969.588,),"G_4306":(4305.61,),
      "H_delta_4103":(4102.89,),"H_gamma_4342":(4341.68,)}
def testlines(w,f,iv,mask,frames):
    ans={}
    for key,z in Z.items():
        ans[key]={}
        for n,wl in REST.items():
            rr={}
            for shift in frames:
                # fixed shift in observed-frame Angstroms, not a fitted velocity
                rr[str(shift)]=[fit_local(w-shift,f,iv,mask,z,wl,s) for s in (2.5,4,5.5)]
            ans[key][n]=rr
    return ans
with fits.open(spectrum,memmap=False) as h:
    h.verify("exception")
    assert h[0].header["OBJECT"]=="M8_120120"
    t=h["PHASE3SPECTRA"].data[0]
    w,f,e,m=[np.asarray(t[k],float) for k in ("WAVE","FLUX","ERR","QUAL")]
    assert len(w)==6166 and (np.diff(w)>0).all()
    ok=np.isfinite(e)&(e>0)
    iv=np.zeros_like(e);iv[ok]=1/e[ok]**2
    ea=dict(pixels=len(w),usable=int((ok&np.isfinite(f)&(m==0)).sum()),wavelength_limits=[float(w.min()),float(w.max())],
            fits_sha256=sha(spectrum.read_bytes()),fits_specreference=h[0].header.get("SPECSYS"),tests=testlines(w,f,iv,m,(-2,0,2)))
desi_raw=(desi/"receipt.json").read_bytes()
assert sha(desi_raw)=="201c159b9c30ab74e1b3a9ea8b22c20d4c7ae68bde154b4cf30a7b108b5b1a48"
dd=[]
for release,data in json.loads(desi_raw)["desi"].items():
    for v in data["spectra"]:
        if v["targetid"]!="39627841599445149":continue
        q=read_record(desi/v["file_name"],v["bytes"],v["sha256"])
        with np.load(q,allow_pickle=False) as z:
            r=testlines(*(z[k] for k in ("wavelength","flux","ivar","mask")),(0,))
        dd.append(dict(release=release,survey=v["survey"],sha256=v["sha256"],z=v["redshift"],tests=r))
assert len(dd)==3
blocked={}
for k in ("102801921","103087126"):
    b=read_record(native/(k+"-0.fits"),4964,"efd4fd23dea539c0aeec3f691154d04d16ef0e23ef3de745e552f13a1eb09e5f").read_bytes()
    s=b.decode("utf-8",errors="replace")
    blocked[k]=dict(title=next(iter(re.findall(r"<title>(.*?)</title>",s,re.I|re.S)),None),
        response_text=" ".join(html.unescape(re.sub(r"<[^>]+>"," ",s)).split())[:300],
        html=bool(re.search(r"<!doctype\s+html|<html",s,re.I)),
        on_disk_is_calibrated_spectrum=False)
r=dict(lega_c_exact_catalogue_rows=rows,lega_c_native_spectrum=ea,desi_reopened=dd,aat_download_denials=blocked,
       spectral_fits="local fixed-window signed formal flux fits; sky, continuum, sampling and cross-edition dependencies remain; no classification",
       model_fit=False,labels_added=0)
b=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode()
Path(sys.argv[3]).write_bytes(b)
print("LEGA_EXACT",json.dumps(rows,separators=(",",":")),flush=True)
print("AAT_DENIAL",json.dumps(blocked,separators=(",",":")),flush=True)
def compact(s):
    return {r:{n:{i:[x.get("snr",x["status"]) for x in v] for i,v in shifts.items()} for n,shifts in group.items()} for r,group in s.items()}
print("LEGA_ABSORPTION",json.dumps(dict(**{k:v for k,v in ea.items() if k!="tests"},tests=compact(ea["tests"])),separators=(",",":")),flush=True)
for x in dd:print("DESI_ABSORPTION",json.dumps(dict(**{k:v for k,v in x.items() if k!="tests"},tests=compact(x["tests"])),separators=(",",":")),flush=True)
print("ABSORPTION_RECEIPT_SHA",sha(b),flush=True)
