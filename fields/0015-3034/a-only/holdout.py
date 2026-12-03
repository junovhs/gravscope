"""A-only SIE+shear finite source predictive screen. Python 3 + astropy/scipy/lenstronomy."""
import argparse,json,hashlib,os
from pathlib import Path
from functools import partial
import numpy as np
from scipy.optimize import least_squares, lsq_linear, nnls
from scipy.signal import fftconvolve
from scipy.special import logsumexp
from scipy.ndimage import maximum_filter
from astropy.io import fits
from astropy.wcs import WCS
from lenstronomy.LensModel.lens_model import LensModel
import warnings
warnings.filterwarnings("ignore", category=Warning, module="astropy")
ap=argparse.ArgumentParser()
ap.add_argument("phase",choices=["train","unseal"])
ap.add_argument("--input",type=Path,default=Path("../gravscope-agent-0015s"))
ap.add_argument("--label",default="main")
ap.add_argument("--n",type=int,default=1400)
ap.add_argument("--split",default="")
ap.add_argument("--ucut",type=float,default=.12)
ap.add_argument("--core",type=float,default=0.)
args=ap.parse_args()
P=args.input/"0015-3034"; S=args.input/"psf"
N=119
bands=["F150W","F277W","F356W"]
cat=fits.getdata(next(P.glob("*master.fits")))
def coord(id):
    r=cat[cat["id"]==id][0]
    return (float(r["ra"]),float(r["dec"]))
paths=[next(P.glob("*"+b+"_drz_sci.fits")) for b in bands]
w=WCS(fits.getheader(paths[0])).celestial
cx,cy=map(float,w.world_to_pixel_values(*coord(10240)))
a=np.array(w.world_to_pixel_values(*coord(10484)),dtype=float)
ix,iy=round(cx),round(cy)
lo,hi=-(N//2),(N+1)//2
pixel=3600*np.linalg.norm(w.pixel_scale_matrix[:,0])
shape=(N,N)
yp,xp=np.mgrid[iy+lo:iy+hi,ix+lo:ix+hi]
X=(xp-cx)*pixel;Y=(yp-cy)*pixel; R=np.hypot(X,Y)
ax,ay=(a-[cx,cy])*pixel
rr=np.hypot(X-ax,Y-ay); an=np.hypot(ax,ay); U=(X*ax+Y*ay)/an
A=(rr<.25)&(U>=args.ucut)
TRAIN=(U>=args.ucut)|(R<args.core)
BG=(R<1.67)&(rr>.35)&TRAIN
HOLD=(R>=.40)&(R<=1.55)&(U<0)
slice_=np.s_[iy+lo:iy+hi,ix+lo:ix+hi]
def gauss(x,y,cov):
    a,b,d=cov[0,0],cov[0,1],cov[1,1]
    det=max(a*d-b*b,1e-15)
    z=(d*x*x-2*b*x*y+a*y*y)/det
    return np.exp(-.5*z)
def covshape(s,q,p):
    c,h=np.cos(p),np.sin(p)
    return s*s*np.array([[c*c+q*q*h*h,c*h*(1-q*q)],[c*h*(1-q*q), h*h+q*q*c*c]])
def mad(x):
    return 1.4826*np.median(abs(x-np.median(x)))
def kernels(split):
    out=[]
    for b in bands:
        ps=fits.getdata(S/(b+"_psf"+split+".fits")).astype(float)
        pk=np.indices(ps.shape)-(np.array(ps.shape)//2)[:,None,None]
        ps=np.maximum(ps,0)*(np.hypot(*pk)*pixel<=.55)
        out.append(ps/ps.sum())
    return out
def read_data(train_only):
    # Training code receives no unmasked holdout samples.
    result=[]
    for f in paths:
        with fits.open(f,memmap=True) as h:
            a0=np.asarray(h[0].data[slice_],dtype=float)
        if train_only:
            a0=np.where(TRAIN,a0,np.nan)
        result.append(a0)
    return np.array(result)
def block_scores(masks,L=3):
    # Area-average within aligned blocks; masks define trained/evaluated subsets.
    ids=(np.arange(N)[:,None]//L)*((N+L-1)//L)+np.arange(N)[None,:]//L
    k=ids[masks]
    ns=np.bincount(k,minlength=int(ids.max()+1)); n=ns>=4
    return lambda z: np.bincount(k,weights=z[masks],minlength=len(ns))[n]/ns[n]
def fgfit(im,k):
    widths=[.033,.062,.105,.175,.275,.43,.65,.90] if not args.split else [.032,.065,.12,.20,.34,.55,.83]
    valid=BG&np.isfinite(im)
    noise=max(mad((im-np.nanmedian(im))[TRAIN&(R>1.48)&(R<1.79)]),1e-5)
    # Constant sky plus square-root regularization on the central geometry, with nonnegative intrinsic light.
    def components(p):
        q,angle,dx,dy=p
        return np.array([fftconvolve(gauss(X-dx,Y-dy,covshape(s,q,angle)),k,mode="same") for s in widths])
    def prof(p,ix,wgt):
        ts=components(p); t=ts[:,ix].T
        z=im[ix]; wgt=wgt/np.sum(wgt); tbar=wgt@t; zbar=wgt@z; s=np.sqrt(wgt)
        beta=nnls((t-tbar)*s[:,None],(z-zbar)*s,maxiter=200)[0]
        sky=zbar-tbar@beta
        return sky+np.tensordot(beta,ts,axes=1),beta,sky
    p=[.84,0,0,0]
    weights=1/(noise**2+(.035*np.maximum(im[valid]-np.nanmedian(im[valid]),0))**2)
    for rep in range(3):
        def res(p):
            m,*_=prof(p,valid,weights)
            return np.r_[(m[valid]-im[valid])*np.sqrt(weights),p[2:]/.035]
        fit=least_squares(res,p,bounds=([.45,-np.pi,-.055,-.055],[1,np.pi,.055,.055]),loss='soft_l1',f_scale=1.5,max_nfev=40,diff_step=1e-3)
        p=fit.x
        m,be,sky=prof(p,valid,weights)
        if rep<2:
            zz=(m[valid]-im[valid])*np.sqrt(weights)
            weights=weights/(1+(zz/3)**2)
    sb=block_scores(valid&(R>.82)&(R<1.52))(im-m)
    return m,dict(widths_arcsec=widths,q_theta_dx_dy=list(p),coefficients_MJy_sr=list(be),sky=float(sky),
                  train_count=int(valid.sum()),noise_pixel=float(noise),sigma_train_block=float(max(.35*noise,mad(sb))),
                  host_converged=bool(fit.success))
def afit(im,fg,k,noise):
    z=im-fg
    def img(p):
        sig,q,ang=p[:3]; amp=np.exp(p[3])
        return amp*fftconvolve(gauss(X-ax,Y-ay,covshape(sig,q,ang)),k,mode="same")
    # A local nuisance plane is fitted solely in A-facing pixels. It is not a B prediction.
    def loss(p):
        return (img(p)[A]+p[4]+p[5]*(X[A]-ax)+p[6]*(Y[A]-ay)-z[A])/noise
    p=least_squares(loss,[.050,.80,0,np.log(max(noise*3,max(z[A]))),0,0,0],
      bounds=([.012,.20,-np.pi,-15,-4*noise,-30*noise,-30*noise],[.23,1,np.pi,10,4*noise,30*noise,30*noise]),max_nfev=100)
    model=img(p.x)
    return model, covshape(*p.x[:3]),dict(sigma_q_theta=list(p.x[:3]),amplitude=float(np.exp(p.x[3])),a_flux=float(model.sum()),
        nuisance=list(p.x[4:]), objective=float(np.dot(p.fun,p.fun)),a_converged=bool(p.success))
L=LensModel(lens_model_list=["SIE","SHEAR"])
def disk(rng,n,red):
    z=np.sqrt(rng.uniform(size=n))*red;ang=rng.uniform(0,2*np.pi,n)
    return np.stack((z*np.cos(ang),z*np.sin(ang)),axis=1)
def train():
    im=read_data(True); K=kernels(args.split)
    fg=[]; aa=[]; Ca=[]; meta=[]; af=[]
    for j in range(3):
        f,g=fgfit(im[j],K[j]); a0,c,q=afit(im[j],f,K[j],g["noise_pixel"])
        fg.append(f);aa.append(a0);Ca.append(c);meta.append(g);af.append(q)
    fg=np.array(fg); aa=np.array(aa)
    print("trained foreground and A",json.dumps([meta,af]),flush=True)
    n=args.n
    rng=np.random.default_rng(102401)
    params=np.c_[rng.uniform(.2,1.4,n),disk(rng,n,.23),disk(rng,n,.12),disk(rng,n,.075)]
    path=Path(args.label+"-lens.npy")
    out=np.lib.format.open_memmap(path,mode="w+",dtype=np.float32,shape=(n,3,N,N))
    a_chi=[]
    aflux=np.array([q["a_flux"] for q in af])
    bw=block_scores(A)
    da=np.array([bw(im[j]-fg[j]-af[j]["nuisance"][0]-af[j]["nuisance"][1]*(X-ax)-af[j]["nuisance"][2]*(Y-ay)) for j in range(3)])
    A_W=np.array([max(2*g["sigma_train_block"],.05*af[j]["amplitude"]) for j,g in enumerate(meta)])[:,None]
    for i,p in enumerate(params):
        t,e1,e2,g1,g2,dx,dy=p
        kw=[dict(theta_E=t,e1=e1,e2=e2,center_x=dx,center_y=dy),dict(gamma1=g1,gamma2=g2)]
        sx,sy=L.ray_shooting(ax,ay,kw)
        h0,h1,h2,h3=L.hessian(ax,ay,kw)
        J=np.array([[1-h0,-h1],[-h2,1-h3]])
        V=[J@c@J.T+np.eye(2)*.006**2 for c in Ca]
        arcs=np.zeros((3,N,N))
        for bx,by in [(-.25,-.25),(-.25,.25),(.25,-.25),(.25,.25)]:
            xx,yy=L.ray_shooting(X+bx*pixel,Y+by*pixel,kw)
            for j in range(3):arcs[j]+=gauss(xx-sx,yy-sy,V[j])*.25
        ch=0.
        for j in range(3):
            pr=fftconvolve(arcs[j],K[j],mode="same")
            y=bw(pr); amp=max(0,np.dot(y,da[j])/max(np.dot(y,y),1e-12))
            amp=min(amp,max(af[j]["amplitude"]*8,1))
            pr*=amp
            out[i,j]=pr
            ch+=np.sum(((da[j]-y*amp)/A_W[j])**2)
        a_chi.append(ch)
        if (i+1)%280==0:print("predictions saved",i+1,flush=True)
    out.flush()
    sha=hashlib.file_digest(path.open("rb"),"sha256").hexdigest()
    np.savez_compressed(args.label+"-train.npz",fg=fg,A=aa,params=params,train_chi=a_chi,psf=np.array(K),mask_train=TRAIN,mask_A=A,mask_foreground=BG)
    result=dict(label=args.label,ucut=args.ucut,optional_core_arcsec=args.core,pixel_scale_arcsec=pixel,A_xy_arcsec=[ax,ay],A_radius=float(an),n=n,seed=102401,
        model_prediction_SHA256=sha,training_fg=meta,training_a=af,predictive_A_noise_scale=A_W[:,0].tolist(),
        input_science_paths=[p.name for p in paths], input_empirical_psf_split=args.split,center_cut_pixel=[ix,iy],
        full_input_SCI_SHA256=[hashlib.file_digest(p.open("rb"),"sha256").hexdigest() for p in paths])
    Path(args.label+"-train.json").write_text(json.dumps(result,indent=2)+"\n")
    print("frozen before opening B:",sha,flush=True)
def weighted_quantile(value,w,q=(.05,.5,.95)):
    i=np.argsort(value);v=value[i];p=np.cumsum(w[i]);return np.interp(q,p,v).tolist()
def unseal():
    from scipy.stats import t as student_t
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    meta=json.loads(Path(args.label+"-train.json").read_text())
    n=meta["n"]
    op=Path(args.label+"-lens.npy")
    assert hashlib.file_digest(op.open("rb"),"sha256").hexdigest()==meta["model_prediction_SHA256"]
    inp=np.load(args.label+"-train.npz")
    fg,aa,psf=inp["fg"],inp["A"],inp["psf"]
    im=read_data(False); residual=im-fg
    pred=np.load(op,mmap_mode="r")
    bx,by=(np.array(w.world_to_pixel_values(*coord(10642)),dtype=float)-[cx,cy])*pixel
    dB=np.hypot(X-bx,Y-by)
    B=(dB<.27)&HOLD&np.all(np.isfinite(im),axis=0)
    tsize=np.array([block_scores(B)(im[j]).size for j in range(3)])
    blocks=block_scores(B)
    blank_stdev=[]
    # A-facing foreground-only training scatter. Common floor is one percent of A derivative.
    sigma=np.array([max(.004,2.0*g["sigma_train_block"],.018*p["amplitude"]) for g,p in zip(meta["training_fg"],meta["training_a"])])[:,None]
    d=np.array([blocks(y) for y in residual])
    def ll(pred):
        err=(d-pred)/sigma
        return -2.5*np.log1p(err*err/4).sum(axis=(-2,-1))
    ll0=float(ll(np.zeros_like(d)))
    Aflux=np.array([a0[A].sum() for a0 in aa])
    obs_B_over_A=np.array([v[B].sum() for v in residual])/Aflux
    atr=inp["train_chi"]
    lw=-.5*(atr-atr.min())
    lw-=logsumexp(lw)
    wgt=np.exp(lw)
    # For numerical diagnostics retain both A-conditioned and unweighted geometric-prior populations.
    peak=[]; ranges=[]
    log_lens=np.array([ll(np.array([blocks(row) for row in p])) for p in pred])
    H=HOLD&(U<-.13)
    Hu=np.nonzero(H)
    for p in pred:
        cap=np.array([q[B].sum() for q in p])/Aflux
        ranges.append(cap)
        coadd=np.mean(p/np.max(aa,axis=(1,2))[:,None,None],axis=0)
        i=np.argmax(coadd[H]); px,py=X[Hu][i],Y[Hu][i]
        peak.append([px,py,np.hypot(px-bx,py-by),float(coadd[H][i])])
    peak=np.array(peak);ranges=np.array(ranges)
    r=np.random.default_rng(20261203)
    Nproj=3500
    pr_r=np.sqrt(r.uniform(.45**2,1.45**2,Nproj))
    pr_phi=r.uniform(np.pi/2,3*np.pi/2,Nproj)+np.arctan2(ay,ax)
    pr_x,pr_y=pr_r*np.cos(pr_phi),pr_r*np.sin(pr_phi)
    spr=np.exp(r.uniform(np.log(.012),np.log(.16),Nproj))
    qpr=r.uniform(.30,1,Nproj)
    anpr=r.uniform(-np.pi,np.pi,Nproj)
    fluxs=np.exp(r.uniform(np.log(.03),np.log(3),(Nproj,3)))
    tied=np.exp(r.uniform(np.log(.03),np.log(3),Nproj))
    log_projection=[];log_projection_common=[]; log_projection_near=[]
    for i in range(Nproj):
        # Distant sources contribute negligible light to B. Render broad wings inside 0.9 arcsec only.
        if np.hypot(pr_x[i]-bx,pr_y[i]-by)>.90:
            log_projection.append(ll0);log_projection_common.append(ll0);log_projection_near.append(False);continue
        p0=gauss(X-pr_x[i],Y-pr_y[i],covshape(spr[i],qpr[i],anpr[i]))
        m=np.array([blocks(fftconvolve(p0,k,mode="same")) for k in psf])/max(p0.sum(),1e-9)
        log_projection.append(float(ll(m*(Aflux*fluxs[i])[:,None])))
        log_projection_common.append(float(ll(m*(Aflux*tied[i])[:,None])))
        log_projection_near.append(bool(np.hypot(pr_x[i]-bx,pr_y[i]-by)<.10))
    # Descriptive pure projection fit: B center fixed, size and axis optimized in B, amplitudes independent.
    def compact(p):
        s,q,angle=p[:3]; t=gauss(X-bx,Y-by,covshape(s,q,angle)); t=t/t.sum()
        return np.array([fftconvolve(t,k,mode="same") for k in psf])*p[3:,None,None]
    def opb(p):return ((np.array([blocks(k) for k in compact(p)])-d)/sigma).ravel()
    bfit=least_squares(opb,[.055,.74,0,*np.maximum(.005,Aflux*obs_B_over_A)],bounds=([.012,.2,-np.pi,0,0,0],[.30,1,np.pi,30,30,30]),loss="soft_l1",f_scale=1,max_nfev=100)
    mdlB=compact(bfit.x); log_bfit=float(ll(np.array([blocks(p) for p in mdlB])))
    # Local affine foreground mismatch upper diagnostic (annulus around B excludes B core).
    wing=(dB>.37)&(dB<.54)&HOLD
    q0=np.array([np.ones_like(X),X-bx,Y-by])
    ann=[]
    for j in range(3):
        fit=least_squares(lambda z:(z@q0[:,wing]-residual[j,wing])/sigma[j,0],[0,0,0],loss="soft_l1",f_scale=1)
        ann.append((fit.x@q0.reshape(3,-1)).reshape(shape))
    ann=np.array(ann)
    obs_B_over_A_ann=np.array([(v-m)[B].sum() for v,m in zip(residual,ann)])/Aflux
    # Report joint positional and flux sustainment at deliberately permissive measured ranges,
    # and a transparent check that magnification cannot be measured here.
    rho=peak[:,2]
    compat=((ranges >= .50*obs_B_over_A[None,:])&(ranges<=2*obs_B_over_A[None,:])).all(axis=1)
    a_winner=int(np.argmax(wgt)); best_eval=int(np.argmax(log_lens))
    def logmean(q):
        return float(logsumexp(q)-np.log(len(q)))
    rrj={}
    for cut in (.06,.10,.20,.30):
        hit=(rho<=cut)&(peak[:,3]>.03)
        rrj[str(cut)]=dict(prior_n=int(hit.sum()),A_weight=float(wgt[hit].sum()),joint_colour_permissive_n=int((hit&compat).sum()),
           joint_colour_permissive_A_weight=float(wgt[hit&compat].sum()))
    other=(peak[:,3]>.03)
    definite_double=dict(prior_count=int(other.sum()),a_weight=float(wgt[other].sum()),
        B_peak_within_point1_and_flux_count=int((other&(rho<=.10)&compat).sum()),
        B_peak_within_point1_conditional_A_weight=float(wgt[other&(rho<=.10)].sum()/wgt[other].sum()),
        B_pixel_score_contrast_conditional=float(logsumexp(lw[other]+log_lens[other])-logsumexp(lw[other])-ll0))
    mua=[]
    for j in range(0,n,64):
        mua.append(np.einsum("i,ijkl->jkl",wgt[j:j+64],pred[j:j+64]))
    mua=sum(mua)
    # Full [nominal data, held-out score, best A-fit forecast, combined B-fit visualization] persisted.
    np.savez_compressed(args.label+"-evidence.npz",science=im,fg=fg,residual=residual,A_fit=aa,predictive_mean=mua,
        a_winner=np.array(pred[a_winner]),retrospective_b_best=np.array(pred[best_eval]),projection_fit=mdlB,
        B_mask=B,A_mask=A,HOLD_mask=HOLD,fg_local_plane=ann,per_draw_predictive_flux_ratio=ranges,
        per_draw_peak=peak,per_draw_log_lens=log_lens,per_draw_A_weight=wgt,per_draw_projection_loglike=log_projection,
        per_draw_projection_tied_loglike=log_projection_common,X_arcsec=X,Y_arcsec=Y)
    result=dict(label=args.label,after_training_opened_B_id=10642,B_xy_arcsec=[bx,by], B_aperture_count=int(B.sum()),
        B_likelihood_blocks=tsize.tolist(), B_foreground_sigma=sigma[:,0].tolist(),
        observed_B_over_A=obs_B_over_A.tolist(),observed_B_over_A_local_affine=obs_B_over_A_ann.tolist(),
        position_flux_gate=rrj,condition_on_any_detectable_held_half_peak=definite_double, peak_offset_arcsec_weighted_Q05_Q50_Q95=weighted_quantile(rho,wgt),
        predicted_flux_q05_q50_q95=[weighted_quantile(ranges[:,j],wgt) for j in range(3)],
        selected_on_A=dict(index=a_winner,theta_E=float(inp["params"][a_winner,0]),chi_A=float(atr[a_winner]),
            B_over_A=ranges[a_winner].tolist(),peak=peak[a_winner].tolist(),held_score_above_empty=float(log_lens[a_winner]-ll0)),
        selected_after_seeing_B_for_failure_diagnosis_only=dict(index=best_eval,theta_E=float(inp["params"][best_eval,0]),
            B_over_A=ranges[best_eval].tolist(),peak=peak[best_eval].tolist(),held_score_above_empty=float(log_lens[best_eval]-ll0), A_only_weight=float(wgt[best_eval])),
        total_prediction_count=n,A_weight_ESS=float(1/np.dot(wgt,wgt)),constant_host_model_log_score=ll0,
        lens_A_mixture_score_contrast=float(logsumexp(lw+log_lens)-ll0),
        lens_uniform_mixture_score_contrast=logmean(log_lens)-ll0,
        projection_uniform_mixture_score_contrast=logmean(log_projection)-ll0,
        projection_common_color_mixture_score_contrast=logmean(log_projection_common)-ll0,
        projection_positions_near_0p1=int(sum(log_projection_near)),
        projection_fitted_descriptive_score_contrast=log_bfit-ll0,projection_fitted_descriptive_parameters=bfit.x.tolist(),
        projection_fitted_descriptive_B_over_A=[float(k[B].sum()/f) for f,k in zip(Aflux,mdlB)],
        uncertainty_stats_not_discovery_odds=True,
        near_half_contains_B_psfcore_separation=float(np.min(dB[TRAIN])),
        foreground_RMS_on_A_side_training_block_units=sigma[:,0].tolist(),
        min_train_chi=float(atr.min()))
    Path(args.label+"-result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2),flush=True)
    if args.label=="main":
        fig,axs=plt.subplots(3,5,figsize=(10.8,6.6),layout="constrained")
        from matplotlib.patches import Circle
        dx=pixel/2
        extent=(X.min()-dx,X.max()+dx,Y.min()-dx,Y.max()+dx)
        cols=["Observed native","Foreground-subtracted","A-only forecast","A-only residual","Independent B fit"]
        for j in range(3):
            ims=[im[j],residual[j],mua[j],residual[j]-mua[j],mdlB[j]]
            for k,v in enumerate(ims):
                a=axs[j,k]
                scale=np.percentile(np.abs(residual[j][A|B]),95)
                a.imshow(np.clip(np.arcsinh(v/(scale*.15)),-2.8,2.8),vmin=-.65,vmax=2.8,extent=extent,origin="lower",cmap="magma")
                a.add_patch(Circle((bx,by),.27,fill=False,edgecolor="#5bd5ef",linewidth=.7))
                if k in (0,1,2,3):
                    a.add_patch(Circle((ax,ay),.25,fill=False,edgecolor="#92e3a9",linewidth=.65))
                a.set(xlim=(-1.38,1.38),ylim=(-1.38,1.38),xticks=[],yticks=[])
                if k==0:a.set_ylabel(bands[j])
                if j==0:a.set_title(cols[k],fontsize=9)
        fig.suptitle("BEACON 0015−3034 / 10240  •  A-only forecast, no lens confirmed",fontsize=12)
        fig.savefig("a-only-forecast-display.jpg",dpi=135)

if __name__=='__main__':
    (train if args.phase=='train' else unseal)()
