import numpy as np
def keys(ob,coords,frames,prefix):
 ob.shape_key_clear();ob.shape_key_add(name='Basis')
 for i,q in enumerate(coords):
  assert np.asarray(q).shape==(len(ob.data.vertices),3),('Native key buffer must match raw control cage',ob.name,np.asarray(q).shape,len(ob.data.vertices))
  k=ob.shape_key_add(name=prefix+str(i));k.data.foreach_set('co',np.array(q,np.float32).ravel())
  for j,f in enumerate(frames):k.value=float(i==j);k.keyframe_insert('value',frame=f)
  k.value=0
 for fc in ob.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def helmet_similarity(original,current):
 a=np.array([list(v.co) for v in original.data.vertices]);b=np.array([list(v.co) for v in current.data.vertices]);assert a.shape==b.shape
 x=np.c_[a,np.ones(len(a))];fit=np.linalg.lstsq(x,b,rcond=None)[0];M=np.eye(4);M[:3,:]=fit.T
 error=float(np.max(np.abs(x@fit-b)));size=float(np.linalg.det(M[:3,:3])**(1/3));assert error<2e-6 and .84<size<.86,(error,size)
 assert np.max(np.abs(M[:3,:3].T@M[:3,:3]-np.eye(3)*size**2))<2e-6,'Helmet is not a similarity transform'
 return M,{'maximum_correspondence_error_m':error,'uniform_scale':size,'matched_original_vertices':len(a)}
