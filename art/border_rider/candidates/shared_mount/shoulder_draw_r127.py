"""R127: shoulder-girdle fitting in the posed chest frame, R124 posture prior.

Distinct from R126's world-X clavicle pitch/back-lean substitution: sternoclavicular
retraction, modest elevation and axial turn are named separately. Existing native
arm guards, source fist and segment lengths are never changed. Endpoint search is
a diagnostic until actual equipped motion is inspected and baked.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import deeper_draw_r126 as failed
import rear_draw_r124 as prior
import straight_jab_r47 as r47
base=prior.base;build=prior.build
OUT=base.ART/'border_rider/review/shoulder_draw_r127'
TARGET=failed.TARGET.copy()

class ShoulderFit:
    def __init__(self,rig,body,arm,basis,clavicle):
        self.old=failed.Coupled(rig,body,arm,basis,clavicle)
        self.rig,self.body,self.arm=rig,body,arm
        limits=arm.setup['limits_deg'];lo,hi=limits['Shoulder']
        self.lo=np.array([-28,-18,-8,-30,-8,-15,-6,*lo,12,-70,-35,-15.])
        self.hi=np.array([-12,-8,8,0,8,15,0,*hi,118,70,35,15.])
    def parent(self,x):
        old=np.r_[x[:3],0,0,x[7:14],x[6]]
        clavicle,right=self.old.parent(old)
        # Compute chest-forward/up from the exact same three-spine FK.
        m=self.old.root.copy();hip=Quaternion(Vector((1,0,0)),math.radians(x[6]))
        m=Matrix.Translation(m.translation)@hip.to_matrix().to_4x4()@m.to_3x3().to_4x4()
        delta=Quaternion(Vector((0,0,1)),math.radians(x[0]))@Quaternion(Vector((1,0,0)),math.radians(x[1]))@Quaternion(Vector((0,1,0)),math.radians(x[2]))
        for n,w in zip(self.body.names,(.30,.35,.35)):
            m=m@self.old.rel[n]@self.old.basis[n]
            m=Matrix.Translation(m.translation)@Quaternion().slerp(delta,w).to_matrix().to_4x4()@m.to_3x3().to_4x4()
        forward=(m.to_3x3()@self.body.forward_local).normalized();up=right.cross(forward).normalized()
        yaw=Quaternion(up,math.radians(x[3]));elevation=Quaternion(forward,math.radians(x[4]))
        q=yaw@elevation
        prelim=Matrix.Translation(clavicle.translation)@q.to_matrix().to_4x4()@clavicle.to_3x3().to_4x4()
        shoulder=(prelim@self.arm.rel[self.arm.setup['controls']['Shoulder']]).translation
        axis=(shoulder-prelim.translation).normalized()
        axial=Quaternion(axis,math.radians(x[5]))
        result=Matrix.Translation(prelim.translation)@axial.to_matrix().to_4x4()@prelim.to_3x3().to_4x4()
        assert ((result@self.arm.rel[self.arm.setup['controls']['Shoulder']]).translation-shoulder).length<4e-6,'Axial turn moved shoulder tip'
        return result,right
    def solve(self,target,seed):
        wanted=np.array(target);hinge=np.array(self.arm.hinge);seed=np.clip(seed,self.lo,self.hi)
        def error(x):
            parent,right=self.parent(x);m,P,d,palm=self.arm.features64(x[7:],parent)
            S=m['upperarm_r'][:3,3];E=m['lowerarm_r'][:3,3];U=(E-S)/np.linalg.norm(E-S)
            R=np.array(right);H=m['upperarm_r'][:3,:3]@hinge;H/=np.linalg.norm(H)
            guide=R-U*np.dot(R,U);guide/=np.linalg.norm(guide)
            return np.r_[(P-wanted)*np.array([180,80,180]),(d-np.array((0,-1,0)))*700,
                max(0,.81+palm[2])*250,max(0,.045-np.dot(E-S,R))*300,
                max(0,math.cos(math.radians(27))-np.dot(H,guide))*160,
                (x[:7]-np.array([-24,-14,0,0,0,0,0]))*np.array([.03,.08,.09,.025,.04,.04,.12]),
                (x[7:]-seed[7:])*.002]
        x=seed.copy();best=(float('inf'),x.copy())
        for _ in range(320):
            res=error(x);cost=float(res@res)
            if cost<best[0]:best=(cost,x.copy())
            J=r47.r.bounded_jacobian(error,x,self.lo,self.hi,eps=.02);g=J.T@res
            free=~(((x<=self.lo+1e-7)&(g>0))|((x>=self.hi-1e-7)&(g<0)))
            step=np.zeros(len(x));jf=J[:,free]
            step[free]=np.linalg.solve(jf.T@jf+np.eye(sum(free))*.001,-g[free])
            step*=min(1,4/max(1e-10,np.max(np.abs(step))));trial=x.copy()
            for scale in (1,.5,.2,.05,.01):
                t=np.clip(x+scale*step,self.lo,self.hi)
                if error(t)@error(t)<cost:trial=t;break
            if np.linalg.norm(trial-x)<.00005:break
            x=trial
        x=best[1];return x,self.inspect(x,target)
    def inspect(self,x,target):
        parent,right=self.parent(x);m,P,d,palm=self.arm.features(x[7:],parent)
        U=(m['lowerarm_r'].translation-m['upperarm_r'].translation).normalized()
        H=(m['upperarm_r'].to_3x3()@self.arm.hinge).normalized();guide=(right-U*right.dot(U)).normalized()
        return dict(grip=list(P),target_error_m=(P-Vector(target)).length,
            shaft=list(d),shaft_angle_deg=math.degrees(d.angle(Vector((0,-1,0)))),
            palm_down_dot=-palm.z,elbow_outward_chest_m=(m['lowerarm_r'].translation-m['upperarm_r'].translation).dot(right),
            hinge_outward_angle_deg=math.degrees(H.angle(guide)))

def hip_pose(rig,pelvis,thighs,angle):
    """Rock at the seated pelvis; counterrotate legs without detaching hip joints.

    R126's world-matrix cancellation translated thigh sockets. Restore each
    source local translation/scale after deriving only its counterrotation.
    The attached leg roots and boots can shift slightly; measure that honestly.
    """
    assert -6.001<=angle<=.001
    source={n:rig.pose.bones[n].matrix_basis.copy() for n in thighs}
    q=Quaternion(Vector((1,0,0)),math.radians(angle))
    rig.pose.bones['pelvis'].matrix=Matrix.Translation(pelvis.translation)@q.to_matrix().to_4x4()@pelvis.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    for n,m in thighs.items():
        pb=rig.pose.bones[n];pb.matrix=m.copy()
        pb.location=source[n].translation;pb.scale=source[n].to_scale()
    bpy.context.view_layer.update()

def apply(fitter,x,basis,clavicle_basis,pelvis,thighs):
    rig=fitter.rig
    hip_pose(rig,pelvis,thighs,x[6]);failed.body_pose(fitter.body,basis,*x[:3])
    parent,_=fitter.parent(x);rig.pose.bones['clavicle_r'].matrix=parent
    bpy.context.view_layer.update();fitter.arm.apply(x[7:])
    actual=build.matrices(rig,[fitter.arm.parent])[fitter.arm.parent]
    assert np.max(np.abs(np.array(actual)-np.array(parent)))<4e-6,'Chest-frame shoulder FK mismatch'

def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    prior.use_direction();old,source,rig,body,arm=prior.receipt()
    bpy.context.scene.frame_set(7)
    basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    clavicle=rig.pose.bones['clavicle_r'].matrix_basis.copy()
    seed=np.array(json.loads((prior.OUT/'_work/fit_diagnostic.json').read_text())[6]['controls'])
    rig.animation_data.action=None;fitter=ShoulderFit(rig,body,arm,basis,clavicle)
    rows=[]
    if '--nearer' in sys.argv:
        goal=Vector((-.373,.015,1.65))
        x,metrics=fitter.solve(goal,np.r_[-24,-14,0,-8,0,0,0,seed])
        rows.append(dict(controls=x.tolist(),metrics=metrics))
        print('## R127 posture-preserving draw',json.dumps(rows[-1]),flush=True)
        (OUT/'_work/nearer_fit.json').write_text(json.dumps(dict(target=list(goal),original_spatial_goal=list(TARGET),rows=rows,installed=False),indent=2))
        if '--render' in sys.argv:
            pelvis=build.matrices(rig,['pelvis'])['pelvis'];thighs=build.matrices(rig,['thigh_r','thigh_l'])
            apply(fitter,x,basis,clavicle,pelvis,thighs)
            base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
            cam=base.hc.gk.ensure_camera('R127_Draw_Key')
            for view,d in (('side',(1,0,-.06)),('quarter',(1,1,-.12)),('front',(0,1,-.08))):
                base.hc.gk.aim_camera(cam,Vector((-.15,-.22,1.68)),Vector(d),2.7)
                dest=OUT/'_work/endpoint'/f'{view}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.render_png(cam,dest,(640,640))
        return
    for body_seed in ((-24,-14,0,-12,0,0,0),(-16,-14,-6,-24,-4,12,-4),(-24,-14,0,-24,4,-12,-4)):
        x,metrics=fitter.solve(TARGET,np.r_[body_seed,seed])
        rows.append(dict(controls=x.tolist(),metrics=metrics));print('## R127 shoulder fit',json.dumps(rows[-1]),flush=True)
    (OUT/'_work/endpoint_fit.json').write_text(json.dumps(dict(target=list(TARGET),rows=rows,installed=False),indent=2))

if __name__=='__main__':main()
