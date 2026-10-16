"""Guarded overhead weapon controls on the approved stepping body, no remount."""
import inspect
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'icon_thrust_r33'))
from straight import *

SOURCE=Path('D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project/body_t/inspection_precloth.blend')
SOURCE_SHA='8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54'
PROJECT=Path('D:/CodexArtProjects/hospitaller-overhead-r36')
START,HIGH,HIT,END=121.,145.,161.,197.

code=inspect.getsource(NormalThrust)
before="if not -.08<=outward<=.50 or b.z>a.z+.08:"
assert code.count(before)==1
code=code.replace('class NormalThrust:', 'class OverheadArm:').replace(before,"if not -.08<=outward<=.65 or b.z>a.z+.75:")
assert code.count('abs(upper_turn)<=74.8')==1
code=code.replace('abs(upper_turn)<=74.8','abs(upper_turn)<=72.8')
exec(compile(code,str(HERE/'motion.py'),'exec'),globals())

def source_clock(f):
    if f<=HIGH:
        return 121+22.5*max(0.,f-START)/(HIGH-START)
    if f<=HIT:
        return 143.5+13.5*(f-HIGH)/(HIT-HIGH)
    return min(193.,157+(f-HIT))

def bezier(a,b,c,d,t):
    return a*(1-t)**3+b*3*(1-t)**2*t+c*3*(1-t)*t*t+d*t**3

def setup():
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for modifier in obj.modifiers:
            if modifier.type in ('CLOTH','COLLISION'):
                modifier.show_viewport=modifier.show_render=False
        if obj.type=='MESH' and any(word in obj.name.lower() for word in ('cloak','mantle','cape')):
            obj.hide_viewport=True
            obj.hide_render=True
    frame(START)
    rig=bpy.data.objects['Templar']
    guard=WristGuard(rig)
    solver=OverheadArm(rig,guard)
    initial=pose(rig)
    shoulder=fit.position(rig,solver.up)
    controls=dict(ready=fit.position(rig,solver.hand)-shoulder,
        ready_orientation=fit.world(rig,solver.hand).to_quaternion(),flat=solver.flat.copy(),
        clavicle=solver.clavicle.rotation_quaternion.copy(),
        high=Vector((-.45,-.28,.80)),finish=Vector((-.45,-.20,-1.05)),
        ready_elbow=fit.position(rig,solver.lo)-shoulder)
    return rig,guard,solver,controls,initial

def body_pose(rig,solver,controls,f):
    frame(source_clock(f))
    solver.clavicle.rotation_quaternion=controls['clavicle']
    fit.update()

def target(f,controls,rig,solver):
    shoulder=fit.position(rig,solver.up)
    high_q=Quaternion((1,0,0),math.radians(-130))@controls['flat']
    finish_q=Quaternion((1,0,0),math.radians(35))@controls['flat']
    if f<=HIGH:
        t=smooth((f-START)/(HIGH-START))
        offset=bezier(controls['ready'],Vector((-.70,-.85,-.50)),Vector((-.65,-.70,.75)),controls['high'],t)
        orientation=controls['ready_orientation'].slerp(high_q,t)
        guide=controls['ready_elbow'].lerp(Vector((-.55,.12,.30)),t)
    elif f<=HIT:
        t=smooth((f-HIGH)/(HIT-HIGH))
        offset=bezier(controls['high'],Vector((-.55,-.5,.90)),Vector((-.30,-1.10,-.55)),controls['finish'],t)
        orientation=high_q.slerp(finish_q,t)
        guide=Vector((-.55,.12,.30)).lerp(Vector((-.25,-.2,-.5)),t)
    else:
        t=smooth((f-HIT)/(END-HIT))
        offset=controls['finish'].lerp(controls['ready'],t)
        orientation=finish_q.slerp(controls['ready_orientation'],smooth((f-HIT)/26.))
        guide=Vector((-.25,-.2,-.5)).lerp(controls['ready_elbow'],t)
    return shoulder+offset,orientation,shoulder+guide

def annotate(row,shoulder,point,guide,solver):
    axis=(point-shoulder).normalized()
    distance=(point-shoulder).length
    center=shoulder+axis*((solver.l1**2-solver.l2**2+distance**2)/(2*distance))
    desired=fit.elbow_circle(shoulder,point,solver.l1,solver.l2,guide)
    a,b=(desired-center).normalized(),(Vector(row['elbow'])-center).normalized()
    row['guide_angle']=math.degrees(math.atan2(axis.dot(a.cross(b)),a.dot(b)))
    row['score']+=5*math.radians(row['guide_angle'])**2
    return row

def arm_at(rig,solver,controls,f,selected,step):
    body_pose(rig,solver,controls,f)
    point,orientation,guide=target(f,controls,rig,solver)
    value=(f-START)/step
    lo,hi=math.floor(value+1e-7),math.ceil(value-1e-7)
    t=value-lo
    params={name:(1-t)*selected[lo].get(name,0.)+t*selected[hi].get(name,0.) for name in ('clavicle_roll','turn','guide_angle')}
    solver.clavicle.rotation_quaternion=solver.clavicle.rotation_quaternion@Quaternion((0,1,0),math.radians(params['clavicle_roll']))
    fit.update()
    shoulder=fit.position(rig,solver.up)
    elbow=fit.elbow_circle(shoulder,point,solver.l1,solver.l2,guide)
    axis=(point-shoulder).normalized()
    elbow=shoulder+Quaternion(axis,math.radians(params['guide_angle']))@(elbow-shoulder)
    u,v=(elbow-shoulder).normalized(),(point-elbow).normalized()
    hinge=u.cross(v).normalized()
    uq=(native.frame(hinge,u)@solver.guard.calibration['upper_calibration']).to_quaternion()
    lq=(native.frame(hinge,v)@solver.guard.calibration['lower_calibration']).to_quaternion()
    lq=Quaternion(v,math.radians(params['turn']))@lq
    for bone,q in ((solver.up,uq),(solver.lo,lq),(solver.hand,orientation)):
        fit.set_rotation(rig,bone,q)
    assert (fit.position(rig,solver.hand)-point).length<2e-5
    try:
        anatomy=solver.guard.check()
    except Exception as error:
        raise AssertionError(('Native overhead interpolation',f,params,str(error))) from error
    return dict(frame=f,source=source_clock(f),target=list(point),orientation=list(orientation),guide=list(guide),anatomy=anatomy)

def continuous_path(banks,step):
    cost=np.array([row['score']*.002 for row in banks[0]])
    parents=[None]
    old=np.array([row['rotations'] for row in banks[0]],dtype=np.float64)
    old/=np.linalg.norm(old,axis=2,keepdims=True)
    for i,bank in enumerate(banks[1:],1):
        current=np.array([row['rotations'] for row in bank],dtype=np.float64)
        current/=np.linalg.norm(current,axis=2,keepdims=True)
        angles=2*np.arccos(np.clip(np.abs(np.einsum('nkj,mkj->nmk',current,old)),0,1))
        total=np.sum(angles**2,axis=2)+cost[None,:]
        total[np.max(angles,axis=2)>math.radians(29.8*step)]=np.inf
        parent=np.argmin(total,axis=1)
        cost=total[np.arange(len(bank)),parent]+np.array([row['score']*.002 for row in bank])
        assert np.isfinite(cost).any(),('No native continuous overhead path',START+i*step)
        parents.append(parent)
        old=current
    result=[]
    index=int(np.argmin(cost))
    for i in range(len(banks)-1,-1,-1):
        result.append(banks[i][index])
        if i: index=int(parents[i][index])
    return result[::-1]
