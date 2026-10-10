"""Actual saved-display regression against every native coupled cloth sample."""
import bpy,sys,json,numpy as np,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256'];samples=np.load(OUT/'joined_samples.npz')['positions'];assert sha(OUT/'joined_samples.npz')==r['joined_samples_sha256'];bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;o=bpy.data.objects[r['garment']];sm=next(m for m in o.modifiers if m.type=='SOLIDIFY');sm.show_viewport=False;rows=[]
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();actual=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear();assert actual.shape==samples[f].shape;error=float(np.linalg.norm(actual-samples[f],axis=1).max());rows.append({'frame':f,'maximum_native_replay_error_m':error});assert error<1e-6,(f,error)
facing=[]
for f in (0,24,54,162):
 for step in range(8):
  turn.rotation_euler.z=step*math.pi/4;sc.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();actual=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear();matrix=np.array(o.matrix_world);expected=samples[f]@matrix[:3,:3].T+matrix[:3,3];error=float(np.linalg.norm(actual-expected,axis=1).max());facing.append({'frame':f,'facing_step':step,'maximum_error_m':error});assert error<1e-6,(f,step,error)
record('replay_checks.json',{'candidate_sha256':r['candidate_sha256'],'source_native_physics_sha256':r['parent_physics_scene_sha256'],'all163_native_samples':rows,'all_eight_facings_at_four_phases':facing,'actual_bound_slot':o.data.shape_keys.animation_data.action_slot.identifier,'maximum_error_m':max(x['maximum_native_replay_error_m'] for x in rows),'passed':True,'limits':'Actual evaluated frozen base surface against exact native solved points; excludes thickness/contacts/cloth naturalness, which require separate checks and full visual inspection.'})
print('ACTUAL_NATIVE_REPLAY_PASSED',max(x['maximum_native_replay_error_m'] for x in rows),flush=True)
