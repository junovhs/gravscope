"""Reproduce four filtered inspection strips from the verified DAWN FITS subset."""
import json, math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import SymLogNorm
import numpy as np
from scipy.ndimage import gaussian_filter

ROOT=Path(__file__).resolve().parent
RECEIPT={(r["rank"],r["band"]):r for r in json.loads((ROOT/"native-receipt.json").read_text()) if r["status"]=="source_fits"}

def packet(path):
    raw=path.read_bytes(); out=[]; i=0
    while i+80<=len(raw):
        h={}
        while raw[i:i+3]!=b"END":
            c=raw[i:i+80].decode("ascii"); i+=80
            if c[8:10]=="= ":
                k=c[:8].strip(); v=c[10:].split("/")[0].strip().strip("'").strip(); h[k]=v
        i=2880*math.ceil((i+80)/2880)
        if h.get("NAXIS")=="0": continue
        assert h["BITPIX"]=="-32" and h["NAXIS"]=="2"
        nx,ny=int(h["NAXIS1"]),int(h["NAXIS2"])
        q=np.frombuffer(raw,dtype=">f4",count=nx*ny,offset=i).reshape(ny,nx).astype(float)
        i=2880*math.ceil((i+nx*ny*4)/2880)
        out.append((h,q))
    assert len(out)==2
    return out

BANDS={"47":["f115w","f200w","f356w","f444w"],**{r:["f115w","f150w","f277w","f444w"] for r in ("09","51","65")}}
FWHM={"f115w":.044,"f150w":.055,"f200w":.070,"f277w":.095,"f356w":.120,"f444w":.150}
COL="#f4f6fb"; BG="#0d1018"
for rank,bands in BANDS.items():
    panels={}
    x0,y0=RECEIPT[(rank,bands[0])]["hdus"][0]["center_at_pixels"]
    for b in set(bands)|{"f150w"}:
        (h,im),(_,w)=packet(ROOT/rank/(b+".fits"))
        ref=RECEIPT[(rank,b)]["hdus"][0]["center_at_pixels"]
        assert np.allclose(ref,[x0,y0],atol=.02) and h["FILTER"].lower().startswith(b)
        assert abs(abs(float(h["CD1_1"]))*3600-.05)<1e-5 and abs(float(h["CD2_2"])*3600-.05)<1e-5
        y,x=np.indices(im.shape); dx=(x-x0)*.05; dy=(y-y0)*.05
        g=np.isfinite(im)&np.isfinite(w)&(w>0)
        r=np.hypot(dx,dy); sky=np.median(im[g&(r>2.4)&(r<2.9)])
        a=np.where(g,im-sky,np.nan)
        panels[b]=a
    ex=((-.5-x0)*.05,(im.shape[1]-.5-x0)*.05,(-.5-y0)*.05,(im.shape[0]-.5-y0)*.05)
    markers=[(-.140,.036,"Bullet"),(-.992,.273,"Host")] if rank=="47" else []
    fig, axs=plt.subplots(1,4,figsize=(12,3.65),facecolor=BG)
    for ax,b in zip(axs,bands):
        a=panels[b]; z=a[(r<2.5)&np.isfinite(a)]
        hi=np.percentile(z,99.8); lo=-max(np.percentile(np.abs(z[z<0]),80) if np.any(z<0) else hi*.015,hi*.006)
        pic=np.arcsinh((a-lo)/max(.11*hi,1e-9))
        ax.imshow(pic,cmap="gray",origin="lower",extent=ex,interpolation="nearest",vmin=0,vmax=np.arcsinh((hi-lo)/max(.11*hi,1e-9)))
        ax.set(xlim=(-3,3),ylim=(-3,3),xticks=[],yticks=[]); ax.set_title(b.upper(),color=COL,fontsize=12,loc="left")
        for xx,yy,label in markers:
            ax.plot(xx,yy,marker="+",ms=7,color="#f6ca78",mew=.8)
        ax.set_facecolor(BG)
    axs[0].plot([1.55,2.55],[-2.55,-2.55],color=COL,lw=1.6)
    axs[0].text(2.05,-2.39,'1″',color=COL,ha="center",fontsize=8)
    axs[-1].text(1.95,2.5,"N ↑\nE ←",color=COL,fontsize=8,ha="left",va="top")
    fig.subplots_adjust(left=.02,right=.98,wspace=.055,top=.80,bottom=.12)
    fig.text(.023,.919,f"#{rank}  ·  JWST / NIRCam",color=COL,fontsize=18)
    fig.text(.023,.062,"DAWN/GriZli calibrated mosaic cutouts · 6″ × 6″ · 0.05″/pixel · individual display stretches"+(" · crosses: published host and bullet" if markers else ""),color="#b9c3d3",fontsize=10)
    fig.savefig(ROOT/f"rank-{rank}-native.png",dpi=160,facecolor=BG)
    plt.close(fig)
    def matched(b):
        a=panels[b]; g=np.isfinite(a)
        sigma=np.sqrt(.20**2-FWHM[b]**2)/2.35482/.05
        den=gaussian_filter(g.astype(float),sigma)
        return np.where(den>.95,gaussian_filter(np.where(g,a,0),sigma)/np.maximum(den,1e-12),np.nan)
    short,long=matched("f150w"),matched("f444w")
    cx,cy=(-.992,.273) if rank=="47" else (0,0)
    core=(np.hypot(dx-cx,dy-cy)<.20)&np.isfinite(short)&np.isfinite(long)
    alpha=short[core].sum()/long[core].sum(); assert alpha>0
    d=short-alpha*long
    lim=np.percentile(np.abs(d[(r<2)&np.isfinite(d)]),99)
    fig,ax=plt.subplots(figsize=(5,5.15),facecolor=BG)
    art=ax.imshow(d,cmap="RdBu_r",origin="lower",extent=ex,interpolation="nearest",norm=SymLogNorm(max(lim/12,1e-8),vmin=-lim,vmax=lim))
    ax.set(xlim=(-3,3),ylim=(-3,3),xticks=[],yticks=[])
    for xx,yy,label in markers: ax.plot(xx,yy,marker="+",ms=7,color="black",mew=.8)
    ax.set_title(f"#{rank}  ·  Color residual",color=COL,fontsize=16,loc="left")
    bar=fig.colorbar(art,ax=ax,shrink=.65,pad=.035);bar.ax.tick_params(colors=COL,labelsize=7)
    fig.subplots_adjust(left=.045,right=.95,top=.91,bottom=.12)
    fig.text(.045,.07,f"F150W − {alpha:.3f} × F444W · core-scaled · approximate 0.20″ PSF",color=COL,fontsize=8)
    fig.text(.045,.041,"Color contrast only; not a physical foreground subtraction or redshift map.",color="#b9c3d3",fontsize=8)
    fig.savefig(ROOT/f"rank-{rank}-residual.png",dpi=145,facecolor=BG);plt.close(fig)
    print(rank,"valid core",int(core.sum()),"alpha",alpha,flush=True)
