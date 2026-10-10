"""Render only the actual saved correction with original production materials."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert a.sha(S['scene'])==S['scene_sha256'];assert not any(r['failed'] for r in S['saved_reopened_checks'])
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
sys.path.insert(0,str(a.old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(bow,'bow','cavalry')
props=[o for o in s.objects if not o.hide_render and (any(t in o.name for t in ['Scabbard','Bow_Case','Quiver','Suspension']) or o.name in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10'])]
rows=[]
for f in range(1,34):
 s.frame_set(f);bpy.context.view_layer.update();v,t=a.old.bulk_surface.surface(bow);v=np.array(v);t=np.array(t,dtype=np.int32);used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);tree=None;hits={}
 for ob in props:
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());bb=np.array([ev.matrix_world@a.Vector(p) for p in ev.bound_box])
  if np.any(bb.max(0)<lo) or np.any(bb.min(0)>hi):continue
  q,u=a.old.bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32)
  if not len(u):continue
  if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));n=a.old.crossing_pairs(v,t,q,u,pairs)
  if n:hits[ob.name]=n
 rows.append({'frame':f,'bow_prop_crossings':hits,'floor_m':float(lo[2]),'failed':bool(hits or lo[2]<-.002)})
(H/'render_bow_checks.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'bow_source_sha256':a.sha(rb.MODEL_BLEND),'checks':rows,'failed_samples':[r for r in rows if r['failed']],'scope':'Actual licensed render-only bow vs visible weapons/shield/hip kit/floor; never saved or bundled'},indent=2),encoding='utf-8');assert not any(r['failed'] for r in rows)
cfg=json.loads((a.old.R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));a.old.rs.setup_render(cfg,6);a.old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
cam=a.old.gk.ensure_camera('Mameluke_R76_Absorbed_Gallop');views={'game':(.65,1,-.57735),'right':(1,0,-.20),'front':(0,1,-.18)};rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];checks=[]
for f in range(1,33):
 s.frame_set(f);bpy.context.view_layer.update();before=np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])
 for view,d in views.items():
  a.old.gk.aim_camera(cam,(-.1,-.35,1.4),d,5.5);a.old.gk.render_png(cam,a.O/'review'/view/f'p{f:03d}.png',(540,540));bpy.context.view_layer.update()
  error=a.err(before,[o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]);assert error<2e-6;checks.append({'frame':f,'view':view,'render_pose_error':error})
 if f%8==1:print('## actual absorbed gallop rendered',f,flush=True)
s.frame_set(1);bpy.context.view_layer.update()
for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16']:bpy.data.objects[n].hide_render=True
a.old.gk.aim_camera(cam,(-.35,-.20,1.83),(.65,1,-.2),1.65);a.old.gk.render_png(cam,a.O/'review'/'arm_uncovered.png',(720,720))
assert a.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'views':list(views),'native_frames_per_view':32,'fps':40,'period_seconds':.8,'samples':6,'resolution':[540,540],'checks':checks,'private_bow_in_memory_only':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8')
