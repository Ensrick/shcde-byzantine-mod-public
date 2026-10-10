"""Same accepted R46 parameter path; gentler cubic easing at faster cadence."""
import math,json,bisect
from pathlib import Path
K=json.loads((Path(__file__).resolve().parent.parent/'dig_body_stroke_r46/knots.json').read_bytes())
DURATION=3.2;SOURCE_DURATION=4.8
def quint(u):return u*u*u*(10+u*(-15+6*u))
def cubic(u):return u*u*(3-2*u)
def inverse_quint(v):
 if v<=0:return 0.
 if v>=1:return 1.
 lo,hi=0.,1.
 for _ in range(35):
  mid=(lo+hi)/2
  if quint(mid)<v:lo=mid
  else:hi=mid
 return (lo+hi)/2
def source_time(t):
 # Every accepted phase pose is retained. Cubic travel reaches/leaves phase
 # boundaries more promptly than the original quintic, with zero endpoint speed.
 if t<=0:return 0.
 if t>=DURATION:return SOURCE_DURATION
 s=t*SOURCE_DURATION/DURATION;i=min(5,int((s+1e-9)/.8));v=(s-i*.8)/.8
 return i*.8+.8*inverse_quint(cubic(max(0,min(1,v))))
def params_at_source(t):
 for a,b in zip(K,K[1:]):
  if t<=b[0]+1e-9:
   u=quint(max(0,min(1,(t-a[0])/(b[0]-a[0]))));return [a[k]+(b[k]-a[k])*u for k in range(1,len(a))]
 return K[-1][1:]
