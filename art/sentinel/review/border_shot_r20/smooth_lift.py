"""Remove a retarget branch change during the donor's three-frame bow lift."""
import importlib.util,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_adapter',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('r20_geometry',HERE/'geometry.py');geom=importlib.util.module_from_spec(sp);sp.loader.exec_module(geom);v=geom.v
sen=a.setup();fs=a.frames(sen);data=json.loads((HERE/'frames.json').read_text());a.write('before_lift_smoothing.json',data)
p=sen.pose0;wr=p.head('hand_l');el=p.head('lowerarm_l');mcp=sum((p.head(n+'_01_l') for n in ('index','middle','ring','pinky')),Vector())/4
rest=p.m['hand_l'].to_quaternion();sen.grip['l']['straight']=rest.inverted()@(mcp-wr).rotation_difference((wr-el).normalized())@rest
grip=fs[20]['pose'].m['hand_l'].inverted()@fs[20]['bow'];sel=v.c.regions(sen);perm=v.seam_permissions(sen)
ba=fs[5]['pose'].basis();bb=fs[8]['pose'].basis();receipts=[]
for f in fs[6:8]:
    basis=f['pose'].basis();t=a.bs.smooth((f['phase']-6)/3)
    for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r'):basis[n]=a.bs.blend(ba[n],bb[n],t)
    pose=a.br.Pose(sen.rig).fk(basis)
    pose.set('hand_l',pose.m['lowerarm_l']@pose.rel['hand_l']@sen.grip['l']['straight'].to_matrix().to_4x4())
    pose.set('hand_r',pose.m['lowerarm_r']@pose.rel['hand_r']@sen.grip['r']['straight'].to_matrix().to_4x4())
    sen.apply(pose);checks=v.check(sen,sel,perm)[0]
    total=sum(sum(x['surface_pairs'].values())+sum(x['contained_points'].values()) for x in checks.values())
    assert total==0,(f['phase'],checks)
    f['pose']=pose;f['basis']=pose.basis();f['bow']=pose.m['hand_l']@grip
    f['rep']['lift']='Connected upper/lower-arm local quaternion lift; wrist uses the unchanged natural relative frame'
    f.update(sen.props(pose,f['spec'],f['bow'],None,{},0));receipts.append({'phase':f['phase'],'actual_geometry':checks,'joints':v.joint_report(sen,pose)})
data['frames']=[{k:a.shot.plain(value) for k,value in f.items() if k!='pose'} for f in fs]
for f in fs:
    phase=f['phase']
    if 5<=phase<=8:
        fist=(f['pose'].m['hand_r']@sen.sock_r).translation
        down=-sen.quiver_frame(f['pose']).to_3x3().col[2].normalized()
        loaded=fs[8];aim=(loaded['bow']@sen.arrow_pass-(loaded['pose'].m['hand_r']@sen.sock_r).translation).normalized()
        t=0 if phase<=6 else a.bs.smooth((phase-6)/3)
        direction=down.slerp(aim,t).normalized()
        f['arrow']=a.bs.frame_z(fist-direction*.05,direction,a.bs.ARROW_ROLL,a.bs.UP)
data['frames']=[{k:a.shot.plain(value) for k,value in f.items() if k!='pose'} for f in fs]
a.write('frames.json',data);a.write('lift_smoothing.json',{'frames':receipts,'coverage':'Two loaded-lift transitions only; source torso/head/timing and all other phases retained.'})
print('## Connected lift corrected',flush=True)
