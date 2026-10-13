"""Generic oriented native fabric proof; triangles and fixed0-to2 quads only."""
import hashlib
import numpy as np

def require(value,message):
    if not value:raise RuntimeError(message)

def canonical_oriented_triangles(triangles):
    value=np.asarray(triangles)
    require(value.ndim==2 and value.shape[1]==3 and len(value)>0
            and np.issubdtype(value.dtype,np.integer) and value.min()>=0,'Invalid actual triangle connectivity')
    require(np.all(np.diff(np.sort(value,axis=1),axis=1)>0),'Repeated triangle vertex')
    value=value.astype(np.int64);starts=np.argmin(value,axis=1)
    value=np.take_along_axis(value,(starts[:,None]+np.arange(3))%3,axis=1)
    return np.ascontiguousarray(value[np.lexsort((value[:,2],value[:,1],value[:,0]))],dtype=np.int64)

def fixed_triangles_from_faces(faces):
    faces=np.asarray(faces)
    require(faces.ndim==2 and faces.shape[1] in (3,4) and len(faces)>0
            and np.issubdtype(faces.dtype,np.integer) and faces.min()>=0
            and np.all(np.diff(np.sort(faces,axis=1),axis=1)>0),'Invalid native fabric faces')
    if faces.shape[1]==3:return faces.astype(np.int64)
    return np.stack([faces[:,[0,1,2]],faces[:,[0,2,3]]],axis=1).reshape(-1,3).astype(np.int64)

def require_fixed_connectivity(triangles,faces,label='native fabric'):
    expected=canonical_oriented_triangles(fixed_triangles_from_faces(faces))
    actual=canonical_oriented_triangles(triangles)
    require(np.array_equal(actual,expected),label+': actual oriented connectivity differs from prescribed faces')
    return {'status':'EXACT ORIENTED PRESCRIBED FABRIC','triangles':len(actual),
            'triangle_connectivity_sha256':hashlib.sha256(actual.tobytes()).hexdigest(),
            'policy':'Cyclic corner start and triangle-list order ignored; IDs/multiplicity/winding/diagonal exact. Digest uses bare canonical int64 bytes, matching native builder.'}
