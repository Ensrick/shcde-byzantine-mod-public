"""Smooth coherent whole-action speed-up, retaining exact complete endpoints."""
import bisect, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
# Source frames and desired seconds: anticipation, accelerating delivery,
# compressed follow-through settle, full passing-step recovery.
ANCHORS=((1,0),(13,.30),(19,.42),(31,.74),(43,.88),(55,1.30),(67,1.60))

def knots():
    # Shape-preserving cubic Hermite target-time -> source-time mapping.
    # Weighted harmonic derivatives avoid overshoot and internal speed jumps.
    x=[1+30*t for _,t in ANCHORS];y=[f for f,_ in ANCHORS]
    h=[b-a for a,b in zip(x,x[1:])];delta=[(b-a)/v for a,b,v in zip(y,y[1:],h)]
    d=[delta[0]]
    for i in range(1,len(x)-1):
        a=2*h[i]+h[i-1];b=h[i]+2*h[i-1]
        d.append((a+b)/(a/delta[i-1]+b/delta[i]))
    d.append(delta[-1])
    def source(t):
        i=min(bisect.bisect_right(x,t)-1,len(x)-2);u=(t-x[i])/h[i]
        return ((2*u**3-3*u*u+1)*y[i]+(u**3-2*u*u+u)*h[i]*d[i]
                +(-2*u**3+3*u*u)*y[i+1]+(u**3-u*u)*h[i]*d[i+1])
    values=sorted(set([1+i/16 for i in range(48*16+1)]+x))
    rows=[[source(t),t] for t in values];rows[0]=[1,1];rows[-1]=[67,49]
    assert all(b[0]>a[0] and b[1]>a[1] for a,b in zip(rows,rows[1:]))
    return rows

if __name__=='__main__':
    (HERE/'knots.json').write_text(json.dumps(knots(),indent=1)+'\n')
