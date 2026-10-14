"""Compare saved native controls/poses against B pre-key evidence, without render setup."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path.insert(0,str(R/'art/varangian/review_tools/axe_combat_idle_r1'));import arm_controls as arm
b=json.loads((O/'build_receipt_b.json').read_text());p=json.loads((O/'prekey_b.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects[b['weapon']];rows=[]
for f in [0,16,26,34,40,64]:
 sc.frame_set(f);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();sh=rig.pose.bones[b['profile']['names']['Shoulder']];el=rig.pose.bones[b['profile']['names']['Elbow']];rl=rig.pose.bones[b['profile']['names']['ForearmRoll']];r={'frame':f,'observed':arm.observe(rig,b['profile']),'controls':{**{k:sh[k] for k in ['swing_x','swing_z','twist']},'flex_deg':b['profile']['neutral_flex_deg']+math.degrees(el.rotation_euler.x),'forearm_roll_deg':math.degrees(rl.rotation_euler.y)},'axis':list((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),'prekey':next(r for r in p['rows'] if r['frame']==f)};rows.append(r)
(O/'saved_probe_b.json').write_text(json.dumps({'state':'SAVED_NATIVE_VS_PREKEY_DIAGNOSTIC','rows':rows},indent=2)+'\n');print('SAVED_B',[(r['frame'],r['controls'],r['observed']['elbow_outward_m']) for r in rows],flush=True)
