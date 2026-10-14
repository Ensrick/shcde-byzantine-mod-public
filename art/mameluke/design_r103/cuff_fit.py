"""Bounded radial lamellar-cuff fit around the unchanged original glove."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
from fit_cuff import skin_world_matrix
sys.path.insert(0,str(H.parent/'design_r101'));from glove_profile import section,hull
from fit_opening import ray_radius
CUFF='Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
RIGHT_GROUPS={'lowerarm_r','CAT_R1_ARM_R_Twist'}
S=json.loads((H.parent/'design_r102/scene_receipt.json').read_text(encoding='utf-8'))
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r103')

def open_source():
 assert c.a.g.sha(S['scene'])==S['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)

def mesh(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:
  v=np.array([list(e.matrix_world@q.co) for q in me.vertices]);me.calc_loop_triangles()
  tri=np.array([list(q.vertices) for q in me.loop_triangles],np.int32)
  return v,tri
 finally:e.to_mesh_clear()

def local(ob):
 v,tri=mesh(ob);t,r=c.inside(v)
 good=(t>-.11)&(t<.18)&(r<.095)
 tri=tri[np.all(good[tri],axis=1)];assert len(tri)>20
 return v,tri

def contacts():
 v,t=local(bpy.data.objects[CUFF]);q,u=local(bpy.data.objects[c.common.HAND])
 overlaps=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
 station,_=c.inside(v);near=[p for p in overlaps if float(station[t[p[0]]].mean())>=0]
 return {'frame':float(bpy.context.scene.frame_current+bpy.context.scene.frame_subframe),'cuff_triangles':len(t),'hand_wrist_triangles':len(u),'crossings':c.common.crossing_pairs(v,t,q,u,overlaps),'distal_cuff_crossings':c.common.crossing_pairs(v,t,q,u,near),'distal_scope':'Original actual cuff triangles with axial centroid at/after wrist; broad wrist scope remains -.11 to+.18m.'}

def apply(expansion=.004,extension=0,mode='profile'):
 # No axial shortening, hand-mask edit or forced planar opening. Keep the
 # native irregular plated lip and its topology. Move its local cross-section
 # outward, fading to exactly zero at the protected proximal bracer.
 data=json.loads((H/'intake.json').read_text());z=np.load(H/'inventory.npz')
 ob=bpy.data.objects[CUFF];orig=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 v,tri=local(bpy.data.objects[c.common.HAND]);w,d=c.axis();b=np.array(data['basis'])
 points=section(v,tri,w,d,.020);assert len(points)>15
 profile=hull(((points-w)@b)[:,1:]);center=(profile.min(0)+profile.max(0))/2
 names={g.index:g.name for g in ob.vertex_groups};world=z['bracer_world'];raw=z['bracer_raw']
 t,rad=c.inside(world);selected={int(raw[i]):int(i) for i in np.unique(z['bracer_tri']) if -.090<t[i]<.055 and rad[i]<.095 and c.common.weights(ob.data.vertices[int(raw[i])],names,RIGHT_GROUPS)>.8}
 assert len(selected)==544,'Exact actual right cuff required; donor twist control is dominant'
 rig=next(m for m in ob.modifiers if m.type=='ARMATURE').object
 assert all(n in rig.data.bones and rig.data.bones[n].use_deform for n in RIGHT_GROUPS)
 moved=[];reconstruction=0
 localtri=z['bracer_tri'];valid=(t>-.12)&(t<.10)&(rad<.10);localtri=localtri[np.all(valid[localtri],axis=1)]
 def segments(station):
  values=(world-w)@d;out=[]
  for face in localtri:
   values0=values[face]-station
   if values0.min()>0 or values0.max()<0:continue
   ends=[]
   for i,j in zip(face,np.roll(face,-1)):
    x,y=values[i]-station,values[j]-station
    if x*y<0:ends.append(world[i]+(world[j]-world[i])*(-x/(y-x)))
   if len(ends)==2:out.append(((np.array(ends)-w)@b)[:,1:])
  return out
 for rawid,i in selected.items():
  p=world[i];localp=(p-w)@b;localcenter=center
  if mode=='profile':
   sectionpoints=section(v,tri,w,d,float(localp[0]));assert len(sectionpoints)>10
   outline=hull(((sectionpoints-w)@b)[:,1:]);localcenter=(outline.min(0)+outline.max(0))/2
  xy=localp[1:]-localcenter
  assert np.linalg.norm(xy)>.007
  fade=float(np.clip((localp[0]+.090)/.090,0,1));fade=fade*fade*(3-2*fade)
  lip=float(np.clip((localp[0]+.020)/.050,0,1));lip=lip*lip*(3-2*lip)
  if mode=='profile':
   ray=xy/np.linalg.norm(xy);radii=[np.linalg.norm(xy)]
   for p0,p1 in segments(float(localp[0])):
    matrix=np.column_stack((ray,-(p1-p0)))
    if abs(np.linalg.det(matrix))<1e-12:continue
    hit,portion=np.linalg.solve(matrix,p0-localcenter)
    if hit>0 and -.00001<=portion<=1.00001:radii.append(hit)
   inner=min(radii);required=ray_radius(outline,localcenter,ray)+expansion
   scale=max(1,required/inner)
   delta=b@np.r_[extension*lip,xy*(scale-1)*fade]
  else:delta=b@np.r_[extension*lip,xy/np.linalg.norm(xy)*expansion*fade]
  skin=skin_world_matrix(ob,ob.data.vertices[rawid]);err=float(np.max(np.abs((skin@np.r_[orig[rawid],1])[:3]-p)));reconstruction=max(reconstruction,err)
  assert err<2e-6
  ob.data.vertices[rawid].co=(np.linalg.inv(skin)@np.r_[p+delta,1])[:3];moved.append(rawid)
 ob.data.update();bpy.context.view_layer.update()
 final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=orig,axis=1));assert set(changed)<=set(moved)
 fixed=np.setdiff1d(np.arange(len(orig)),changed);assert np.array_equal(final[fixed],orig[fixed])
 return {'object':CUFF,'operation':'Fit local actual lamellar cuff cross-sections around original hand profile, preserving irregular plated opening and proximal bracer. No hand/visibility/joint edit.','mode':mode,'expansion_or_profile_clearance_m':expansion,'lip_extension_m':extension,'lip_ramp_m':[-.020,.030],'hand_profile_points':len(points),'actual_profile_center':center.tolist(),'ramp_start_m':-.090,'full_fit_from_m':0,'selected_vertices':len(selected),'changed_vertex_ids':changed.tolist(),'original_positions':orig[changed].tolist(),'final_positions':final[changed].tolist(),'linear_skin_reconstruction_error_m':reconstruction,'unchanged_vertices':len(fixed),'maximum_raw_delta_m':float(np.linalg.norm(final[changed]-orig[changed],axis=1).max()),'source_structure_sha256':c.structure(ob)}
