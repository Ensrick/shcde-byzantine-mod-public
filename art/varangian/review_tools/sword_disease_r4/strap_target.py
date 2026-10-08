"""Declared bounded loose-strap slide, identical authoring/check contract."""
from mathutils import Vector
def local_anchor(st,t):
    a=Vector(st['forearm_anchor_local']);b=Vector(st.get('forearm_anchor_settle_local',a))
    assert (b-a).length<=.09,'Strap slide exceeds declared9cm bound'
    u=max(0,min(1,(t-2)/18));return a.lerp(b,u*u*(3-2*u))
