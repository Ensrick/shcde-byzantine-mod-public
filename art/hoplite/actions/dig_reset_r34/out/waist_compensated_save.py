"""Save only the verified smaller reach-preserving diagnostic; not authority."""
import bpy,json,sys
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(H/'reference'))
import guard_upper_body as g
K=json.loads(g.KEY.read_text(encoding='utf-8'));guard=g.NativeGuard(bpy.data.objects[g.RIG_NAME],K)
reportpath=H/'out/waist_compensated_reach.json';report=json.loads(reportpath.read_text(encoding='utf-8'));row=report['rows'][0]
if g._sha(reportpath)!='63ea0cbdf4f658bdd5bbcffbe23bf4ad75bf57bc91ae130cc7c02bb2be4ec6fc':raise ValueError('Frozen diagnostic expected')
if not row['full_guard']['passed'] or row['shaft_min_gap_m']>.10 or row['shaft_inside'] or any(q['new_faces'] for q in row['skin'].values()) or any(q['centreline'] or q['skin'] for q in row['forearm_inside'].values()):raise ValueError('Full diagnostic gate refused')
for name,q in row['actual_equipment'].items():
 if name!='l_cuirass' and sum(q[k] for k in ('crossing','coplanar_overlap','touching','degenerate')):raise ValueError('Actual equipment refused')
scene=H/'out/initial_pose_v3.blend';out=H/'out/waist_compensated_reach_near10.blend';receipt=H/'out/waist_compensated_reach_near10.json'
if out.exists() or receipt.exists():raise ValueError('Fresh diagnostic only')
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME]
for n,M in row['basis'].items():rig.pose.bones[n].matrix_basis=Matrix(M)
bpy.context.view_layer.update();bpy.data.objects['B3_Shovel'].matrix_world=Matrix(row['shovel_world']);bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world=Matrix(row['shield_world']);bpy.context.view_layer.update();live=guard.audit(rig)
if not live['passed']:raise ValueError('Reconstructed NativeGuard refused '+str(live['failures']))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=guard.audit(bpy.data.objects[g.RIG_NAME])
if not reopened['passed']:raise ValueError('Saved NativeGuard refused')
receipt.write_text(json.dumps({'schema':'hoplite_r34_waist_compensated_native_diagnostic/1','status':'DIAGNOSTIC_ONLY_AUTHOR_AND_INDEPENDENT_REVIEW_PENDING','scene':g._receipt(out),'source':g._receipt(g.SOURCE),'key':g._receipt(g.KEY),'v3_baseline':g._receipt(scene),'case':g._receipt(H/'case.json'),'derivation_report':g._receipt(reportpath),'derivation_script':g._receipt(H/'out/waist_compensated_reach.py'),'save_script':g._receipt(Path(__file__)),'delta_pelvis_world_m':row['delta'],'spine_segment_reach_preserved':True,'exact_v3_upper_chest_tool_arms_held':True,'saved_reopened_full_NativeGuard':reopened,'native_geometry_checks':row,'limitations':['ONE static diagnostic only; root must inspect native pixels and independently reopen full checks before author preview.','Source p14 feet, full declared fists/fingers/rest/assets/scales and source shield-to-spine02 mount preserved; feet replanted.','This does not assert universal spine/hip clinical ROM; actual spine01/02 world rotations change17.79/10.00deg, source chain reach/bend preserved.']},indent=2)+'\n',encoding='utf-8',newline='\n');print('WAIST_SAVED',json.dumps({'scene':g._receipt(out),'report':g._receipt(receipt),'saved_reopened_NativeGuard':reopened['passed']}),flush=True)
