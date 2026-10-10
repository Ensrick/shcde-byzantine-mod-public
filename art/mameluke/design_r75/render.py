"""Actual saved full-stride native review, not procedural frame reposing."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import gallop as a
S=json.loads((H/'scene_receipt.json').read_text());assert a.sha(S['scene'])==S['scene_sha256'];assert not any(r['failed'] for r in S['actual_saved_geometry_checks'])
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
sys.path.insert(0,str(a.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(bow,'bow','cavalry')
props=[o for o in s.objects if not o.hide_render and (any(t in o.name for t in ['Scabbard','Bow_Case','Quiver','Suspension']) or o.name in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10'])]
rows=[]
for f in range(1,34):
 s.frame_set(f);bpy.context.view_layer.update();v,t=a.bulk_surface.surface(bow);v=np.array(v);t=np.array(t,dtype=np.int32);used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);tree=None;hits={}
 for ob in props:
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());bb=np.array([ev.matrix_world@a.Vector(p) for p in ev.bound_box])
  if np.any(bb.max(0)<lo) or np.any(bb.min(0)>hi):continue
  q,u=a.bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32)
  if not len(u):continue
  if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));n=a.crossing_pairs(v,t,q,u,pairs)
  if n:hits[ob.name]=n
 rows.append({'frame':f,'bow_prop_crossings':hits,'floor_m':float(lo[2]),'failed':bool(hits or lo[2]<-.002)})
(H/'render_bow_checks.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'bow_source_sha256':a.sha(rb.MODEL_BLEND),'checks':rows,'failed_samples':[r for r in rows if r['failed']],'scope':'Actual licensed render-only bow against visible weapons, shield and stowed kit/floor; never saved or bundled'},indent=2));assert not any(r['failed'] for r in rows)
cfg=json.loads((a.R/'art/hoplite/sprites/sprite_config.json').read_text());a.rs.setup_render(cfg,6);a.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
cam=a.gk.ensure_camera('Mameluke_R75_Forward_Lance_Gallop');views={'game':(.65,1,-.57735),'right':(1,0,-.20),'front':(0,1,-.18)};rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];pose_checks=[]
for f in range(1,33):
 s.frame_set(f);bpy.context.view_layer.update();before=np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])
 for view,d in views.items():
  a.gk.aim_camera(cam,(-.1,-.35,1.4),d,5.5);a.gk.render_png(cam,a.O/'review'/view/f'p{f:03d}.png',(540,540));bpy.context.view_layer.update()
  err=a.matrix_error(before,[o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]);assert err<2e-6,err;pose_checks.append({'frame':f,'view':view,'render_pose_error':err})
 if f%8==1:print('## saved forward lance gallop rendered',f,flush=True)
# Native complete chain diagnostic, with shield hidden only in this disposable
# in-memory render. Neither appearance nor saved candidate is changed.
s.frame_set(1);bpy.context.view_layer.update();hidden=[bpy.data.objects[n] for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16']]
for ob in hidden:ob.hide_render=True
a.gk.aim_camera(cam,(-.35,-.20,1.83),(.65,1,-.2),1.65);a.gk.render_png(cam,a.O/'review'/'arm_uncovered.png',(720,720))
for ob in hidden:ob.hide_render=False
# Same stride/cameras: original relaxed carry applied to the same current
# saddle reference for before/after, explicitly not a prior approved gallop.
base=json.loads((H.parent/'design_r74/inventory.json').read_text())['static_pose']['rigs'][rig.name]['bones']
names=list(json.loads(rig['cataphract_arm_guard_setup'])['controls'].values());saved={n:rig.pose.bones[n].matrix_basis.copy() for n in names};lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@lance.matrix_world;rig.animation_data.action=None;lance.animation_data.action=None
for n in names:rig.pose.bones[n].matrix_basis=Matrix(base[n]['basis'])
bpy.context.view_layer.update();lance.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update()
a.gk.aim_camera(cam,(-.1,-.35,1.4),views['right'],5.5);a.gk.render_png(cam,a.O/'review'/'before_idle_carry_on_same_stride.png',(540,540))
assert a.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'views':list(views),'native_frames_per_view':32,'fps':40,'period_seconds':.8,'resolution':[540,540],'samples':6,'render_pose_checks':pose_checks,'licensed_bow_substitution_in_memory_only':True,'diagnostic':'Uncovered actual right shoulder-to-palm chain at frame1; original idle carry applied on same stride for bounded before/after. Diagnostic transforms not saved.','author_review':'pending','installed':False},indent=2))
print('## complete saved forward lance review rendered',flush=True)
