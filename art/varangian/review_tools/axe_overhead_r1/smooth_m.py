"""Continuous bounded native control smoothing and actual hinge-plane forearm grip."""
import bpy,json,sys,hashlib,shutil,math
import numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')];import anim_cookbook as ac,migrate_e,geometry
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_l.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256'];F=O/'failures/build_l';F.mkdir(parents=True,exist_ok=False)
for p in [H/'fit_l.py',H/'check_l.py']+[O/n for n in ['candidate_l.blend','build_receipt_l.json','fitting_l.json','manifest_l.json','kinematics_l.json','plane_audit_l.json','fit_l.log','fit_l.err','fit_l_worker.json','check_l.log','check_l.err','check_l_worker.json','proof_receipt_l.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'state':'FAILED_NATIVE_DELIVERY_L_PRESERVED','findings':['Actual56.86deg half-frame turn at32.5.','Blade plane leaves strike trajectory during delivery; native constant plane-aligned forearm roll measured47.968deg versus fitted88.','All audited cloak/Torso pairs involve arm/joint garment triangles, zero chest-body pairs. Raw clothing layer crossings remain disclosed; not a blanket assertion of cloth clearance.'],'correction':'Convex bounded nine-tap smoothing near delivery; forearm pronation transitions to measured hinge-plane grip during windup, source grip/pose at entry and return. No prop slipping, finger or wrist-local pose edits.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];source=json.loads((O/'prekey_i.json').read_text());fields=['swing_x','swing_z','twist','flex_deg','forearm_roll_deg'];raw=np.array([[r['controls'][k] for k in fields] for r in source['rows']]);kernel=np.array([1,8,28,56,70,56,28,8,1])/256;filtered=np.column_stack([np.convolve(np.pad(raw[:,i],(4,4),mode='edge'),kernel,mode='valid') for i in range(5)])
def smooth(u):u=max(0,min(1,u));return u*u*u*(10+u*(-15+6*u))
requests=[]
for j in range(129):
 t=j/2;blend=smooth((t-26)/3)*(1-smooth((t-36)/5));q=raw[j]*(1-blend)+filtered[j]*blend;rollblend=smooth((t-5)/10)*(1-smooth((t-43)/17));q[4]=raw[j,4]*(1-rollblend)+47.96848*rollblend
 if t in [0,64]:q=raw[j].copy()
 requests.append(dict(zip(fields,q)))
keys={(fc.data_path,fc.array_index):[v for p in fc.keyframe_points for v in [float(p.co.x),float(p.co.y)]] for fc in rig.animation_data.action.fcurves};n=b['profile']['names']
for k in ['swing_x','swing_z','twist']:keys[(f'pose.bones["{n["Shoulder"]}"]["{k}"]',0)]=[v for j,r in enumerate(requests) for v in [j/2,r[k]]]
keys[(f'pose.bones["{n["Elbow"]}"].rotation_euler',0)]=[v for j,r in enumerate(requests) for v in [j/2,math.radians(r['flex_deg']-b['profile']['neutral_flex_deg'])]]
keys[(f'pose.bones["{n["ForearmRoll"]}"].rotation_euler',1)]=[v for j,r in enumerate(requests) for v in [j/2,math.radians(r['forearm_roll_deg'])]]
ac.play(rig,ac.write_keys('Varangian one-hand overhead M continuous blade-plane grip',rig,keys));rows=[];fail=[];last=None
for j,r in enumerate(requests):
 t=j/2;sc.frame_set(int(t),subframe=t%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();g=geometry.elbow_report(rig)
 try:obs=migrate_e.validate(rig,b['profile'],g)
 except ValueError as e:fail.append({'frame':t,'message':str(e)});obs=migrate_e.migrate_b.original.observe(rig,b['profile'])
 qs={p.name:p.matrix.to_quaternion() for p in rig.pose.bones};step=max(math.degrees(2*math.acos(min(1,abs(last[n].normalized().dot(q.normalized()))))) for n,q in qs.items()) if last else 0;last=qs;weapon=bpy.data.objects[b['weapon']];rows.append({'frame':t,'controls':{k:float(v) for k,v in r.items()},'geometry':g,'arm':obs,'max_half_frame_step_deg':step,'actual_wrist':list((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation),'actual_axis':list((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),'actual_head':list(weapon.matrix_world@Vector((0,.20,.55)))})
sc.frame_set(0);bpy.context.view_layer.update();M=O/'candidate_m.blend';assert not M.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(M),compress=True);(O/'prekey_m.json').write_text(json.dumps({'state':'SAVED_M_NATIVE_PROBE','rows':rows,'failures':fail,'max_half_frame_step_deg':max(r['max_half_frame_step_deg'] for r in rows),'blade_grip':'Measured47.968deg forearm roll aligns blade normal with native hinge plane; original local hand pose/rigid prop mount retained.'},indent=2)+'\n');b.update(candidate=M.name,candidate_sha256=sha(M),prekey_source='prekey_m.json',action=rig.animation_data.action.name);(O/'build_receipt_m.json').write_text(json.dumps(b,indent=2)+'\n');print('CONTINUOUS_NATIVE_M_SAVED',max(r['max_half_frame_step_deg'] for r in rows),fail,flush=True)
