"""One connected displayed garment; keep frozen fall and lower cloth motion.

An artist-fitted seam replay, not a fresh physically coupled cloth solve.
The original source meshes and all original actions remain in the scene.
"""
import bpy,sys,numpy as np, json,hashlib
from pathlib import Path
from collections import Counter
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
assert not (OUT/'manifest.json').exists(),'Never overwrite a candidate'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0)
wrap=bpy.data.objects[WRAP];cape=bpy.data.objects[CAPE]
def action_signature():
 return hashlib.sha256(json.dumps(sorted([(a.name,[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions]),sort_keys=True).encode()).hexdigest()
before=action_signature();actions=set(bpy.data.actions)
v0=np.load(BASE/'r1/wrap_baseline.npz')['positions'];v1=np.load(BASE/'r1/cape_baseline.npz')['positions'].reshape(163,19,41,3)
hem=[693,692,691,690,689,688,687,686,637,588,539,490,441,392,343,294,245,196,147,98,49,0,1470,735,784,833,882,931,980,1029,1078,1127,1176,1225]
def parameter(v):
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))];assert d[-1]>0;return d/d[-1]
ta=parameter(v0[0,hem]);tb=parameter(v1[0,0]);idx=np.searchsorted(tb,ta,side='right').clip(1,40);t=(ta-tb[idx-1])/(tb[idx]-tb[idx-1])
resampled=v1[:,:,idx-1]*(1-t)[None,None,:,None]+v1[:,:,idx]*t[None,None,:,None]
delta=v0[:,hem]-resampled[:,0]
# Transition over six original cape rows, about20cm of upper back fabric.
weights=np.maximum(0,1-np.arange(19)/6);weights=weights*weights*(3-2*weights)
fitted=resampled+delta[:,None]*weights[None,:,None,None]
fitted[:,0]=v0[:,hem]
nc=len(v0[0]);width=len(hem)
rowids=[hem]+[list(range(nc+(row-1)*width,nc+row*width)) for row in range(1,19)]
faces=[list(p.vertices) for p in wrap.data.polygons];original_faces=len(faces)
# Determine winding from actual source wrap boundary rather than camera names.
directed={(a,b) for p in wrap.data.polygons for a,b in zip(p.vertices,list(p.vertices)[1:]+list(p.vertices)[:1])}
assert all((a,b) in directed or (b,a) in directed for a,b in zip(hem,hem[1:]))
same=(hem[0],hem[1]) in directed
for r in range(18):
 for j in range(width-1):
  face=[rowids[r][j],rowids[r+1][j],rowids[r+1][j+1],rowids[r][j+1]]
  if not same:face=face[::-1]
  faces.append(face)
samples=np.concatenate([v0,fitted[:,1:].reshape(163,-1,3)],axis=1)
mesh=bpy.data.meshes.new('Continuous shoulder wrap and back cape');mesh.from_pydata(samples[0].tolist(),[],faces);mesh.update()
slots=list(wrap.data.materials)+list(cape.data.materials)
for m in slots:mesh.materials.append(m)
uv=mesh.uv_layers.new(name='UVMap');origuv=wrap.data.uv_layers.active
for p in mesh.polygons:
 if p.index<original_faces:
  old=wrap.data.polygons[p.index];p.material_index=old.material_index;p.use_smooth=old.use_smooth
  for li,oi in zip(p.loop_indices,old.loop_indices):uv.data[li].uv=origuv.data[oi].uv if origuv else (0,0)
 else:
  p.material_index=len(wrap.data.materials);p.use_smooth=True
  for li,i in zip(p.loop_indices,p.vertices):
   if i<nc:r=0;j=hem.index(i)
   else:r=1+(i-nc)//width;j=(i-nc)%width
   uv.data[li].uv=(float(ta[j]),1-r/18)
obj=bpy.data.objects.new('Joined melee cloak | Continuous wrap and cape',mesh);sc.collection.objects.link(obj);obj.parent=turn;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_world=Matrix.Identity(4)
obj.shape_key_add(name='Basis')
for f,points in enumerate(samples):
 k=obj.shape_key_add(name=f'Joined fitted cloth {f:03}');k.data.foreach_set('co',points.ravel())
 for frame,value in ((f-1,0),(f,1),(f+1,0)):k.value=value;k.keyframe_insert('value',frame=frame)
for fc in obj.data.shape_keys.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=obj.modifiers.new('Continuous wool thickness','SOLIDIFY');src=next(m for m in wrap.modifiers if m.type=='SOLIDIFY')
for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(solid,a,getattr(src,a))
wrap.hide_render=True;cape.hide_render=True
obj['motion_method']='Original native cloth replay with fitted upper-cape seam transition; continuous shared topology. No new cloth physics solve.'
newactions=set(bpy.data.actions)-actions
for a in newactions:a.name='MELEE CLOAK JOIN '+a.name
# Compare original action channels verbatim, excluding only the newly added garment action.
rows=[]
for a in actions:rows.append((a.name,[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]))
after=hashlib.sha256(json.dumps(sorted(rows),sort_keys=True).encode()).hexdigest();assert before==after
np.savez_compressed(OUT/'joined_samples.npz',positions=samples,faces=np.array(faces,dtype=object),seam=np.array(hem),cape_source_interpolation_indices=idx,cape_source_interpolation_weights=t,fit_weights=weights)
sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/f'Varangian_Sword_Melee_Joined_Cloak_{REV.upper()}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
record('manifest.json',{'source':str(SOURCE),'source_sha256':SOURCE_SHA,'candidate':candidate.name,'candidate_sha256':sha(candidate),'frames':[0,162],'fps':30,'state':'PROPOSED','author_review':'pending','cloth_method':obj['motion_method'],'garment':obj.name,'seam':hem,'original_wrap_vertices':nc,'new_cape_vertices':18*width,'seam_shared_edges':width-1,'maximum_seam_displacement_m':float(np.linalg.norm(delta,axis=2).max()),'fitted_upper_rows':6,'unchanged_original_action_fingerprint':before,'joined_samples_sha256':sha(OUT/'joined_samples.npz'),'protected':'Original body, gear, materials, fingers, fall/shield/release/blood action curves unchanged; original failed cloth meshes retained hidden','game_installed':False})
print('JOINED_CLOAK',sha(candidate),flush=True)
