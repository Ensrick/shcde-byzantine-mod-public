"""Monotone full-action clocks: pose path stays in the protected source."""
import bisect

TABLES={
 'downward':dict(frames=60,old_frames=72,nodes=[(0,0),(28,28),(34,34),(46,52),(60,72)],slopes=[1,1,1.2,60/41,1]),
 'upward':dict(frames=40,old_frames=52,nodes=[(0,0),(16,24),(24,37),(40,52)],slopes=[1.2,39/25,195/164,1.2])
}

def clock(stroke,f):
    t=TABLES[stroke];nodes=t['nodes'];slopes=t['slopes']
    if f<=0:return 0.
    if f>=t['frames']:return float(t['old_frames'])
    i=bisect.bisect_right([v[0] for v in nodes],f)-1
    a,y0=nodes[i];b,y1=nodes[i+1];d=b-a;u=(f-a)/d
    return (2*u**3-3*u*u+1)*y0+(u**3-2*u*u+u)*d*slopes[i]+(-2*u**3+3*u*u)*y1+(u**3-u*u)*d*slopes[i+1]

def validate():
    for stroke,t in TABLES.items():
        values=[clock(stroke,i/100) for i in range(t['frames']*100+1)]
        assert values[0]==0 and values[-1]==t['old_frames']
        assert all(b>a for a,b in zip(values,values[1:])),stroke
        for n in t['nodes']:assert abs(clock(stroke,n[0])-n[1])<1e-9
        assert t['slopes'][0]==t['slopes'][-1]
    assert all(abs(clock('downward',i/10)-i/10)<1e-9 for i in range(281))

validate()
