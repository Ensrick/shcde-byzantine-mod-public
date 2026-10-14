"""Complete observability before temporal gates, direct poses with no curves."""
from pathlib import Path
import ast,json,hashlib
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'OBSERVER_V3_FREEZE.json').read_text())
source=OWN/'observe_contacts_v3.py';assert sha(source)==old['sha256'][str(source)]
text=source.read_text()
edits=[('OBSERVER_V3_FREEZE.json','OBSERVER_V4_FREEZE.json',3),
       ('from capture_contact_v2 import original_source_metadata, capture',
        'from capture_contact_v3 import original_source_metadata, capture\n    from fit_observer import record',1),
       ('previous_quats={};temporal_failures=[]','previous_quats={};temporal_failures=[];diagnostic_poses=[]',1),
       ("        error_mm=float(np.linalg.norm(left_actual[:3,3]-goal)*1000)",
        "        error_mm=float(np.linalg.norm(left_actual[:3,3]-goal)*1000)\n        req(np.isfinite(value).all() and np.isfinite(error_mm),'Nonfinite source fit')\n        current_poses=dict(body=pose(body),arms=pose(arms));diagnostic_poses.append(current_poses)\n        record(OUT/'fit_checkpoints',index,gk,original_contact_source,dict(donor_frame=float(index/282*88),donor_spine_rotations={n:list(q) for n,q in observation['rot'].items()},donor_left_wrist=observation['wrist'].tolist(),donor_left_elbow=observation['elbow'].tolist(),donor_forearm_quaternion=list(observation['forearm']),left_palm_goal=goal.tolist(),left_forearm_axis_goal=goal_axis.tolist(),left_elbow_goal=elbow_goal.tolist(),left_controls=value.tolist(),left_control_names=model.params,left_control_lo=model.lo.tolist(),left_control_hi=model.hi.tolist(),error_mm=error_mm),current_poses)",1),
       ("    body_action=ac.write_keys('Lord_R39_Troop_Greeting_Body',body,keys_body);body_action.use_fake_user=True\n    arm_action=ac.write_keys('Lord_R39_Troop_Greeting_Arms',arms,keys_arms);arm_action.use_fake_user=True",
        "    # Diagnostic only: no action curves are created or modified.\n    body_action=None;arm_action=None",1),
       ("native_pose_keys='Temporary in-memory failed V5 motion only; no saved scene'",
        "native_pose_keys='Direct projected dense channels; no action curves or native scene saved'",1),
       ("standing_entry_contact_baseline=contact_base),original_contact_source)",
        "standing_entry_contact_baseline=contact_base),original_contact_source,diagnostic_poses)",1)]
for a,b,count in edits:
    assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
ast.parse(text)
with (OWN/'observe_contacts_v4.py').open('x',encoding='utf-8') as f:f.write(text)
helper=(OWN/'capture_contact_v2.py').read_text().replace('def capture(root, gk, build_info, original):','def capture(root, gk, build_info, original, diagnostic_poses):')
marker='        scene.frame_set(math.floor(frame), subframe=frame%1); bpy.context.view_layer.update()'
assert helper.count(marker)==1
helper=helper.replace(marker,'        scene.frame_set(math.floor(frame), subframe=frame%1)\n        from fit_observer import apply_half_phase\n        apply_half_phase(frame,diagnostic_poses); bpy.context.view_layer.update()')
helper=helper.replace("candidate_saved=False, rendered=False,","candidate_saved=False, rendered=False, action_curves_created=False,")
ast.parse(helper)
with (OWN/'capture_contact_v3.py').open('x',encoding='utf-8') as f:f.write(helper)
deps=dict(old['sha256']);deps.pop(str(source));deps.pop(str(OWN/'capture_contact_v2.py'))
for p in (OWN/'observe_contacts_v4.py',OWN/'capture_contact_v3.py',OWN/'fit_observer.py'):deps[str(p)]=sha(p)
with (OWN/'OBSERVER_V4_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='RED full diagnostic; unchanged original fit, persistent every-phase source/control/geometry, no action curves',derivation=dict(recipe=str(source),sha256=sha(source),edits=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_observer_v4.py').read_text().replace('OBSERVER_V3_FREEZE.json','OBSERVER_V4_FREEZE.json').replace('observe_contacts_v3.py','observe_contacts_v4.py')
ast.parse(runner)
with (OWN/'run_observer_v5.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'OBSERVER_V4_FREEZE.json')
