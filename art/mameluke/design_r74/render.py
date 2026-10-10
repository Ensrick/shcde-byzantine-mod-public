"""Render actual saved actions, using the existing licensed bow only in memory."""
from pathlib import Path
import sys,json,hashlib,math
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import idle as a
sys.path.insert(0,str(a.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
loadout=next(v.split('=')[1] for v in sys.argv[sys.argv.index('--')+1:] if v.startswith('loadout='))
S=json.loads((H/(loadout+'_scene_receipt.json')).read_text());assert a.sha(S['scene'])==S['scene_sha256']
assert len(S['actual_saved_geometry_checks'])==73 and not any(r['failed'] for r in S['actual_saved_geometry_checks'])
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;O=Path(S['scene']).parent
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(bow,'bow','cavalry')
props=[bpy.data.objects[n] for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Sabre_Roll_Corrected_R10','Mameluke_Arabic_Lance_R42']]
props += [o for o in s.objects if not o.hide_render and any(t in o.name for t in ['Scabbard','Bow_Case','Quiver','Suspension'])]
props=list({o.name:o for o in props if not o.hide_render}.values())
bow_checks=[]
for f in range(1,146,2):
 s.frame_set(f);bpy.context.view_layer.update();v,t=a.bulk_surface.surface(bow);v=np.array(v);t=np.array(t,dtype=np.int32);used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);tree=None;hits={}
 for o in props:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());bounds=np.array([ev.matrix_world@a.Vector(p) for p in ev.bound_box])
  if np.any(bounds.max(0)<lo) or np.any(bounds.min(0)>hi):continue
  q,u=a.bulk_surface.surface(o);q=np.array(q);u=np.array(u,dtype=np.int32)
  if not len(u):continue
  if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));n=a.crossing_pairs(v,t,q,u,pairs)
  if n:hits[o.name]=n
 bow_checks.append({'frame':f,'bow_prop_crossings':hits,'floor_m':float(lo[2]),'failed':bool(hits or lo[2]<-.002)})
(H/(loadout+'_render_bow_checks.json')).write_text(json.dumps({'scene_sha256':S['scene_sha256'],'private_bow_source_sha256':a.sha(rb.MODEL_BLEND),'private_bow_data_sha256':a.sha(rb.MODEL_DATA),'checks':bow_checks,'failed_samples':[r for r in bow_checks if r['failed']],'scope':'Actual render-only bow versus shield, active weapons and hip kit/floor; not general body self-contact; never saved or redistributed'},indent=2))
assert not any(r['failed'] for r in bow_checks),'Render-only bow contact failed'
cfg=json.loads((a.R/'art/hoplite/sprites/sprite_config.json').read_text());a.rs.setup_render(cfg,6);a.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
cam=a.gk.ensure_camera('Mameluke_R74_Relaxed_'+loadout)
views={'game':(.65,1,-.57735),'right':(1,0,-.25),'back':(-.7,-.7,-.25)}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];pose_checks=[]
for f in range(1,145,2):
 s.frame_set(f);bpy.context.view_layer.update();before=np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])
 for view,d in views.items():
  a.gk.aim_camera(cam,(0,0,1.5),d,4.9);a.gk.render_png(cam,O/'review'/view/f'p{f:03d}.png',(540,540))
  bpy.context.view_layer.update();error=a.matrix_error(before,[o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]);assert error<2e-6,error
  pose_checks.append({'frame':f,'view':view,'render_pose_error':error})
 if f%12==1:print('## actual saved idle rendered',loadout,f,flush=True)
assert a.sha(S['scene'])==S['scene_sha256'];a.freeze()
(H/(loadout+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':S['scene_sha256'],'views':list(views),'native_frames_per_view':72,'fps':40,'step':2,'period_seconds':3.6,'resolution':[540,540],'samples':6,'render_pose_checks':pose_checks,'private_bow_substitution_in_memory_only':True,'author_review':'pending','installed':False},indent=2))
print('## complete native three-view idle',loadout,flush=True)
