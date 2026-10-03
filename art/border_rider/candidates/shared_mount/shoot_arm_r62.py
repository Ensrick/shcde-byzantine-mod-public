"""Isolated bow-arm correction; preserve source geometry, equipment and fingers."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_shield_r57 as old
import arm_joint_audit_r44 as audit
base=old.base
OUT=base.ART/'border_rider/review/shoot_arm_r62'

def physical_hand(p):
    w=p.head('hand_l');points=[p.head(n+'_01_l') for n in ('index','middle','ring','pinky')]
    y=(sum(points,Vector())/4-w).normalized();x=points[0]-points[-1];x=(x-y*x.dot(y)).normalized()
    return Matrix((x,y,x.cross(y))).transposed()

def axes(y,h):
    y=y.normalized();h=(h-y*h.dot(y)).normalized()
    return Matrix((h,y,h.cross(y))).transposed()

def fit_arm(original,target,pole,cal):
    p=original.clone();up,lo,ha='upperarm_l','lowerarm_l','hand_l'
    shoulder=p.head(up);l1=p.length[up];l2=p.length[lo]
    d=target.translation-shoulder;dist=min(d.length,l1+l2-.002);u=d.normalized()
    g=pole-u*pole.dot(u);g.normalize()
    along=(l1*l1+dist*dist-l2*l2)/(2*dist)
    elbow=shoulder+u*along+g*math.sqrt(max(0,l1*l1-along*along));wrist=shoulder+u*dist
    yu=(elbow-shoulder).normalized();yl=(wrist-elbow).normalized();h=yu.cross(yl).normalized()
    # The source hinge is 55.8 degrees away from bone local X. Map the actual
    # human-authored rest hinge, never assume an arbitrary Blender axis.
    for n,y,local_h in ((up,yu,cal['hinge_upper']),(lo,yl,cal['hinge_lower'])):
        rot=axes(y,h)@axes(Vector((0,1,0)),local_h).inverted()
        p.set(n,Matrix.Translation(p.head(n))@rot.to_4x4())
    p.set(ha,Matrix.Translation(p.head(ha))@target.to_3x3().to_4x4())
    return p

def corrected(s,frame,cal,previous=None):
    original=frame['pose'];socket=s['rest']['pose'].m['hand_l'].inverted()@s['rest']['bow_m']
    chest=original.m['spine_03'].to_3x3()@base.br.Pose(s['stage'].sc.rig).fk({}).m['spine_03'].to_3x3().inverted()
    guide=chest@Vector((.35,.15,-.65))
    choices=[]
    for roll in range(-180,181,10):
      target=frame['bow_m']@Matrix.Rotation(math.radians(roll),4,'Z')@socket.inverted()
      axis=(target.translation-original.head('upperarm_l')).normalized()
      for deg in range(-160,161,4):
        p=fit_arm(original,target,Quaternion(axis,math.radians(deg))@guide,cal)
        fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized();ph=physical_hand(p)
        physical_bend=math.degrees(ph.col[1].angle(fore))
        ref=p.m['lowerarm_l'].to_3x3()@cal['radial_lower']
        ref=(ref-fore*ref.dot(fore)).normalized();radial=ph.col[0];radial=(radial-fore*radial.dot(fore)).normalized()
        twist=math.degrees(math.atan2(fore.dot(ref.cross(radial)),ref.dot(radial)))
        sh=p.head('upperarm_l');wr=p.head('hand_l');el=p.head('lowerarm_l')
        height=el.z-(sh.z+(wr.z-sh.z)*p.length['upperarm_l']/(p.length['upperarm_l']+p.length['lowerarm_l']))
        if physical_bend>30 or abs(twist)>70 or height>.060:continue
        cost=physical_bend*.15+abs(twist)*.04+abs(deg)*.006+max(0,height)*100
        choices.append(dict(cost=cost,pole_deg=deg,grip_roll_deg=roll,pose=p,physical_wrist_bend_deg=physical_bend,physical_wrist_twist_deg=twist))
    if not choices:raise RuntimeError('No admissible full-chain solution at phase '+str(frame['p']))
    # Retain a variety of elbow guides, not only several almost identical minima.
    bypole={}
    for c in choices:
        key=c['pole_deg']//8
        if key not in bypole or c['cost']<bypole[key]['cost']:bypole[key]=c
    return sorted(bypole.values(),key=lambda c:c['cost'])[:32]

def choose_path(options):
    start=options[0][0];options[0]=[start];options[-1]=[next(c for c in options[-1] if c['pole_deg']==start['pole_deg'] and c['grip_roll_deg']==start['grip_roll_deg'])]
    costs=[start['cost']];links=[]
    for i in range(1,len(options)):
        new=[];parents=[]
        for c in options[i]:
            vals=[]
            for k,b in enumerate(options[i-1]):
                delta=sum(math.degrees(c['pose'].m[n].to_quaternion().rotation_difference(b['pose'].m[n].to_quaternion()).angle)**2 for n in ('upperarm_l','lowerarm_l','hand_l'))
                vals.append(costs[k]+c['cost']+delta*.007+(c['grip_roll_deg']-b['grip_roll_deg'])**2*.008)
            k=min(range(len(vals)),key=lambda k:vals[k]);new.append(vals[k]);parents.append(k)
        links.append(parents);costs=new
    index=min(range(len(costs)),key=lambda k:costs[k]);chosen=[options[-1][index]]
    for i in range(len(options)-2,-1,-1):index=links[i][index];chosen.append(options[i][index])
    return list(reversed(chosen))

def apply_frame(s,f):
    stage=s['stage'];old.prior.r23.apply(stage,f,True)
    old.prior.reins.apply(s['gear'],stage,base,{**f,'pose':s['rest']['pose']})
    stage.kit['bow_string'].hide_render=True
    s['shield'].matrix_basis=stage.sc.rig.matrix_world@f['pose'].m['lowerarm_l']@s['mount']
    base.br.replace_mesh(s['string'],base.warrior.string_path_mesh(f['bow_m'],f['nock']))
    s['arrow'].hide_render=f.get('arrow') is None
    if f.get('arrow') is not None:s['arrow'].matrix_basis=f['arrow']
    for n in ('BR_Chi_Rho_Shield_Arm','BR_Chi_Rho_Shield_Saddle'):
        if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
    bpy.context.view_layer.update()

def probe():
    OUT.mkdir(parents=True,exist_ok=True);s=old.setup();p0=base.br.Pose(s['stage'].sc.rig).fk({});cal=audit.calibration(p0,'l')
    cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@physical_hand(p0).col[0]
    rows=[];originals=[];options=[];frames=[];anchor_ids=[]
    for i in range(32):
        f=old.apply(s,i);up=s['upper'][i];carry=f['pose'].m['spine_03']@up['pose'].m['spine_03'].inverted();f.update(nock=carry@up['nock'],arrow=carry@up['arrow'] if up['arrow'] is not None else None)
        f['p']=i+1;originals.append(f)
        if i+1 in list(range(1,7))+list(range(12,25))+[32]:
            options.append(corrected(s,f,cal));anchor_ids.append(i)
            print('## R62 admissible',i+1,len(options[-1]),flush=True)
    path=choose_path(options)
    chosen=dict(zip(anchor_ids,path));socket=s['rest']['pose'].m['hand_l'].inverted()@s['rest']['bow_m']
    for i,f in enumerate(originals):
        if i in chosen:c=chosen[i];p=c['pose'];bow=f['bow_m']
        else:
            a,b=(5,11) if i<11 else (23,31);w=old.prior.shot.ba.smooth((i-a)/(b-a))
            qa,qb=chosen[a],chosen[b];basis=f['pose'].basis()
            for n in ('upperarm_l','lowerarm_l','hand_l'):
                basis[n]=qa['pose'].basis([n])[n].to_quaternion().slerp(qb['pose'].basis([n])[n].to_quaternion(),w).to_matrix().to_4x4()
            p=base.br.Pose(s['stage'].sc.rig).fk(basis)
            roll=qa['grip_roll_deg']*(1-w)+qb['grip_roll_deg']*w
            bow=p.m['hand_l']@socket@Matrix.Rotation(math.radians(-roll),4,'Z')
            fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized();ph=physical_hand(p);ref=p.m['lowerarm_l'].to_3x3()@cal['radial_lower'];ref=(ref-fore*ref.dot(fore)).normalized();rad=(ph.col[0]-fore*ph.col[0].dot(fore)).normalized()
            c=dict(pole_deg=None,grip_roll_deg=roll,physical_wrist_bend_deg=math.degrees(ph.col[1].angle(fore)),physical_wrist_twist_deg=math.degrees(math.atan2(fore.dot(ref.cross(rad)),ref.dot(rad))),transition='Whole connected chain between corrected anchors')
        r={k:v for k,v in c.items() if k not in ('pose','cost')};r.update(audit.measure(p,cal,'l'))
        for n in f['pose'].order:
            if n not in p.subtree('upperarm_l'):assert np.allclose(np.array(p.m[n]),np.array(f['pose'].m[n]),atol=3e-6),n
        for n in old.prior.source.digits(p,'l'):assert np.allclose(np.array(p.basis([n])[n]),np.eye(4),atol=4e-6),n
        arrow=f['arrow']
        if arrow is not None and i not in chosen:
            direction=(bow.translation-arrow.translation).normalized();arrow=old.prior.shot.ba.br_frame(arrow.translation,direction)
        frames.append({**f,'pose':p,'bow_m':bow,'arrow':arrow});rows.append(dict(phase=i+1,bow_matrix=list(map(list,bow)),arrow_matrix=list(map(list,arrow)) if arrow is not None else None,**r))
        print('## R62 fitted',i+1,r['pole_deg'],r['grip_roll_deg'],round(r['physical_wrist_bend_deg'],2),round(r['physical_wrist_twist_deg'],2),round(r['hinge_plane_error_deg'],2),flush=True)
    (OUT/'fit_probe.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    if '--solve-only' in sys.argv:return
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    cam=base.hc.gk.ensure_camera('R62_Actual_Bow_Arm')
    for i in (0,8,20,27,31):
        apply_frame(s,frames[i])
        for name,d in [('front',(0,1,-.12)),('side',(-1,0,-.12)),('quarter',(-1,1,-.16))]:
            base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
            dest=OUT/'_probe'/name/f'{i+1:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(512,512))

def main():
    OUT.mkdir(parents=True,exist_ok=True);s=old.setup();p0=base.br.Pose(s['stage'].sc.rig).fk({});cal=audit.calibration(p0,'l')
    rows=[]
    for i in range(32):
        f=old.apply(s,i);p=f['pose'];r=audit.measure(p,cal,'l')
        r.update(phase=i+1,shoulder=list(p.head('upperarm_l')),elbow=list(p.head('lowerarm_l')),wrist=list(p.head('hand_l')),palm=list(physical_hand(p).col[2]))
        rows.append(r)
    data=dict(source_scene=str(old.prior.source.REFERENCE),source_sha256=base.sha(old.prior.source.REFERENCE),
        calibration={k:list(v) if isinstance(v,Vector) else v for k,v in cal.items()},frames=rows,
        scope='Read-only audit of author-rejected R61/R57 left arm; no rig or model changes')
    (OUT/'rejected_audit.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('## R62 source hinge',data['calibration'],flush=True)
    for r in rows:
        if r['phase'] in (1,6,9,16,21,22,28,32):print('## R62 rejected',json.dumps(r),flush=True)
if __name__=='__main__':main() if '--audit' in sys.argv else probe()
