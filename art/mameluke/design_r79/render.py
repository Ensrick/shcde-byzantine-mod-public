"""Render saved alert loop through production Cycles, no painted motion."""
from pathlib import Path
import json,sys,importlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
old=a.old;sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
source_bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text(encoding='utf-8'))
assert a.sha(rb.MODEL_BLEND)==source_bow['private_bow_source_sha256'] and a.sha(rb.MODEL_DATA)==source_bow['private_bow_data_sha256'],'Comparison bow source changed'
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert a.sha(S['scene'])==S['scene_sha256'];assert len(S['saved_equipped_checks'])==91 and not any(r['failed'] for r in S['saved_equipped_checks'])
bpy.ops.wm.open_mainfile(filepath=S['scene']);importlib.reload(rb);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(bow,'bow','cavalry')
props=[bpy.data.objects[n] for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Sabre_Roll_Corrected_R10','Mameluke_Arabic_Lance_R42']]
props += [o for o in s.objects if not o.hide_render and any(t in o.name for t in ['Scabbard','Bow_Case','Quiver','Suspension'])]
props=list({o.name:o for o in props if not o.hide_render}.values());bowchecks=[]
for f in range(1,182,2):
 s.frame_set(f);bpy.context.view_layer.update();v,t=old.bulk_surface.surface(bow);v=np.array(v);t=np.array(t,dtype=np.int32);used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);tree=None;hits={}
 for ob in props:
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());bounds=np.array([ev.matrix_world@old.Vector(p) for p in ev.bound_box])
  if np.any(bounds.max(0)<lo) or np.any(bounds.min(0)>hi):continue
  q,u=old.bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32)
  if not len(u):continue
  if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));n=old.crossing_pairs(v,t,q,u,pairs)
  if n:hits[ob.name]=n
 bowchecks.append({'frame':f,'bow_prop_crossings':hits,'floor_m':float(lo[2]),'failed':bool(hits or lo[2]<-.002)})
(H/'render_bow_checks.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'private_bow_source_sha256':a.sha(rb.MODEL_BLEND),'private_bow_data_sha256':a.sha(rb.MODEL_DATA),'checks':bowchecks,'failed_samples':[r for r in bowchecks if r['failed']],'scope':'Render-only detailed bow versus equipped props/floor, not general body contact; no native save or private bow distribution'},indent=2),encoding='utf-8');assert not any(r['failed'] for r in bowchecks)
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
cam=old.gk.ensure_camera('Mameluke_R79_Cheer_Saber');views={'game':(.65,1,-.57735),'right':(1,0,-.25),'front':(0,1,-.18)};rows=[]
resume='resume=1' in sys.argv
retained={}
if resume:
 retained=json.loads((a.O/'failed_bow_scene_reload/retained_png_sha256.json').read_text())
 assert len(retained)==270 and all(a.sha(p)==h for p,h in retained.items())
 import re
 saved_paths={p.replace('\\','/') for p in re.findall("Saved: '(.*?)'",(a.O/'failed_bow_scene_reload/mam_r79_render.log').read_text())}
 assert all(p.replace('\\','/') in saved_paths for p in retained)
 for f in range(1,181,2):
  for v in views:rows.append({'frame':f,'view':v,'render_pose_error':None,'retained_assertion_pass_bound':2e-6,'execution':'Original preserved render completed and checked this frame before comparison scene load failure; numeric result lost when process stopped.'})
else:
 for f in range(1,181,2):
  s.frame_set(f);bpy.context.view_layer.update();before=np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])
  for v,d in views.items():
   old.gk.aim_camera(cam,(0,0,1.5),d,4.9);old.gk.render_png(cam,a.O/'review'/v/f'p{f:03d}.png',(540,540));bpy.context.view_layer.update();error=a.err(before,[o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]);assert error<2e-6
   rows.append({'frame':f,'view':v,'render_pose_error':error})
  if f%12==1:print('## native complete cheer rendered',f,flush=True)
# Matched complete source comparison at the identical 4.5s mapped clock.
bpy.ops.wm.open_mainfile(filepath=a.I['source_scene']);importlib.reload(rb);s=bpy.context.scene;rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=old.gk.ensure_camera('Mameluke_R79_Cheer_Saber')
for f in range(1,181,2):
 sample=(f-1)*.8+1;s.frame_set(int(sample),subframe=sample%1);bpy.context.view_layer.update();old.gk.aim_camera(cam,(0,0,1.5),views['right'],4.9);old.gk.render_png(cam,a.O/'before/right'/f'p{f:03d}.png',(540,540))
bpy.ops.wm.open_mainfile(filepath=S['scene']);importlib.reload(rb);s=bpy.context.scene;rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry');old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=old.gk.ensure_camera('Mameluke_R79_Cheer_Saber')
# Actual unobstructed full arm chains: shield/handle hidden only for these renders.
for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16']:bpy.data.objects[n].hide_render=True
for phase in [0,40]:
 s.frame_set(phase+1);bpy.context.view_layer.update()
 for v in ['front','right']:
  old.gk.aim_camera(cam,(0,0,1.5),views[v],4.9);old.gk.render_png(cam,a.O/'diagnostic'/f'arms_{v}_{phase:03d}.png',(800,800))
assert a.sha(S['scene'])==S['scene_sha256']
assert all(a.sha(p)==h for p,h in retained.items())
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'views':list(views),'native_frames_per_view':90,'fps':40,'step':2,'period_seconds':4.5,'resolution':[540,540],'samples':6,'render_pose_checks':rows,'resolved_helpers':{m.__file__:a.sha(m.__file__) for m in [old,old.c,old.controls,old.guard,old.gk,old.rs,old.bulk_surface,rb]},'private_bow_substitution_in_memory_only':True,'unobstructed_arm_views':['front','right'],'retained_candidate_bank':bool(retained),'retained_failure_recipe_sha256':a.sha(a.O/'failed_bow_scene_reload/render.py') if retained else None,'retained_pose_assertion_scope':'Original270 per-render assertions executed successfully before later scene-load failure; actual numeric values were not serialized. See preserved recipe/log/PNG hashes. Comparison/diagnostics freshly rendered with scoped cache reset.' if retained else None,'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('## actual native cheer three-view bank complete',flush=True)
