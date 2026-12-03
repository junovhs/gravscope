"""Train the source template on A only; compare fixed B forecasts to an outer-only background."""
from shape_11597 import *
H=14
Y,X=np.mgrid[-H:H+1,-H:H+1]
out={};arrays={}
for band in ('F150W','F277W','F356W'):
 for split in ('','_split0','_split1'):
    P=fits.getdata(Path('psf')/f'{band}_psf{split}.fits').astype(float)
    A,B=[data(x,band,H) for x in (a,b)]
    WA=A['w'][A['use']]
    ya=(A['d']*A['w'])[A['use']]
    gx=A['G'][A['use']]*WA[:,None]
    def res(v,ret=False):
        m=render(v[:2],A['origin'],shape(v),P,H)
        mat=np.column_stack([m[A['use']]*WA,gx])
        fit=np.linalg.lstsq(mat,ya,rcond=None)[0]
        if ret:return fit,m
        return ya-mat@fit
    opt=least_squares(res,[0,0,np.log(2),np.log(1.6),0],
           bounds=([-2.5,-2.5,np.log(.42),np.log(.42),-7],[2.5,2.5,np.log(8),np.log(8),7]),
           max_nfev=100,x_scale='jac')
    Acoef,Am=res(opt.x,True)
    apo=np.hypot(X-B['origin'][0],Y-B['origin'][1]);sel_outer=B['use']&(apo>=8)&(apo<=18);sel_inner=B['use']&(apo<=6)
    wb=B['w'];d=B['d']; g=B['G']
    gx=(g*wb[...,None])[sel_outer]
    outk=band+(split or '_full')
    out[outk]={'A_flux':float(Acoef[0]),'A_fit':opt.x.tolist(),'A_converged':bool(opt.success),'B_inner_pixels':int(sel_inner.sum()),'B_outer_training_pixels':int(sel_outer.sum()),'test':[]}
    for n,m in [(-1,None)]+sel:
        if m is None:mB=np.zeros_like(d);rho=0
        else:
            ja,jb=J(m);M=np.linalg.solve(jb@B['T'],ja@A['T']);rho=abs(np.linalg.det(M))
            mB=Acoef[0]*rho*render(M@opt.x[:2],B['origin'],M@shape(opt.x)@M.T,P,H)
        coef=np.linalg.lstsq(gx,((d-mB)*wb)[sel_outer],rcond=None)[0]
        bg=g@coef; err=d-bg-mB
        q=dict(model=n,ratio=float(rho),weighted_inner_loss=float(np.sum((err*wb)[sel_inner]**2)),
               unweighted_inner_rms=float(np.sqrt(np.mean(err[sel_inner]**2))),
               observed_inner_flux=float(np.sum((d-bg)[sel_inner])),predicted_inner_flux=float(np.sum(mB[sel_inner])))
        arrays[outk+f'_{n}']=np.stack([d,bg,mB,err,sel_inner.astype(float),sel_outer.astype(float)])
        out[outk]['test'].append(q)
    arrays[outk+'_A']=np.stack([A['d'],A['G']@Acoef[1:],Acoef[0]*Am,A['d']-A['G']@Acoef[1:]-Acoef[0]*Am])
    print(outk,[(x['model'],round(x['weighted_inner_loss'],1),round(x['observed_inner_flux'],1),round(x['predicted_inner_flux'],1)) for x in out[outk]['test']],flush=True)
Path('heldout-B-result.json').write_text(json.dumps(out,indent=2)+'\n')
np.savez_compressed('heldout-B-residuals.npz',**arrays)
