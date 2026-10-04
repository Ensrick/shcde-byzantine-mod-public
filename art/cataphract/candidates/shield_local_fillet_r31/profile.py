"""R29 outline outside a compact, tangent corner fillet."""
import json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/shield_local_fillet_r31'
outline=json.loads((OUT/'outline_probe.json').read_text())
profile=np.array(outline['right_z_halfwidth'])
anchor=np.array([.4332,-.0063,.2927]);scale=.90
join,width=outline['widest'];low=min(z for x,z in outline['hull_xz'])
half_band=.04;lower=join-half_band;upper=join+half_band
def source_width(z):
 i=max(0,min(len(profile)-2,int(np.searchsorted(profile[:,0],z,side='right')-1)))
 a,b=profile[i:i+2];m=(b[1]-a[1])/(b[0]-a[0])
 return float(a[1]+m*(z-a[0])),float(m)
slope=width/(join-low);upper_slope=source_width(upper)[1]
def target(z):
 if z<=lower:return slope*(z-low),slope
 if z>=upper:return source_width(z)
 # The two source segments meet at join. A quadratic fillet cuts that
 # corner, with position AND tangent equal to each original segment at ends.
 d=z-lower;delta=slope-upper_slope
 return width+slope*(z-join)-delta*d*d/(4*half_band),slope-delta*d/(2*half_band)
def transform(p):
 p=np.array(p);q=anchor+(p-anchor)*[scale,1,scale];g=1.;dg=0.
 if p[2]<upper:
  z=max(low,p[2]);w,dw=source_width(z);t,dt=target(z)
  if w<=1e-10:g=dt/dw;dg=0.
  else:g=t/w;dg=(dt*w-t*dw)/(w*w) if p[2]>=low else 0.
 q[0]=anchor[0]+(q[0]-anchor[0])*g
 j=np.array([[scale*g,0,scale*(p[0]-anchor[0])*dg],[0,1,0],[0,0,scale]])
 return q,j
