import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,review as r,carry
r.HERE=HERE
(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'stance_r1/Sentinel_Carry_R1.blend'))
cfg,cam=r.setup();posing=r.unit.Posing();r.team(cfg,(.68,.055,.04))
rig=posing.rig;ctx=carry.b1.Ctx();report={}
def record(label):
    report[label]={s:{n:{'head':list(rig.pose.bones[n+'_'+s].head),'matrix':list(map(list,rig.pose.bones[n+'_'+s].matrix)),'basis':list(map(list,rig.pose.bones[n+'_'+s].matrix_basis))} for n in ['clavicle','upperarm','lowerarm','hand']} for s in 'lr'}
    for suffix,angle in [('front',0),('side',90),('threequarter',45)]:
        cam.data.ortho_scale=2.12;target=Vector((0,0,.95));cam.location=(0,-8,3.9);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();r.render(label+'_'+suffix,angle)
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith('Sentinel_'):o.hide_render=True
    cam.data.ortho_scale=1.03;target=Vector((0,0,1.13));cam.location=(0,-8,1.4);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=640
    for suffix,angle in [('front',0),('side',90),('threequarter',45)]:r.render(label+'_bare_'+suffix,angle)
    bpy.context.scene.render.resolution_x=360;bpy.context.scene.render.resolution_y=440
for block,label in [('walk','rejected_walk'),('idle','standing_idle'),('rest','standing_rest')]:
    if block=='walk':r.unit.ACTIONS[block]=('Sentinel_Walk_Carry_R1',None,None)
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    posing.pose(block,0 if block=='walk' else 1,False);record(label)
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
ref,first,last=ctx.retarget('UAL1','Idle_Loop');carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(first)
for n,q in ctx.finger_pose.items():rig.pose.bones[n].rotation_quaternion=q
bpy.context.view_layer.update();record('human_idle_reference')
report['reference']={'source':str(c.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'sha256':c.sha(c.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'clip':'Idle_Loop','author':'Quaternius','license':'CC0','retargeted':True,'use':'Diagnose full arm chain and roll; original finger poses kept.'}
(HERE/'probe.json').write_text(json.dumps(report,indent=2));print('## saved idle and arm-chain diagnostics',flush=True)
