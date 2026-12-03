#!/usr/bin/env python3
"""Make a compact SVG view of the measured, native two-band coverage classes."""
from pathlib import Path
import numpy as np

p=np.load("common-coverage.npz")
stride=7
a,b=p["field_a"][::stride,::stride],p["field_b"][::stride,::stride]
y,x=np.where(a|b)
lo_x,hi_x=max(0,x.min()-3),x.max()+4
lo_y,hi_y=max(0,y.min()-3),y.max()+4
a,b=a[lo_y:hi_y,lo_x:hi_x],b[lo_y:hi_y,lo_x:hi_x]
h,w=a.shape
scale=min(500/w,335/h)
colors=["#137d87","#7351a3","#eba44c"]
labels=["1329+4707 only","1329+4709 only","Both pointings"]
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 455" role="img" aria-labelledby="title desc">',
'<title id="title">Measured BEACON two-band overlap</title>',
'<desc id="desc">Native F150W and F356W valid RMS pixels. The shared area is 3.35 square arcminutes.</desc>',
'<rect x="0" y="0" width="640" height="455" rx="18" fill="#101b2b"/>',
'<text x="34" y="36" fill="#f6f8fb" font-family="system-ui,sans-serif" font-size="20" font-weight="700">Two-band Webb coverage</text>',
'<text x="34" y="61" fill="#bacadd" font-family="system-ui,sans-serif" font-size="14">Area from actual RMS pixels, not catalog outlines</text>',
f'<g transform="translate({(640-w*scale)/2:.2f},79) scale({scale:.6f})">']
for mask,color in zip((a&~b,b&~a,a&b),colors):
 chunks=[]
 for iy,row in enumerate(mask[::-1]):
  points=np.flatnonzero(np.diff(np.r_[False,row,False]))
  for l,r in zip(points[::2],points[1::2]):
   chunks.append(f"M{l},{iy}h{r-l}v1h-{r-l}z")
 out.append(f'<path fill="{color}" d="{"".join(chunks)}"/>')
out.extend(["</g>",'<path d="M552 112V86m0 0-4 7m4-7 4 7M552 112h-26m0 0 7-4m-7 4 7 4" stroke="#acc4d9" stroke-width="1.3" fill="none"/>',
'<text x="547" y="81" fill="#acc4d9" font-family="system-ui" font-size="12">N</text>',
'<text x="513" y="117" fill="#acc4d9" font-family="system-ui" font-size="12">E</text>'])
for i,(c,label) in enumerate(zip(colors,labels)):
 xx=34+198*i
 out.append(f'<rect x="{xx}" y="425" width="13" height="13" rx="2" fill="{c}"/><text x="{xx+21}" y="436" fill="#f6f8fb" font-family="system-ui,sans-serif" font-size="13">{label}</text>')
out.append("</svg>")
Path("coverage.svg").write_text("\n".join(out)+"\n")
