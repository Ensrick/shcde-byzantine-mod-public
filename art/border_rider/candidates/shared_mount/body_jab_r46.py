"""R46 correction: torso-relative elbow guide and a distributed mounted body jab."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_low_jab_r45 as previous
jab=previous.jab;build=previous.build;controls=previous.controls;base=previous.base
OUT=base.ART/'border_rider/review/body_jab_r46'
FRAMES=49;FPS=24;ACTION='Border_Rider_Body_Second_Jab_R46_REVIEW'

def bounded_jacobian(error,x,lo,hi,eps=.20):
    columns=[]
    for k in range(len(x)):
        a=x.copy();b=x.copy();a[k]=max(lo[k],x[k]-eps);b[k]=min(hi[k],x[k]+eps)
        assert b[k]>a[k],'Fixed controls must not enter the free solver'
        columns.append((error(b)-error(a))/(b[k]-a[k]))
    return np.column_stack(columns)

class Body:
    def __init__(self,rig):
        self.rig=rig;self.names=('spine_01','spine_02','spine_03')
        self.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in self.names}
        self.chest0=build.matrices(rig,['spine_03'])['spine_03'].to_3x3()
        self.right_local=self.chest0.inverted()@Vector((-1,0,0))
        self.forward_local=self.chest0.inverted()@Vector((0,-1,0))
        self.bone_lengths={n:rig.data.bones[n].length for n in self.names}
    def pose(self,delta):
        # Keep each joint's position attached to its parent. Apply the rotation
        # increment in world anatomy space, distributed over the three spine joints.
        for n in self.names:self.rig.pose.bones[n].matrix_basis=self.basis[n].copy()
        bpy.context.view_layer.update()
        for n,w in zip(self.names,(.30,.35,.35)):
            pb=self.rig.pose.bones[n];m=pb.matrix.copy();inc=Quaternion().slerp(delta,w)
            pb.matrix=Matrix.Translation(m.translation)@inc.to_matrix().to_4x4()@m.to_3x3().to_4x4()
            pb.rotation_mode='QUATERNION';bpy.context.view_layer.update()
    def frame(self):
        chest=build.matrices(self.rig,['spine_03'])['spine_03'].to_3x3()
        return (chest@self.right_local).normalized(),(chest@self.forward_local).normalized()

class Arm(jab.Arm):
    def __init__(self,rig,setup,socket,cal):
        super().__init__(rig,setup,socket);self.hinge=Vector(cal['hinge_upper'])
    def solve(self,target,parent,seed,flex_target,body_right,body_forward):
        direction=Vector((-.10,-1,.015)).normalized();target=Vector(target)
        rest=np.array(seed,float);x=np.clip(rest,self.lo,self.hi)
        def error(v):
            m,p,d,palm=self.features(v,parent)
            s=m['upperarm_r'].translation;e=m['lowerarm_r'].translation
            u=(e-s).normalized();h=(m['upperarm_r'].to_3x3()@self.hinge).normalized()
            desired=(body_right-u*body_right.dot(u)).normalized()
            # Both location and hinge orientation are measured in the posed chest
            # frame. A world-X offset alone did not reject the R45 complaint.
            outward=(e-s).dot(body_right)
            return np.r_[np.array(p-target)*40,np.array(d-direction)*18,
                         np.array(palm-Vector((0,0,-1)))*1.5,
                         max(0,.87+palm.z)*100,
                         max(0,math.cos(math.radians(25))-h.dot(desired))*100,
                         max(0,d.x-.035)*100,
                         max(0,.060-outward)*120,(v[3]-flex_target)*.012,
                         (v-rest)*np.array([.002,.004,.004,.002,.003,.016,.016])]
        best=(float('inf'),x.copy())
        for i in range(190):
            r=error(x);score=float(r@r)
            if score<best[0]:best=(score,x.copy())
            # Central differences inside bounds, one-sided into the feasible
            # region at a limit. A positive-only clipped probe has zero derivative
            # at an upper bound and can mistakenly pin a wrist/shoulder there.
            j=bounded_jacobian(error,x,self.lo,self.hi)
            step=np.clip(np.linalg.solve(j.T@j+np.eye(7)*.0007,-j.T@r),-5,5)
            candidate=x.copy()
            for scale in (1,.5,.25,.1):
                trial=np.clip(x+step*scale,self.lo,self.hi)
                if float(error(trial)@error(trial))<score:candidate=trial;break
            if np.linalg.norm(candidate-x)<.0001:break
            x=candidate
        x=best[1];m,p,d,palm=self.features(x,parent)
        s,e,w=(m[n].translation for n in ('upperarm_r','lowerarm_r','hand_r'))
        h=(m['upperarm_r'].to_3x3()@self.hinge).normalized();u=(e-s).normalized()
        desired=(body_right-u*body_right.dot(u)).normalized()
        return x,{'target_error_m':(p-target).length,'grip':list(p),'palm_down_dot':-palm.z,
            'shaft_forward_dot':d.dot(direction),'elbow_outward_chest_m':(e-s).dot(body_right),
            'hinge_outward_dot':h.dot(desired),'hinge_outward_angle_deg':math.degrees(h.angle(desired)),
            'upper_arm':list(e-s),'hinge':list(h),'body_right':list(body_right),'shaft':list(d),
            'shoulder':list(s),'elbow':list(e),'wrist':list(w),'score':best[0]}

def body_delta(donor_delta,progress,anticipate=0):
    # Source punch supplies the coordinated turn and lean. A small reverse wind-up
    # and additional forward lean make the seated action legible at sprite scale.
    q=Quaternion(Vector((1,0,0)),math.radians(5*progress-3*anticipate))
    q=q@Quaternion().slerp(donor_delta,.52)
    q=q@Quaternion(Vector((0,0,1)),math.radians(-8*anticipate))
    return q

def prepare():
    source,rig,torso,torso0,_,socket,shield_local,spear_local=previous.setup_scene()
    body=Body(rig);arm=Arm(rig,source['setup'],socket,source['calibration'])
    return source,rig,body,arm,socket,shield_local,spear_local

def probe():
    OUT.mkdir(parents=True,exist_ok=True)
    source,rig,body,arm,socket,shield_local,spear_local=prepare()
    donor,reference=jab.donor_samples();rows=[];seed=np.array([-25,0,-15,85,-52,-5,0.])
    poses=[('ready',0,(-.37,-.40,1.65),85,0,0),
           ('draw_back',0,(-.38,-.28,1.65),100,0,1),
           ('reach',4,(-.38,-.78,1.69),30,1,0)]
    for label,i,target,flex,progress,anticipate in poses:
        delta=(donor[i]['chest']@donor[0]['chest'].inverted()).to_quaternion()
        body.pose(body_delta(delta,progress,anticipate))
        right,forward=body.frame();parent=build.matrices(rig,[arm.parent])[arm.parent]
        x,rep=arm.solve(target,parent,seed,flex,right,forward);arm.apply(x)
        rows.append({'pose':label,'controls':x.tolist(),'metrics':rep})
        print('## R46 key',label,rep,flush=True)
        if '--solve-only' in sys.argv:continue
        base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R46_BodyJab_Keys')
        for view,d in [('side',(1,0,-.06)),('front',(0,1,-.08)),('threequarter',(1,1,-.12)),('back',(0,-1,-.08))]:
            base.hc.gk.aim_camera(cam,Vector((-.22,-.38,1.8)),Vector(d),2.1)
            dest=OUT/'probe'/view/(label+'.png');dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
    (OUT/'key_probe.json').write_text(json.dumps({'keys':rows,'reference':reference,
        'r44_source_sha256':source['candidate_sha256'],'preserved_socket':list(map(list,socket))},indent=2),encoding='utf-8')

if __name__=='__main__':probe()
