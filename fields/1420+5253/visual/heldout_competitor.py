"""Ordinary-neighbor F356W predictions using resolved F277W B shape; no F356W B-core pixels train either route."""
from shape_11597 import *
H=14; Y,X=np.mgrid[-H:H+1,-H:H+1]
def train(Z,band,split):
    q=data(Z,band,H);w=q['w'];good=q['use'];G=(q['G']*w[...,None])[good]; y=(q['d']*w)[good]
    P=fits.getdata(Path('psf')/f'{band}_psf{split}.fits').astype(float)
    def calc(p,ret=False):
        im=render(p[:2],q['origin'],shape(p),P,H); G1=np.column_stack([im[good]*w[good],G])
        fit=np.linalg.lstsq(G1,y,rcond=None)[0]
        return (fit,q) if ret else y-G1@fit
    p=least_squares(calc,[0,0,np.log(2),np.log(1.6),0],bounds=([-2.5,-2.5,np.log(.42),np.log(.42),-7],[2.5,2.5,np.log(8),np.log(8),7]),
                    max_nfev=100,x_scale='jac')
    coef,_=calc(p.x,True)
    return p.x,float(coef[0]),q
summary={};arrays={}
for split in ('','_split0','_split1'):
    A0,af0,_=train(a,'F277W',split);B0,bf0,B0_data=train(b,'F277W',split)
    A,af,AD=train(a,'F356W',split); BD=data(b,'F356W',H);P=fits.getdata(Path('psf')/f'F356W_psf{split}.fits').astype(float)
    ratio=bf0/af0
    shifts=BD['origin']; G=BD['G'];w=BD['w'];r=np.hypot(X-shifts[0],Y-shifts[1]);core=BD['use']&(r<=6);out=BD['use']&(r>=8)&(r<=18)
    g=(G*w[...,None])[out]
    obs=BD['d']; tests={}
    for k,m in [('background',None),('ordinary_neighbor',None)]+sel:
        if k=='ordinary_neighbor':
            T={0:np.eye(2),1: np.linalg.solve(BD['T'],B0_data['T'])}[1]
            source=bf0/af0*af*render(T@B0[:2],shifts,T@shape(B0)@T.T,P,H)
        elif m is None:source=np.zeros_like(obs)
        else:
            ja,jb=J(m);M=np.linalg.solve(jb@BD['T'],ja@AD['T'])
            source=af*abs(np.linalg.det(M))*render(M@A[:2],shifts,M@shape(A)@M.T,P,H)
        fit=np.linalg.lstsq(g,((obs-source)*w)[out],rcond=None)[0]; bg=G@fit; delta=obs-source-bg
        tests[str(k)]={'weighted_loss':float(np.sum((delta[core]*w[core])**2)),'inner_pixels':int(core.sum()),'source_flux_inner':float(source[core].sum()),'observed_inner_after_outer_bg':float((obs-bg)[core].sum())}
        arrays[(split or 'full')+'_'+str(k)]=np.stack([obs,bg,source,delta,core.astype(float),out.astype(float)])
    summary[split or 'full']={'F277W_empirical_ratio':ratio,'train_B_offsets':B0[:2].tolist(),'train_B_covariance':shape(B0).tolist(),'tests':tests}
Path('heldout-competitor.json').write_text(json.dumps(summary,indent=2)+'\n')
np.savez_compressed('heldout-competitor-residuals.npz',**arrays)
for k,x in summary.items():print(k,round(x['F277W_empirical_ratio'],3),[(n,round(t['weighted_loss'],1)) for n,t in x['tests'].items()])
