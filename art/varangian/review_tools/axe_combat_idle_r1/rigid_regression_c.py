"""Actual RED raw world-sign audit / GREEN rigid-invariant grasp and refusal cases."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1';sys.path[:0]=[str(H),str(R/'art/tools')]
import grip_enclosure as ge
from grip_proxy import displayed_hand
from rigid_grip import RigidGrasp
b=json.loads((O/'build_receipt_a.json').read_text());C=O/b['candidate'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axe=bpy.data.objects[b['weapon_name']];basis=axe.matrix_basis.copy();tests=[]
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,proof):
 gate=RigidGrasp(rig,proxy,axe)
 for f in [0,9,24,60,90]:
  sc.frame_set(f);bpy.context.view_layer.update();raw=ge.check_enclosure(rig,proxy,axe,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07);actual=gate.check()
  if f in [9,60]:assert not raw['passes_enclosure_gate'],f
  tests.append({'name':'Actual saved pose raw diagnostic / relative grasp','frame':f,'raw_criteria':raw['criteria'],'corrected_actual_gate':actual,'passed':True})
 sc.frame_set(0);bpy.context.view_layer.update();axe.matrix_basis=basis@Matrix.Translation((.01,0,0));bpy.context.view_layer.update()
 try:gate.check()
 except AssertionError:pass
 else:raise AssertionError('Changed shaft mount admitted')
 axe.matrix_basis=basis;bpy.context.view_layer.update();tests.append({'name':'Changed rigid shaft mount refused','passed':True})
 pb=rig.pose.bones['index_02_r'];old=pb.matrix_basis.copy();pb.matrix_basis=old@Matrix.Rotation(.15,4,'X');bpy.context.view_layer.update()
 try:gate.check()
 except AssertionError:pass
 else:raise AssertionError('Changed digit admitted')
 pb.matrix_basis=old;bpy.context.view_layer.update();tests.append({'name':'Changed native finger refused','passed':True});assert gate.check()['passes_enclosure_gate']
assert hashlib.file_digest(C.open('rb'),'sha256').hexdigest()==b['candidate_sha256']
(O/'rigid_regression_c.json').write_text(json.dumps({'state':'ACTUAL_RAW_RED_RIGID_GRASP_GREEN','candidate_sha256':b['candidate_sha256'],'tests':tests,'source_scene_saved':False,'coverage_limit':'Rigid grasp only. New articulated finger/weapon motion must use a new complete fit audit; this gate refuses it.'},indent=2)+'\n');print('RIGID_GRASP_REGRESSION_COMPLETE',len(tests),flush=True)
