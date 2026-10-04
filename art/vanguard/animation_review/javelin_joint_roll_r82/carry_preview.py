"""Neutral loop endpoints from the existing lowering plane; no model edits."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];OUT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r82');OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate')]
import common as h
m=json.loads((HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;ctx=SimpleNamespace(rig=rig);rest=h.b2.arm_rest(rig,'r');socket=Matrix(m['overhand_socket_hand_local'])
h.c.ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(75);bpy.context.view_layer.update()
chest=ps['spine_03'].matrix.to_3x3().normalized();up=chest.inverted()@ps['upperarm_r'].matrix.to_3x3().normalized()
bpy.context.scene.frame_set(1);bpy.context.view_layer.update();base={n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()};rig.animation_data_clear()
R=ps['spine_03'].matrix.to_3x3().normalized()@up
hinge=R@rest['up_local'].col[1];f=Quaternion(hinge,math.radians(75))@R.col[1]
lo=h.b2._basis(f,hinge)@rest['lo_local'].transposed()@Quaternion(Vector((0,1,0)),math.radians(45)).to_matrix()
hand=lo@Matrix(rest['C'].tolist());h.b2.apply_arm(ctx,'r',{'r_up':h.b2._np(R),'r_lo':h.b2._np(lo),'hand_rot':h.b2._np(hand)})
jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear();jav.hide_render=False;jav.matrix_world=rig.matrix_world@ps['hand_r'].matrix@socket;bpy.context.view_layer.update()
print('## neutral carry shaft axis',list(jav.matrix_world.to_3x3().col[2].normalized()),'grip',list(jav.matrix_world.translation),flush=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'carry_preview.blend'),compress=True)
