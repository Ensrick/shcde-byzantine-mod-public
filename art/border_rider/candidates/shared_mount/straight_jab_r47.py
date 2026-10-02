"""R47: down-aimed, straight travelling low jab; preserve R46 body motion."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_body_jab_r46 as previous
r=previous.r;base=r.base;build=r.build
OLD=r.OUT;OUT=base.ART/'border_rider/review/straight_jab_r47'
ACTION='Border_Rider_Straight_Low_Second_Jab_R47_REVIEW'
FRAMES=49;FPS=24
DIRECTION=Vector((0,-1,-.14)).normalized()
BACK=Vector((-.40,-.10,1.64));REACH=Vector((-.40,-.86,1.64))
READY=Vector((-.40,-.37,1.64))

def anticipation(frame):
    if frame<=7:return r.previous.ease((frame-1)/6)
    if frame>=17:return 0.
    # Match the source donor's extension progress, preserving its body rhythm.
    keys=json.loads((OLD/'build_receipt.json').read_text(encoding='utf-8'))['keys']
    t=4*(frame-7)/10;i=min(3,int(t));w=t-i
    def weight(k):return max(0,min(1,(k['metrics']['grip'][1]-keys[4]['metrics']['grip'][1])/(keys[0]['metrics']['grip'][1]-keys[4]['metrics']['grip'][1])))
    return weight(keys[i])*(1-w)+weight(keys[i+1])*w

def pullback_body(rig,body,frame):
    weight=anticipation(frame)
    if frame<7:extension=0
    elif frame<=17:extension=1-weight
    elif frame<=20:extension=1
    elif frame<=43:extension=1-r.previous.ease((frame-20)/23)
    else:extension=0
    body.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    body.pose(Quaternion(Vector((1,0,0)),math.radians(-12*weight+4*extension)))
    return weight

def receipt():
    old=json.loads((OLD/'build_receipt.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==old['candidate_sha256']
    source=json.loads((build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==r.ACTION
    bpy.context.scene.frame_set(1);body=r.Body(rig)
    body.right_local=Vector(old['body_right_local']);body.forward_local=Vector(old['body_forward_local'])
    arm=Arm(rig,source['setup'],Matrix(old['socket_hand_local']),source['calibration'])
    return old,source,rig,body,arm

def controls_vector(rig,setup):
    names=setup['controls'];rad=180/math.pi
    return np.array([*(v*rad for v in rig.pose.bones[names['Shoulder']].rotation_euler),
        rig.pose.bones[names['Elbow_Hinge']].rotation_euler.x*rad+setup['source_flex_deg'],
        rig.pose.bones[names['Forearm_Twist']].rotation_euler.y*rad,
        rig.pose.bones[names['Wrist']].rotation_euler.x*rad,
        rig.pose.bones[names['Wrist']].rotation_euler.z*rad])

class Arm(r.Arm):
    def __init__(self,*args):
        super().__init__(*args)
        # Use the installed native shoulder limit; do not widen or mute guards.
        self.lo[0]=-60
    def features64(self,v,parent):
        # Optimize in doubles; the saved Blender FK remains the authority. Single
        # precision normalization near active hinge limits can stall small steps.
        def rotation(a):
            x,y,z=np.radians(a);sx,cx=math.sin(x),math.cos(x);sy,cy=math.sin(y),math.cos(y);sz,cz=math.sin(z),math.cos(z)
            m=np.eye(4);m[:3,:3]=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
            return m
        values={'Shoulder':v[:3],'Elbow_Hinge':(v[3]-self.setup['source_flex_deg'],0,0),
                'Forearm_Twist':(0,v[4],0),'Wrist':(v[5],0,v[6])}
        changes={self.setup['controls'][k]:rotation(a) for k,a in values.items()}
        p=np.array(parent,dtype=float);matrices={}
        for n in self.chain:
            p=p@np.array(self.rel[n],dtype=float)@changes.get(n,np.eye(4));matrices[n]=p
        hand=matrices['hand_r'];sock=hand@np.array(self.socket,dtype=float)
        d=sock[:3,2];d=d/np.linalg.norm(d);palm=hand[:3,:3]@np.array(self.palm);palm=palm/np.linalg.norm(palm)
        return matrices,sock[:3,3],d,palm

    def solve(self,target,parent,seed,flex_target,body_right,body_forward):
        target=Vector(target);rest=np.array(seed,float);x=np.clip(rest,self.lo,self.hi)
        target64=np.array(target);direction64=np.array(DIRECTION);right64=np.array(body_right);hinge64=np.array(self.hinge)
        exact=self.features64(x,parent);expected=self.features(x,parent)
        assert np.max(np.abs(exact[1]-np.array(expected[1])))<2e-6,'Double FK differs from native Blender FK'
        assert np.max(np.abs(exact[2]-np.array(expected[2])))<2e-6,'Double shaft differs from native Blender FK'
        def error(v):
            m,p,d,palm=self.features64(v,parent)
            s=m['upperarm_r'][:3,3];e=m['lowerarm_r'][:3,3];u=(e-s)/np.linalg.norm(e-s)
            h=m['upperarm_r'][:3,:3]@hinge64;h=h/np.linalg.norm(h)
            desired=right64-u*np.dot(right64,u);desired=desired/np.linalg.norm(desired);outward=np.dot(e-s,right64)
            return np.r_[(p-target64)*45,(d-direction64)*85,
                (palm-np.array((0,0,-1)))*1.5,max(0,.87+palm[2])*150,
                max(0,math.cos(math.radians(25))-np.dot(h,desired))*120,
                max(0,.060-outward)*150,(v[3]-flex_target)*.009,
                (v-rest)*np.array([.002,.002,.002,.002,.002,.003,.003])]
        best=(float('inf'),x.copy())
        for i in range(240):
            residual=error(x);score=float(residual@residual)
            if score<best[0]:best=(score,x.copy())
            j=r.bounded_jacobian(error,x,self.lo,self.hi,eps=.01)
            gradient=j.T@residual
            free=~(((x<=self.lo+1e-7)&(gradient>0))|((x>=self.hi-1e-7)&(gradient<0)))
            step=np.zeros(7)
            if np.any(free):
                jf=j[:,free];step[free]=np.linalg.solve(jf.T@jf+np.eye(sum(free))*.0007,-gradient[free])
            step*=min(1,5/max(1e-10,float(np.max(np.abs(step)))))
            candidate=x.copy()
            for scale in (1,.5,.25,.1,.03,.01):
                trial=np.clip(x+step*scale,self.lo,self.hi)
                if float(error(trial)@error(trial))<score:candidate=trial;break
            if np.linalg.norm(candidate-x)<.0001:
                # A projected Gauss-Newton direction can depend on a blocked
                # joint. Fall back to feasible descent, never widen its bounds.
                descent=-gradient;descent[~free]=0
                descent*=2/max(1e-10,float(np.max(np.abs(descent))))
                for scale in (1,.5,.25,.1,.03,.01):
                    trial=np.clip(x+descent*scale,self.lo,self.hi)
                    if float(error(trial)@error(trial))<score:candidate=trial;break
            if np.linalg.norm(candidate-x)<.0001:break
            x=candidate
        x=best[1];m,p,d,palm=self.features(x,parent)
        s,e=(m[n].translation for n in ('upperarm_r','lowerarm_r'))
        h=(m['upperarm_r'].to_3x3()@self.hinge).normalized();u=(e-s).normalized()
        desired=(body_right-u*body_right.dot(u)).normalized()
        return x,{'target_error_m':(p-target).length,'grip':list(p),'shaft':list(d),
            'shaft_target_angle_deg':math.degrees(d.angle(DIRECTION)),
            'pitch_deg':math.degrees(math.asin(d.z)),'palm_down_dot':-palm.z,
            'elbow_outward_chest_m':(e-s).dot(body_right),
            'hinge_outward_angle_deg':math.degrees(h.angle(desired)),'score':best[0]}

def probe():
    OUT.mkdir(parents=True,exist_ok=True);old,source,rig,body,arm=receipt();rows=[];original=rig.animation_data.action
    for frame,target,label in ((1,READY,'ready'),(7,BACK,'draw_back'),(12,BACK.lerp(REACH,.5),'midstroke'),(17,REACH,'reach')):
        rig.animation_data.action=original;bpy.context.scene.frame_set(frame)
        # Render evaluation otherwise restores the old keyed arm/body channels
        # and silently displays R46 instead of the fitted static proof.
        rig.animation_data.action=None
        pullback_body(rig,body,frame)
        seed=controls_vector(rig,source['setup']);parent=build.matrices(rig,[arm.parent])[arm.parent]
        right,forward=body.frame();x,metrics=arm.solve(target,parent,seed,seed[3],right,forward)
        arm.apply(x);rows.append({'frame':frame,'target':list(target),'controls':x.tolist(),'metrics':metrics})
        print('## R47 probe',label,json.dumps(rows[-1]),flush=True)
        if '--solve-only' in sys.argv:continue
        base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R47_Keys')
        for view,d in (('side',(1,0,-.06)),('front',(0,1,-.08)),('threequarter',(1,1,-.12))):
            base.hc.gk.aim_camera(cam,Vector((-.22,-.38,1.8)),Vector(d),2.1)
            dest=OUT/'probe'/view/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
    (OUT/'key_probe.json').write_text(json.dumps({'baseline_sha256':old['candidate_sha256'],
        'direction':list(DIRECTION),'keys':rows},indent=2),encoding='utf-8')

if __name__=='__main__':probe()
