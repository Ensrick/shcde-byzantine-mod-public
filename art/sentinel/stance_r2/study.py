import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,review as r,carry
r.HERE=HERE
(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
cfg,cam=r.setup();posing=r.unit.Posing();ctx=carry.b1.Ctx();rig=ctx.rig
ref,first,last=ctx.retarget('UAL1','Idle_Loop');carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(first)
def torso():
    t=carry.b2.torso_frame(ctx);return Matrix((t['lat'],t['dep'],t['axis'])).transposed()
reference_torso=torso();reference={n:rig.pose.bones[n].matrix.to_3x3().copy() for n in carry.ARMS+['clavicle_l','clavicle_r']}
posing.pose('rest',12,False);base={p.name:p.matrix_basis.copy() for p in rig.pose.bones};fingers={n:rig.pose.bones[n].rotation_quaternion.copy() for n in carry.b1.FINGERS}
carry.b1.ac.play(rig,None) if False else ctx.detach()
for n,m in base.items():rig.pose.bones[n].matrix_basis=m
bpy.context.view_layer.update();dest=torso();delta=dest@reference_torso.inverted()
p=carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r']:
    p.set(n,Matrix.Translation(p.head(n))@(delta@reference[n]).to_4x4())
for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
for n,q in fingers.items():rig.pose.bones[n].rotation_quaternion=q
bpy.context.view_layer.update();r.team(cfg,(.68,.055,.04))
# Switch from the path-animated rest prop to the existing bone-parented carry.
posing.show(r.unit.LOW)
def views(label,bare=False):
    if bare:
        for o in bpy.data.objects:
            if o.type=='MESH' and o.name.startswith('Sentinel_'):o.hide_render=True
    cam.data.ortho_scale=2.12 if not bare else 1.1;target=Vector((0,0,.95 if not bare else 1.07));cam.location=(0,-8,3.9 if not bare else 1.45);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=360 if not bare else 640;bpy.context.scene.render.resolution_y=440 if not bare else 640
    for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:r.render(label+'_'+suffix,a)
views('standing_source_arms');views('standing_source_arms_bare',True)
original={n:list(q) for n,q in fingers.items()}
for n in fingers:rig.pose.bones[n].rotation_quaternion=Quaternion()
bpy.context.view_layer.update();views('standing_identity_fingers_bare',True)
(HERE/'study.json').write_text(json.dumps({'finger_rotations':original,'reference':json.loads((HERE/'probe.json').read_text())['reference'],'arm_joints':{s:{n:list(rig.pose.bones[n+'_'+s].head) for n in ['upperarm','lowerarm','hand']} for s in 'lr'}},indent=2));print('## static source-chain and finger comparison done',flush=True)
