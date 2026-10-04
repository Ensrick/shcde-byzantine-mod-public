"""Continuous connected draw-arm motion over the accepted R65 equipment replay.

Source checkpoints are poses, not a human motion donor. Right arm only; native
source fists remain unchanged. Never smooth independent hand translations.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_unroll_r65 as old
c=old.c;base=old.base
OUT=HERE.parents[1]/'review/draw_arm_r66'
NAMES=('upperarm_r','lowerarm_r','hand_r')
KEYS=(1,4,9,20,21,24,32)

def physical(p):
    wrist=p.head('hand_r');knuckles=[p.head(n+'_01_r') for n in ('index','middle','ring','pinky')]
    return (sum(knuckles,Vector())/4-wrist).normalized()

def setup():
    s=old.setup();s['diagnosis']=json.loads((OUT/'diagnosis.json').read_text())
    s['cal']=c.fit.audit.calibration(base.br.Pose(s['stage'].sc.rig).fk({}),'r')
    return s

def smooth(t):return t*t*(3-2*t)

def fit_target(s,p,target,pole):
    p=p.clone();up,lo,ha=NAMES;sh=p.head(up);l1=p.length[up];l2=p.length[lo]
    d=target.translation-sh;dist=min(d.length,l1+l2-.002);u=d.normalized()
    g=(pole-u*pole.dot(u)).normalized();a=(l1*l1+dist*dist-l2*l2)/(2*dist)
    el=sh+u*a+g*math.sqrt(max(0,l1*l1-a*a));wr=sh+u*dist
    yu=(el-sh).normalized();yl=(wr-el).normalized();h=yu.cross(yl).normalized()
    for n,y,local_h in ((up,yu,s['cal']['hinge_upper']),(lo,yl,s['cal']['hinge_lower'])):
        rot=c.fit.axes(y,h)@c.fit.axes(Vector((0,1,0)),local_h).inverted()
        p.set(n,Matrix.Translation(p.head(n))@rot.to_4x4())
    p.set(ha,Matrix.Translation(p.head(ha))@target.to_3x3().to_4x4())
    return p

def connected(s,source,phase):
    basis=source.basis();keys={}
    for k in KEYS:
        b={**basis,**{n:Matrix(s['diagnosis']['checks'][k-1]['basis'][n]) for n in NAMES}}
        p=base.br.Pose(s['stage'].sc.rig).fk(b)
        # Reuse the relaxed wrist for retrieval and the nocking wrist throughout
        # drawing/release. The source independently rolled the wrist ~180 deg.
        # Refit the complete arm so the real palm, especially full draw, stays
        # at its existing target after this orientation correction.
        if k in (4,20,21,24):
            palm=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
            pole=p.head('lowerarm_r')-p.head('upperarm_r')
            donor=1 if k==4 else 9
            b['hand_r']=Matrix(s['diagnosis']['checks'][donor-1]['basis']['hand_r'])
            q=base.br.Pose(s['stage'].sc.rig).fk(b).m['hand_r'].to_3x3()
            target=Matrix.Translation(palm-q@s['stage'].sc.grip['r']['socket'].translation)@q.to_4x4()
            p=fit_target(s,p,target,pole)
        keys[k]={n:p.basis([n])[n].to_quaternion() for n in NAMES}
    if phase==32:a=b=32;t=0
    else:
        a,b=next((a,b) for a,b in zip(KEYS,KEYS[1:]) if a<=phase<=b)
        t=smooth((phase-a)/(b-a))
    for n in NAMES:basis[n]=keys[a][n].slerp(keys[b][n],t).to_matrix().to_4x4()
    p=base.br.Pose(s['stage'].sc.rig).fk(basis)
    return fit_target(s,p,p.m['hand_r'],p.head('lowerarm_r')-p.head('upperarm_r'))

def apply(s,i,rows):
    f=c.r62.restore(s,c.old.apply(s,i),rows[i]);source=f['pose'];p=connected(s,source,i+1)
    old_nock=f['nock'].copy()
    f={**f,'pose':p};palm=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
    if 9<=i+1<=21:
        f['nock']=palm;f['arrow']=c.old.prior.shot.ba.br_frame(palm,f['bow_m'].to_3x3()@Vector((0,1,0)))
    elif f['arrow'] is not None:
        # Extract tip-down, then bring the arrow toward the bow's shooting axis.
        # Do not multiply the old independently rolling hand/arrow transforms.
        down=-s['stage'].kit['quiver'].matrix_world.to_3x3().col[2].normalized()
        aim=(f['bow_m'].to_3x3()@Vector((0,1,0))).normalized()
        q=Quaternion().slerp(down.rotation_difference(aim),smooth((i+1-5)/3))
        f['arrow']=c.old.prior.shot.ba.br_frame(palm,q@down)
    c.fit.apply_frame(s,f);r=s['flex'].apply(f);bpy.context.view_layer.update()
    r.update(c.fit.audit.measure(p,s['cal'],'r'))
    r['physical_wrist_bend_deg']=math.degrees(physical(p).angle((p.head('hand_r')-p.head('lowerarm_r')).normalized()))
    protected=[n for n in p.order if n not in p.subtree('upperarm_r')]
    r['protected_pose_matrix_error']=max(float(np.abs(np.array(p.m[n])-np.array(source.m[n])).max()) for n in protected)
    assert r['protected_pose_matrix_error']<3e-6
    r['palm_nock_error_m']=(palm-f['nock']).length if 9<=i+1<=21 else None
    r['accepted_full_draw_nock_error_m']=(palm-old_nock).length if i+1 in (20,21) else None
    if i+1 in (20,21):assert r['accepted_full_draw_nock_error_m']<3e-6
    r['bone_length_error_m']=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in (('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')))
    return f,r
