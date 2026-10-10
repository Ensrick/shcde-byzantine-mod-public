"""Persistent back-left shoulder surface socket on actual captured body geometry."""
import numpy as np
from mathutils import Vector
def identify(points,triangles):
    target=np.array([.23,-.08,2.13]);best=[]
    for ids in triangles:
        tri=points[ids];center=tri.mean(0);normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);length=np.linalg.norm(normal)
        if length<1e-8:continue
        normal/=length
        if normal[1]<0:normal=-normal
        if .13<center[0]<.34 and 2.02<center[2]<2.22 and normal[1]>.35:
            best.append((float(np.linalg.norm(center-target)),ids,center,normal))
    assert best,'No nonempty back-left shoulder surface selection'
    distance,ids,center,normal=min(best,key=lambda p:p[0])
    return {'indices':[int(v) for v in ids],'weights':[1/3]*3,'reference_point':center.tolist(),'reference_normal':normal.tolist(),'offset_m':.065,'nonempty_faces':len(best),'region':'Body back-left padded shoulder, selected in reference world geometry; persistent triangle, not a static bone or global chest point.'}
def sample(points,definition):
    tri=points[definition['indices']];surface=tri.mean(0);normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
    # Preserve the winding sign determined in the reference surface.
    if definition['reverse_winding']:normal=-normal
    return surface+normal*definition['offset_m'],surface,normal
