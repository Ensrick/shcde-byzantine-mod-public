"""Keep cleared guard preparation/recovery and the correctly planar R strike."""
import bpy,json,sys,math,hashlib,shutil
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')];import anim_cookbook as ac,geometry,migrate_e
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();F=O/'failures/plane_delivery';F.mkdir(parents=True,exist_ok=False)
for n in ['build_receipt_p.json','kinematics_p.json','edge_tune_q.json','build_receipt_q.json','prekey_r.json','probe_r.json','plane_cut_r.log','plane_cut_r.err']:
 p=O/n;shutil.copy2(p,F/n)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'facts':['P/source pose geometry passes but blade exits trajectory. Q pronation-only correction cannot overcome shoulder-path defect.','R couples actual head arc and cutting plane; actual delivery speed0.51→13.05m/s and peak normal-speed fraction0.074, most delivery below0.001. Native max half-frame turn13.57deg.','R guard preparation/recovery clothing differs unnecessarily; use source P there, R strike only.'],'scope':'New complete motion for review; physical garment-layer fit remains separately open.','files':{p.name:sha(p) for p in F.iterdir() if p.is_file()}},indent=2)+'\n')
b=json.loads((O/'build_receipt_p.json').read_text());r=json.loads((O/'prekey_r.json').read_text());p=json.loads((O/'prekey_m.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];keys={(fc.data_path,fc.array_index):[v for k in fc.keyframe_points for v in [float(k.co.x),float(k.co.y)]] for fc in rig.animation_data.action.fcurves};fields=['swing_x','swing_z','twist','flex_deg','forearm_roll_deg'];req=[]
def smooth(u):u=max(0,min(1,u));return u*u*u*(10+u*(-15+6*u))
for j in range(129):
 t=j/2;weight=smooth((t-12)/14)*(1-smooth((t-43)/9));req.append({k:float(p['rows'][j]['controls'][k]*(1-weight)+r['rows'][j]['controls'][k]*weight) for k in fields})
n=b['profile']['names']
for k in ['swing_x','swing_z','twist']:keys[(f'pose.bones["{n["Shoulder"]}"]["{k}"]',0)]=[v for j,q in enumerate(req) for v in [j/2,q[k]]]
keys[(f'pose.bones["{n["Elbow"]}"].rotation_euler',0)]=[v for j,q in enumerate(req) for v in [j/2,math.radians(q['flex_deg']-b['profile']['neutral_flex_deg'])]];keys[(f'pose.bones["{n["ForearmRoll"]}"].rotation_euler',1)]=[v for j,q in enumerate(req) for v in [j/2,math.radians(q['forearm_roll_deg'])]];ac.play(rig,ac.write_keys('Varangian overhead S planar heavy strike',rig,keys));rows=[];fail=[];last=None
for j,q in enumerate(req):
 t=j/2;sc.frame_set(int(t),subframe=t%1);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();g=geometry.elbow_report(rig)
 try:migrate_e.validate(rig,b['profile'],g)
 except ValueError as e:fail.append({'frame':t,'error':str(e)})
 qs={p.name:p.matrix.to_quaternion() for p in rig.pose.bones};step=max(math.degrees(2*math.acos(min(1,abs(last[n].normalized().dot(q.normalized()))))) for n,q in qs.items()) if last else 0;last=qs;w=bpy.data.objects[b['weapon']];rows.append({'frame':t,'controls':q,'geometry':g,'max_step_deg':step,'actual_wrist':list((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation),'actual_head':list(w.matrix_world@Vector((0,.20,.55))),'actual_axis':list((w.matrix_world.to_3x3()@Vector((0,0,1))).normalized())})
sc.frame_set(0);bpy.context.view_layer.update();C=O/'candidate_s.blend';assert not C.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True);(O/'prekey_s.json').write_text(json.dumps({'rows':rows,'failures':fail,'maximum_step':max(x['max_step_deg'] for x in rows)},indent=2)+'\n');b.update(candidate=C.name,candidate_sha256=sha(C),prekey_source='prekey_s.json');(O/'build_receipt_s.json').write_text(json.dumps(b,indent=2)+'\n');print('PLANAR_S_MOTION',max(x['max_step_deg'] for x in rows),fail,flush=True)
