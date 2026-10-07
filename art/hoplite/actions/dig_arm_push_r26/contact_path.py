"""Explicit axial contact travel, preserving source palm rotation and finger pose."""
import math

def scalar_at(knots,t,name):
    if not all(name in k for k in knots):return 0.0
    i=next((i for i in range(len(knots)-1) if t<=knots[i+1]['t']),len(knots)-2)
    a,b=knots[i:i+2];dt=b['t']-a['t'];u=max(0.0,min(1.0,(t-a['t'])/dt))
    vals=[float(k[name]) for k in knots]
    slopes=[(vals[q+1]-vals[q])/(knots[q+1]['t']-knots[q]['t']) for q in range(len(knots)-1)]
    def tangent(q):
        if q==0 or q==len(knots)-1:return 0.0
        l,r=slopes[q-1:q+1]
        return 0.0 if l*r<=0 else 2*l*r/(l+r)
    m0,m1=tangent(i),tangent(i+1)
    result=(2*u**3-3*u*u+1)*vals[i]+(u**3-2*u*u+u)*dt*m0+(-2*u**3+3*u*u)*vals[i+1]+(u**3-u*u)*dt*m1
    if not math.isfinite(result):raise ValueError('Nonfinite contact travel')
    return result

def contact_matrix(source,side,slide_l):
    result=source.copy()
    if side=='l':
        point=result.translation.copy();point.z-=slide_l;result.translation=point
    return result
