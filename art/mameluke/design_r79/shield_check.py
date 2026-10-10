"""Actual shield versus weighted chest core and horse; grip skin kept separate."""
from pathlib import Path
import json,sys,math
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert a.sha(S['scene'])==S['scene_sha256']
def core(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:
  me.calc_loop_triangles();names={g.index:g.name for g in obj.vertex_groups};selected={v.index for v in me.vertices if sum(g.weight for g in v.groups if names.get(g.group) in ['pelvis','spine_01','spine_02','spine_03'])>.9}
  v=np.array([ev.matrix_world@z.co for z in me.vertices]);t=np.array([list(tr.vertices) for tr in me.loop_triangles if all(j in selected for j in tr.vertices)],dtype=np.int32);assert len(t)>50,('empty torso selection',obj.name)
  return v,t
 finally:ev.to_mesh_clear()
def sample():
 shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28'];v,t=a.old.bulk_surface.surface(shield);v=np.array(v);t=np.array(t,dtype=np.int32);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);result={}
 for n in ['Mameluke_Dark_Metal_Lamellar_R8','Kenchoo_Body_CC0_Gaits_PROOF']:
  ob=bpy.data.objects[n];assert not ob.hide_render
  q,u=core(ob) if n=='Mameluke_Dark_Metal_Lamellar_R8' else a.old.bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32)
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));count=a.old.crossing_pairs(v,t,q,u,pairs);result[n]={'triangles':len(u),'surface_crossings':count}
 return result
rows=[]
for label,path in [('approved_alert',a.I['source_scene']),('cheer_candidate',S['scene'])]:
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene
 for f in range(1,182,2):
  phase=f-1;sample_frame=phase*.8+1 if label=='approved_alert' else f;s.frame_set(int(sample_frame),subframe=sample_frame%1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axes={n:(rig.matrix_world@rig.pose.bones[n].matrix).to_3x3().col[1].normalized() for n in ['Head','spine_03']};r={'source':label,'frame':f,'contacts':sample(),'joint_long_axis_pitch_deg':{n:math.degrees(math.atan2(-v.y,v.z)) for n,v in axes.items()}};rows.append(r)
  if f%24==1:print('## actual shield/chest/horse',label,f,flush=True)
out={'scene_sha256':S['scene_sha256'],'source_scene_sha256':a.I['source_scene_sha256'],'checks':rows,'scope':'Actual shield surface versus visible Mameluke_Dark_Metal_Lamellar_R8 >90% spine/pelvis-weighted torso triangles and visible horse body. Native inherited guard uses original hidden torso as a diagnostic envelope, not final visible armor. No complete containment test, arm grip surface or all garment/equipment self-contact certificate.','failed':[r for r in rows if any(c['surface_crossings'] for c in r['contacts'].values())],'installed':False}
(H/'shield_contacts.json').write_text(json.dumps(out,indent=2),encoding='utf-8');assert not out['failed'],out['failed'];print('## actual equipped shield audit complete',len(rows),flush=True)
