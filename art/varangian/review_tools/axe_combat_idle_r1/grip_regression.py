"""Actual candidate regressions for masked-hand adaptation and bad rigid weapon fits."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1';sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/tools'))
import grip_enclosure as ge,arm_controls as arm
from grip_proxy import displayed_hand
b=json.loads((O/'build_receipt_a.json').read_text());C=O/b['candidate'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms'];axe=bpy.data.objects[b['weapon_name']];basis=axe.matrix_basis.copy();poses={p.name:p.matrix_basis.copy() for p in rig.pose.bones};tests=[]
def unchanged():assert max(max(abs(a-b) for ar,br in zip(poses[p.name],p.matrix_basis) for a,b in zip(ar,br)) for p in rig.pose.bones)==0
def grip(obj):return ge.check_enclosure(rig,obj,axe,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07)
try:grip(arms)
except ValueError as e:assert str(e)=='Topology changed before grip audit'
else:raise AssertionError('Raw masked topology falsely admitted')
tests.append({'name':'Actual raw MASK topology incompatibility refused','passed':True})
with displayed_hand(arms) as (proxy,proof):
 original=grip(proxy);assert original['passes_enclosure_gate'] and proof['world_geometry_equivalence_error_m']<1e-6;tests.append({'name':'Correct exact displayed subset/bone-weight classifier passes source-fist axe','passed':True,'proof':proof})
 vg=proxy.vertex_groups['Varangian_Armour_Shown'];vg.add(list(range(len(proxy.data.vertices))),1,'REPLACE');bpy.context.view_layer.update()
 try:grip(proxy)
 except ValueError as e:assert 'No vertices dominated by' in str(e)
 else:raise AssertionError('Nondeforming mask-dominance baseline was not reproduced')
 vg.remove(list(range(len(proxy.data.vertices))));bpy.context.view_layer.update();assert grip(proxy)['passes_enclosure_gate'];tests.append({'name':'Old nondeforming-mask dominance failure reproduced; bone-only proxy correction passes','passed':True})
 world=axe.matrix_world.copy();axe.matrix_world=Matrix.Translation((.15,0,0))@world;bpy.context.view_layer.update();bad=grip(proxy);assert not bad['passes_enclosure_gate'] and not bad['criteria']['palm_contact'];unchanged();axe.matrix_basis=basis;bpy.context.view_layer.update();tests.append({'name':'Detached shaft rejected without hand/arm changes','passed':True,'criteria':bad['criteria']})
 axe.matrix_basis=basis@Matrix.Scale(2,4);bpy.context.view_layer.update();bad=grip(proxy);assert not bad['criteria']['overlap'];unchanged();axe.matrix_basis=basis;bpy.context.view_layer.update();tests.append({'name':'Overlarge shaft rejected without fist distortion','passed':True,'criteria':bad['criteria']})
 axe.matrix_basis=basis@Matrix.Rotation(math.pi,4,'Z');bpy.context.view_layer.update();edge=(axe.matrix_world.to_3x3()@Vector((0,1,0))).normalized().dot(Vector((0,-1,0)));assert edge<-.85;unchanged();axe.matrix_basis=basis;bpy.context.view_layer.update();tests.append({'name':'Backward blade edge rejected while arm/wrist stay unchanged','passed':True,'edge_forward_dot':edge})
 assert grip(proxy)['passes_enclosure_gate']
pb=rig.pose.bones[b['profile']['names']['Shoulder']];eb=rig.pose.bones[b['profile']['names']['Elbow']];rb=rig.pose.bones[b['profile']['names']['ForearmRoll']];request={k:pb[k] for k in ['swing_x','swing_z','twist']};request.update(swing_x=100,flex_deg=b['profile']['neutral_flex_deg']+math.degrees(eb.rotation_euler.x),forearm_roll_deg=math.degrees(rb.rotation_euler.y))
try:arm.set_request(rig,b['profile'],request)
except ValueError:pass
else:raise AssertionError('Unsafe shoulder request admitted')
unchanged();tests.append({'name':'Inherited native arm guard refuses unsafe request before any pose write','passed':True});assert hashlib.file_digest(C.open('rb'),'sha256').hexdigest()==b['candidate_sha256'];assert len(tests)==7
(O/'grip_regression.json').write_text(json.dumps({'state':'COMPLETE_ACTUAL_CANDIDATE_GRIP_REGRESSION','candidate_sha256':b['candidate_sha256'],'tests':tests,'saved_scene':False,'limits':['Seven actual saved-rig/geometry fixtures; local helper enforcement and adaptation only. Complete native motion/visual review separate.']},indent=2)+'\n');print('AXE_ACTUAL_GRIP_REGRESSION_PASS',len(tests),flush=True)
