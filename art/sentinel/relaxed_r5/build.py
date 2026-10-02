import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
from mathutils import Vector,Quaternion,Matrix
import grip_enclosure as ge
data=json.loads((c.HERE/'reference.json').read_text());assert json.loads((c.HERE/'selection.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN));rig=bpy.data.objects[c.h.base.RIG]
c.h.carry.b1.ac.play(rig,bpy.data.actions[c.old.ACTION]);bpy.context.scene.frame_set(1)
ctx=c.h.carry.b1.Ctx();ctx.finger_pose={n:Quaternion(q) for n,q in data['finger_pose'].items()}
raw=[{n:(Quaternion(v['q']),Vector(v['loc'])) for n,v in sample.items()} for sample in data['raw']]
ref=raw[c.h.carry.b1.closest_to_mean(raw)];base={n:(q.copy(),loc.copy()) for n,(q,loc) in ref.items()}
# The original upright rest spine is the neutral posture; retain donor leg stance.
for n in ['root','pelvis','spine_01','spine_02','spine_03','neck_01','Head']:base[n]=(Quaternion(),base[n][1])
base=c.h.carry.b1.set_lean(ctx,base,0,gaze_target=0)
c.h.carry.b1.apply_pose(ctx,base)
for attempt in range(4):
    shortages=[]
    for side in 'lr':
        error=c.h.carry.b1.sole_min(ctx,side)-c.h.carry.b1.CONTACT_Z
        foot=rig.pose.bones['foot_'+side];target=rig.matrix_world@foot.head-Vector((0,0,error));rotation=foot.matrix.to_quaternion()
        shortages.append(c.h.carry.b1.solve_leg(ctx,side,target,rotation))
    base=c.h.carry.b1.capture(rig)
    if max(shortages)<.0001:break
    base['pelvis']=(base['pelvis'][0],base['pelvis'][1]+c.h.carry.b1.pelvis_shift(ctx,base,-max(shortages)-.001))
    c.h.carry.b1.apply_pose(ctx,base)
dz=c.h.carry.b1.CONTACT_Z-min(c.h.carry.b1.sole_min(ctx,s) for s in 'lr')
base['pelvis']=(base['pelvis'][0],base['pelvis'][1]+c.h.carry.b1.pelvis_shift(ctx,base,dz))
c.h.carry.b1.apply_pose(ctx,base)
p=c.h.carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones});signs=c.h.carry.br.hinge_signs(c.h.carry.br.Pose(rig).fk({}))
fit=json.loads((c.HERE/'fit.json').read_text()) if (c.HERE/'fit.json').exists() else {'out_l':18,'out_r':22,'forward_l':3,'forward_r':18}
for side,sign in [('l',1),('r',-1)]:
    outward=Vector((sign,0,0));front=Vector((0,-1,0));up=Vector((0,0,1))
    direction=outward*math.sin(math.radians(fit['out_'+side]))+front*math.sin(math.radians(fit['forward_'+side]))-up
    reach=(p.length['upperarm_'+side]+p.length['lowerarm_'+side])*.995
    target=p.head('upperarm_'+side)+direction.normalized()*reach
    c.h.carry.br.hinge_limb(p,'upperarm_'+side,'lowerarm_'+side,target,front+outward*.1,signs['upperarm_'+side])
    rest=ge.hand_rest_frame(rig,side);lo=rig.data.bones['lowerarm_'+side].matrix_local.to_3x3().normalized();ha=rig.data.bones['hand_'+side].matrix_local.to_3x3().normalized()
    straight=rest['forward'].rotation_difference(lo.col[1]).to_matrix()@ha
    p.set('hand_'+side,Matrix.Translation(p.head('hand_'+side))@(p.m['lowerarm_'+side].to_3x3()@lo.inverted()@straight).to_4x4())
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    for n,q in ctx.finger_pose.items():rig.pose.bones[n].rotation_quaternion=q
    bpy.context.view_layer.update();frame=ge.hand_world_frame(rig,side);axis=(rig.matrix_world.to_3x3()@p.axis('lowerarm_'+side,1)).normalized();wanted=(rig.matrix_world.to_3x3()@outward).normalized();current=-frame['palm']
    a=(current-axis*current.dot(axis)).normalized();b=(wanted-axis*wanted.dot(axis)).normalized();roll=math.atan2(axis.dot(a.cross(b)),a.dot(b))
    p.rotate('lowerarm_'+side,Quaternion(p.axis('lowerarm_'+side,1),roll))
if fit.get('right_extra_out') or fit.get('right_extra_forward'):
    away=Vector((-1,0,0));front=Vector((0,-1,0))
    for key,axis,toward in [('right_extra_out',front,away),('right_extra_forward',away,front)]:
        angle=fit.get(key,0);a=math.radians(abs(angle));current=p.axis('upperarm_r',1)
        if (Quaternion(axis,a)@current).dot(toward)<current.dot(toward):a=-a
        if angle<0:a=-a
        p.rotate('upperarm_r',Quaternion(axis,a))
for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
for n,q in ctx.finger_pose.items():rig.pose.bones[n].rotation_quaternion=q
bpy.context.view_layer.update();posture=c.h.carry.b1.capture(rig)
keys={};first=None
for i in range(121):
    donor=c.h.carry.b1.interp(raw,(i%120)/120*(len(raw)-1))
    pose={n:(q.copy(),loc.copy()) for n,(q,loc) in posture.items()}
    for n in ['spine_01','spine_02','spine_03','neck_01','Head']:
        pose[n]=(c.h.carry.b1.ac.layered_rotation(posture[n][0],ref[n][0],donor[n][0],.35),posture[n][1].copy())
    if i==0:first=pose
    if i==120:pose=first
    c.h.carry.b1.apply_pose(ctx,pose)
    for pb in rig.pose.bones:
        path=f'pose.bones["{pb.name}"]'
        for attr in ['rotation_quaternion','location','scale']:
            for j,value in enumerate(getattr(pb,attr)):keys.setdefault((path+'.'+attr,j),[]).extend([i+1,float(value)])
action=c.h.carry.b1.ac.write_keys(c.ACTION,rig,keys);action.use_fake_user=True
library=c.HERE/'relaxed_action.blend';bpy.data.libraries.write(str(library),{action},fake_user=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN))
with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.actions=[c.ACTION]
action=dst.actions[0];action.use_fake_user=True;rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,action);bpy.context.scene.frame_set(1)
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=121;bpy.context.scene.render.fps=30
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE),compress=True)
(c.HERE/'manifest.json').write_text(json.dumps({'source':str(c.SOURCE),'source_sha256':c.h.base.sha(c.SOURCE),'clean_source':str(c.CLEAN),'clean_source_sha256':c.h.base.sha(c.CLEAN),'candidate':str(c.CANDIDATE),'candidate_sha256':c.h.base.sha(c.CANDIDATE),'action':c.ACTION,'frames':[1,121],'preview_duration_seconds':4,'reference':'Quaternius CC0 UAL1 Idle_Loop','reference_sha256':c.h.base.sha(c.h.base.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'fit':fit,'geometry':'clean checkpoint unchanged; gear and leather refit in memory only','status':'pending author review; preview timing not carrier/game timing'},indent=2))
print('## relaxed idle saved',c.CANDIDATE,flush=True)
