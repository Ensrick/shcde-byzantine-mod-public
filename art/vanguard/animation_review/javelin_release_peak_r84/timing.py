"""R84 complete timing map. Distinguish throw acceleration from arm lowering."""
import bisect
FRAMES=(1,121)
RELEASE=58
LOWERING_END=98
RENDER_FRAMES=sorted(set(range(1,121,2))|set(range(38,75)))
def inverse_arc(table,fraction):
 d=table[-1][1]*max(0,min(1,fraction));lengths=[r[1] for r in table]
 i=max(1,min(len(table)-1,bisect.bisect_left(lengths,d)));a,b=table[i-1],table[i]
 return a[0]+(b[0]-a[0])*(d-a[1])/(b[1]-a[1])
def mapped(t,m):
 if t<=22:return 1+(t-1)*17/21
 if t<=38:return 18+(t-22)*20/16
 if t<=58:
  u=(t-38)/20;return inverse_arc(m['throw_arc'],.1*u+.9*u**3)
 if t<=98:
  u=(t-58)/40;return inverse_arc(m['lowering_arc'],1.3*u-.3*u*u)
 return 75+(t-98)*22/23
