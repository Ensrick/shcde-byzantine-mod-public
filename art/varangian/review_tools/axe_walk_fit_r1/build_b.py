"""Apply the smallest clear calibrated arm fit to the preserved candidate A."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from arm_fit import outward
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256'];study=json.loads((S/'arm_study_b.json').read_text())
selected=min(r['angle_deg'] for r in study['rows'] if not r['failures']);assert selected==10
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=rig.animation_data.action;qs=[];previous=None;sample=[]
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();outward(rig,selected);b=rig.pose.bones['upperarm_l'];q=b.rotation_quaternion.copy();q.make_compatible(previous or q);previous=q.copy();qs.append(list(q));sample.append(dict(frame=f,shoulder=list(b.head),elbow=list(rig.pose.bones['lowerarm_l'].head),wrist=list(rig.pose.bones['hand_l'].head)))
action=old.copy();action.name='Varangian axe walk R1 B calibrated whole-arm shield clearance';rig.animation_data.action=action
path='pose.bones["upperarm_l"].rotation_quaternion'
for fc in list(action.fcurves):
    if fc.data_path==path:action.fcurves.remove(fc)
for k in range(4):
    fc=action.fcurves.new(data_path=path,index=k,action_group='Whole left arm clearance10deg');fc.keyframe_points.add(121)
    for i,q in enumerate(qs):p=fc.keyframe_points[i];p.co=(i/2,q[k]);p.interpolation='LINEAR'
    fc.update()
sc.frame_set(0);bpy.context.view_layer.update();candidate=S/'candidate_b.blend';assert not candidate.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
world_allowed=[b.name for b in rig.pose.bones if b.name=='upperarm_l' or any(p.name=='upperarm_l' for p in b.parent_recursive)]
record('manifest_b.json',{**x,'candidate':str(candidate),'candidate_sha256':sha(candidate),'previous_candidate_sha256':x['candidate_sha256'],'allowed_bones':world_allowed,'allowed_local_basis_changes':x['allowed_bones']+['upperarm_l'],'whole_arm_abduction_degrees':selected,'whole_arm_fit_samples':sample,'axis':'Rest-to-pose spine orientation transports character forward(0,-1,0); native spine localY is not character forward.','changed':x['changed']+' Plus10degree whole upper-arm abduction; forearm/wrist/digit local bases remain as accepted, body/legs/right arm/axe/cloak unchanged.'})
print('AXE_WALK_B_SAVED',sha(candidate),flush=True)
