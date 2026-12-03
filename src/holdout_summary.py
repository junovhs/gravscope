"""Summarize same-mask B/C aperture and local peak diagnostics."""
import json,argparse
from pathlib import Path
import numpy as np

def summarize(jpath):
    d=json.loads(jpath.read_text())
    with np.load(jpath.with_suffix('.npz')) as p:
        x,y=p['X'],p['Y']; observed=p['data']-p['foreground']
        out={}
        for mid,model in d['models'].items():
            m={'training_SSE':model['training_SSE'],'runs':len(model['runs']),
               'best_converged':bool(min(model['runs'],key=lambda z:z['loss'])['success'])}
            for label,point in zip('BC',d['points_model_arcsec'][1:]):
                mask=np.hypot(x-point[0],y-point[1])<.48
                q=p[mid][1]
                indexes=lambda v:np.unravel_index(np.argmax(np.where(mask,v,-np.inf)),x.shape)
                delta=[]
                for a,b in zip(observed,q):
                    o,mx=indexes(a),indexes(b)
                    delta.append(float(np.hypot(x[o]-x[mx],y[o]-y[mx])))
                s=model['regions'][label]
                m[label]={'flux_fraction':(np.array(s['flux_model_sigma'])/s['flux_data_sigma']).tolist(),
                          'model_to_image_peak_arcsec':delta,'rmse':s['rmse']}
            out[mid]=m
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('fit',type=Path,nargs='+');o=a.parse_args()
    print(json.dumps({str(p):summarize(p) for p in o.fit},indent=2))
