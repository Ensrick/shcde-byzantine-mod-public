"""Left-shoulder descending cut, native humerus controls and bounded torso turn."""
import inspect
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL.parent/'whole_arm_overhead_r37'))
from arm_drive import *

SOURCE=Path('D:/CodexArtProjects/hospitaller-whole-arm-r37/body_b/inspection_precloth.blend')
SOURCE_SHA='f596a2ea81711d9c3f8cdf9972c49b54d89f7b0ccc5bb0aac01edd44261debb1'
PROJECT=Path('D:/CodexArtProjects/hospitaller-diagonal-left-r38')
BODY_CHANGES=['RightShoulder','Spine','Spine1','Spine2','Head']
native_choices=choices
sampling=inspect.getsource(native_choices)
assert sampling.count('for bend in (0.,10.,20.,30.):')==1
sampling=sampling.replace('def choices(', 'def dense_choices(',1).replace(
    'for bend in (0.,10.,20.,30.):','for bend in (0.,5.,10.,15.,20.,25.,30.):')
exec(compile(sampling,str(LOCAL/'diagonal.py'),'exec'),globals())


def choices(solver,shoulder,u,orientation):
    rows=dense_choices(solver,shoulder,u,orientation)
    phase=bpy.context.scene.frame_current_final
    cap=20. if 133.<=phase<=149. else 30.
    solver.counts['action_wrist_cap']=cap
    return [row for row in rows if row['wrist_bend']<=cap]


def setup():
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for modifier in obj.modifiers:
            if modifier.type in ('CLOTH','COLLISION'):
                modifier.show_viewport=modifier.show_render=False
        if obj.type=='MESH' and any(word in obj.name.lower() for word in ('cloak','mantle','cape')):
            obj.hide_viewport=obj.hide_render=True
    frame(START)
    rig=bpy.data.objects['Templar']
    guard=WristGuard(rig)
    solver=OverheadArm(rig,guard)
    initial=pose(rig)
    shoulder=fit.position(rig,solver.up)
    controls=dict(ready_elbow=fit.position(rig,solver.lo)-shoulder,
        ready_orientation=fit.world(rig,solver.hand).to_quaternion(),flat=solver.flat.copy(),
        clavicle=solver.clavicle.rotation_quaternion.copy())
    return rig,guard,solver,controls,initial


def source_clock(f): return float(f)


def body_pose(rig,solver,controls,f):
    frame(f)
    solver.clavicle.rotation_quaternion=controls['clavicle']
    fit.update()
    if f<=HIGH: yaw=25*smooth((f-START)/(HIGH-START))
    elif f<=HIT: yaw=25-40*smooth((f-HIGH)/(HIT-HIGH))
    else: yaw=-15*(1-smooth((f-HIT)/(END-HIT)))
    head=rig.pose.bones[P+'Head']
    original_head=fit.world(rig,head).to_quaternion()
    for name in ('Spine','Spine1','Spine2'):
        bone=rig.pose.bones[P+name]
        fit.set_rotation(rig,bone,Quaternion((0,0,1),math.radians(yaw/3))@fit.world(rig,bone).to_quaternion())
        fit.update()
    fit.set_rotation(rig,head,Quaternion((0,0,1),math.radians(yaw*.3))@original_head)
    fit.update()


def arm_controls(rig,solver,controls,f):
    shoulder=fit.position(rig,solver.up)
    ready=controls['ready_elbow'].normalized()
    high=Vector((.15,-.90,.41)).normalized()
    low=Vector((-.55,.10,-.83)).normalized()
    plane=Quaternion((0,1,0),math.radians(40))
    qhigh=plane@Quaternion((1,0,0),math.radians(-130))@controls['flat']
    qlow=plane@Quaternion((1,0,0),math.radians(35))@controls['flat']
    if f<=HIGH:
        t=smooth((f-START)/(HIGH-START))
        u=direction_between(ready,high,t)
        q=controls['ready_orientation'].slerp(qhigh,t)
    elif f<=HIT:
        t=smooth((f-HIGH)/(HIT-HIGH))
        u=bezier(high,Vector((.20,-1.,.35)),Vector((-.75,-1.,-.5)),low,t).normalized()
        q=qhigh.slerp(qlow,t)
    else:
        t=smooth((f-HIT)/(END-HIT))
        u=direction_between(low,ready,t)
        q=qlow.slerp(controls['ready_orientation'],t)
    return shoulder,u.normalized(),q
