"""R126 coupled rear-draw fitting; original grasp and native guards retained.

R125 target-distance review is not evidence of anatomical reach. Diagnose the
whole shoulder/arm chain before baking any complete candidate.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rear_draw_r124 as prior
import straight_jab_r47 as r47
base=prior.base;build=prior.build
OUT=base.ART/'border_rider/review/deeper_draw_r126'
TARGET=Vector((-.3738522529602051,.19426026940345764,1.6505720615386963))

def body_pose(body,basis,turn,lean,side=0):
    for n,m in basis.items():body.rig.pose.bones[n].matrix_basis=m.copy()
    bpy.context.view_layer.update();body.basis={n:body.rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    body.pose(Quaternion(Vector((0,0,1)),math.radians(turn))@Quaternion(Vector((1,0,0)),math.radians(lean))@Quaternion(Vector((0,1,0)),math.radians(side)))

def analytic_candidates(arm,parent,target,right):
    """Fixed-length elbow circle; filter original native shoulder bounds first.

    Cylindrical spear permits axial palm roll, not arbitrary wrist displacement.
    Never mute or change a constraint to obtain a mathematical endpoint.
    """
    setup=arm.setup;lo,hi=setup['limits_deg']['Shoulder']
    zero=np.array([0,0,0,setup['source_flex_deg'],0,0,0.])
    m,_,_,_=arm.features(zero,parent)
    S=m['upperarm_r'].translation;a=(m['lowerarm_r'].translation-S).length
    b=(m['hand_r'].translation-m['lowerarm_r'].translation).length
    shoulder_base=parent@arm.rel[setup['controls']['Shoulder']]
    channel=Vector((0,-1,0));align=Vector((0,0,1)).rotation_difference(channel)
    candidates=[];counts={'rolls':0,'length_rejected':0,'shoulder_rejected':0,'orientation_rejected':0,
        'shoulder':list(S),'upper_length_m':a,'lower_length_m':b,'wrist_distances_m':[]}
    for roll in range(0,360,12):
        wanted_socket=(align@Quaternion(Vector((0,0,1)),math.radians(roll))).to_matrix()
        hand_R=wanted_socket@arm.socket.to_3x3().inverted()
        palm=hand_R@arm.palm
        if -palm.z<.78:continue
        counts['rolls']+=1
        W=target-hand_R@arm.socket.translation
        distance=(W-S).length
        counts['wrist_distances_m'].append(distance)
        if not abs(a-b)<distance<a+b:counts['length_rejected']+=1;continue
        axis=(W-S).normalized();along=(a*a-b*b+distance*distance)/(2*distance)
        radius=math.sqrt(max(0,a*a-along*along));center=S+axis*along
        u=Vector((0,0,1))-axis*axis.z;u.normalize();v=axis.cross(u).normalized()
        for swivel in range(0,360,6):
            E=center+radius*(u*math.cos(math.radians(swivel))+v*math.sin(math.radians(swivel)))
            U=(E-S).normalized();F=(W-E).normalized();h=U.cross(F).normalized()
            flex=math.degrees(U.angle(F))
            if not 5<=flex<=130 or (E-S).dot(right)<.04:continue
            desired=Matrix.Translation(S)@r47.r.controls.frame(h,U).to_4x4()
            local=shoulder_base.inverted()@desired
            shoulder=np.array([math.degrees(q) for q in local.to_euler('XYZ')])
            if np.any(shoulder<np.array(lo)-1e-5) or np.any(shoulder>np.array(hi)+1e-5):
                counts['shoulder_rejected']+=1;continue
            x=np.r_[shoulder,flex,0.,0.,0.]
            # Native endpoint calibration must hold BEFORE orientation fitting.
            mm,_,_,_=arm.features(x,parent)
            assert (mm['lowerarm_r'].translation-E).length<3e-6
            assert (mm['hand_r'].translation-W).length<3e-6
            lower=np.array([-70,-35,-15.]);upper=np.array([70,35,15.]);y=np.zeros(3)
            def error(q):
                xx=x.copy();xx[4:]=q;mat,_,_,_=arm.features64(xx,parent)
                return (mat['hand_r'][:3,:3]-np.array(hand_R)).ravel()*10
            for _ in range(45):
                res=error(y);J=r47.r.bounded_jacobian(error,y,lower,upper,eps=.01)
                step=np.linalg.solve(J.T@J+np.eye(3)*.0001,-J.T@res)
                step*=min(1,8/max(1e-9,np.max(np.abs(step))))
                trial=np.clip(y+step,lower,upper)
                if np.linalg.norm(trial-y)<1e-5:break
                if error(trial)@error(trial)>=res@res:trial=np.clip(y+step*.2,lower,upper)
                y=trial
            x[4:]=y;mm,P,d,p=arm.features(x,parent)
            deviation=(P-target).length;shaft_angle=math.degrees(d.angle(channel))
            if deviation>.006 or shaft_angle>.6 or -p.z<.78:counts['orientation_rejected']+=1;continue
            candidates.append(dict(controls=x.tolist(),roll=roll,swivel=swivel,
                target_error_m=deviation,shaft_angle_deg=shaft_angle,palm_down_dot=-p.z,
                grip=list(P),elbow=list(E),shoulder=list(S),wrist=list(W),
                wrist_size_deg=float(np.linalg.norm(y[1:])),elbow_outward_chest_m=(E-S).dot(right)))
    return candidates,counts

def clavicle_pose(rig,basis,yaw,pitch):
    """Rotate the existing shoulder girdle as a connected joint, never translate."""
    pb=rig.pose.bones['clavicle_r'];pb.matrix_basis=basis.copy();bpy.context.view_layer.update()
    m=pb.matrix.copy();q=Quaternion(Vector((0,0,1)),math.radians(yaw))@Quaternion(Vector((1,0,0)),math.radians(pitch))
    pb.matrix=Matrix.Translation(m.translation)@q.to_matrix().to_4x4()@m.to_3x3().to_4x4()
    bpy.context.view_layer.update()

def hip_pose(rig,root,thighs,angle):
    pb=rig.pose.bones['pelvis'];q=Quaternion(Vector((1,0,0)),math.radians(angle))
    pb.matrix=Matrix.Translation(root.translation)@q.to_matrix().to_4x4()@root.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    # Counterrotate thigh roots to keep both boots, knees and saddle seat fixed.
    # No bone translation or scaling and no shoulder/arm guard bypass.
    for n,m in thighs.items():rig.pose.bones[n].matrix=m.copy()
    bpy.context.view_layer.update()

class Coupled:
    """Solve the connected body and bounded arm together, using native FK."""
    def __init__(self,rig,body,arm,basis,clavicle):
        self.rig,self.body,self.arm=rig,body,arm;self.basis=basis;self.clavicle=clavicle
        first=rig.data.bones[body.names[0]].parent.name
        self.root=build.matrices(rig,[first])[first]
        self.rel={n:rig.data.bones[n].parent.matrix_local.inverted()@rig.data.bones[n].matrix_local for n in (*body.names,arm.parent)}
        lim=arm.setup['limits_deg'];sl,sh=lim['Shoulder']
        self.lo=np.array([-40,-34,-12,-15,-15,*sl,12,-70,-35,-15.,-12])
        self.hi=np.array([24,5,12,15,15,*sh,118,70,35,15.,0])
        assert first=='pelvis','Hip rock requires measured seated pelvis origin'
    def parent(self,x):
        # This mirrors Body.pose's parent-connected world-space increments.
        q=Quaternion(Vector((0,0,1)),math.radians(x[0]))@Quaternion(Vector((1,0,0)),math.radians(x[1]))@Quaternion(Vector((0,1,0)),math.radians(x[2]))
        rock=Quaternion(Vector((1,0,0)),math.radians(x[12])).to_matrix().to_4x4()
        m=Matrix.Translation(self.root.translation)@rock@self.root.to_3x3().to_4x4()
        for n,w in zip(self.body.names,(.30,.35,.35)):
            m=m@self.rel[n]@self.basis[n]
            inc=Quaternion().slerp(q,w).to_matrix().to_4x4()
            m=Matrix.Translation(m.translation)@inc@m.to_3x3().to_4x4()
        chest=m.to_3x3();right=(chest@self.body.right_local).normalized()
        m=m@self.rel[self.arm.parent]@self.clavicle
        c=Quaternion(Vector((0,0,1)),math.radians(x[3]))@Quaternion(Vector((1,0,0)),math.radians(x[4]))
        return Matrix.Translation(m.translation)@c.to_matrix().to_4x4()@m.to_3x3().to_4x4(),right
    def solve(self,target,seed):
        wanted=np.array(target);hinge=np.array(self.arm.hinge);seed=np.clip(seed,self.lo,self.hi)
        def error(x):
            parent,right=self.parent(x);m,P,d,palm=self.arm.features64(x[5:12],parent)
            S=m['upperarm_r'][:3,3];E=m['lowerarm_r'][:3,3];U=(E-S)/np.linalg.norm(E-S)
            R=np.array(right);H=m['upperarm_r'][:3,:3]@hinge;H/=np.linalg.norm(H)
            guide=R-U*np.dot(R,U);guide/=np.linalg.norm(guide)
            return np.r_[(P-wanted)*np.array([400,80,400]),(d-np.array((0,-1,0)))*1200,
                max(0,.81+palm[2])*250,max(0,.04-np.dot(E-S,R))*300,
                max(0,math.cos(math.radians(30))-np.dot(H,guide))*120,
                (x[:5]-np.array([-24,-14,0,0,0]))*np.array([.015,.025,.04,.035,.035]),
                (x[5:12]-seed[5:12])*.002,x[12]*.04]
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
        x=best[1];parent,right=self.parent(x);m,P,d,palm=self.arm.features(x[5:12],parent)
        U=(m['lowerarm_r'].translation-m['upperarm_r'].translation).normalized()
        H=(m['upperarm_r'].to_3x3()@self.arm.hinge).normalized();guide=(right-U*right.dot(U)).normalized()
        return x,dict(grip=list(P),target_error_m=(P-Vector(target)).length,
            shaft=list(d),shaft_angle_deg=math.degrees(d.angle(Vector((0,-1,0)))),
            palm_down_dot=-palm.z,elbow_outward_chest_m=(m['lowerarm_r'].translation-m['upperarm_r'].translation).dot(right),
            hinge_outward_angle_deg=math.degrees(H.angle(guide)),cost=best[0])

def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    prior.use_direction();old,source,rig,body,arm=prior.receipt()
    bpy.context.scene.frame_set(7)
    basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    seed=r47.controls_vector(rig,source['setup']);rig.animation_data.action=None
    # Existing native guard remains unchanged. Only the body overlay varies.
    rows=[]
    if '--endpoint' in sys.argv:
        report=json.loads((OUT/'_work/coupled_reach.json').read_text())
        x=np.array(report['rows'][0]['controls'])
        clavicle_basis=rig.pose.bones['clavicle_r'].matrix_basis.copy()
        pelvis=build.matrices(rig,['pelvis'])['pelvis'];thighs=build.matrices(rig,['thigh_r','thigh_l'])
        hip_pose(rig,pelvis,thighs,x[12]);body_pose(body,basis,*x[:3]);clavicle_pose(rig,clavicle_basis,*x[3:5]);arm.apply(x[5:12])
        base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        cam=base.hc.gk.ensure_camera('R126_End_Diagnostic')
        for view,d in (('side',(1,0,-.06)),('front',(0,1,-.08)),('quarter',(1,1,-.12)),('rear',(0,-1,-.08))):
            base.hc.gk.aim_camera(cam,Vector((-.15,-.15,1.65)),Vector(d),2.7)
            dest=OUT/'_work/endpoint'/f'{view}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/endpoint.blend'))
        print('## R126 closest guarded endpoint rendered, NOT the requested30cm target',flush=True)
        return
    if '--coupled' in sys.argv:
        clavicle_basis=rig.pose.bones['clavicle_r'].matrix_basis.copy()
        coupled=Coupled(rig,body,arm,basis,clavicle_basis)
        check=np.r_[-24,-14,0,0,0,seed,0.]
        body_pose(body,basis,*check[:3]);clavicle_pose(rig,clavicle_basis,*check[3:5])
        parent=build.matrices(rig,[arm.parent])[arm.parent]
        calc,_=coupled.parent(check)
        assert np.max(np.abs(np.array(parent)-np.array(calc)))<3e-6,'Coupled parent FK differs from native rig'
        for state in ((-24,-14,0,0,0),(-8,-28,-12,-15,0),(-24,-14,-12,0,0)):
            x,metrics=coupled.solve(TARGET,np.r_[state,seed,0.])
            rows.append(dict(controls=x.tolist(),metrics=metrics))
            print('## R126 coupled',json.dumps(rows[-1]),flush=True)
        (OUT/'_work/coupled_reach.json').write_text(json.dumps({'target':list(TARGET),'rows':rows,
            'scope':'Coupled original-guard fitting diagnosis; not a completed animation'},indent=2))
        return
    if '--side' in sys.argv:
        clavicle_basis=rig.pose.bones['clavicle_r'].matrix_basis.copy()
        for turn,lean,side in ((-8,-20,-12),(-8,-28,-12),(-16,-20,-12),(-24,-14,-12)):
            for yaw in (0,-15):
                body_pose(body,basis,turn,lean,side);clavicle_pose(rig,clavicle_basis,yaw,0)
                right,_=body.frame();parent=build.matrices(rig,[arm.parent])[arm.parent]
                candidates,counts=analytic_candidates(arm,parent,TARGET,right)
                rows.append(dict(turn=turn,lean=lean,side=side,clavicle_yaw=yaw,counts=counts,candidates=candidates))
                print('## R126 side',turn,lean,side,yaw,counts,'valid',len(candidates),flush=True)
        (OUT/'_work/side_reach.json').write_text(json.dumps({'target':list(TARGET),'rows':rows,
            'scope':'Whole connected chest reach diagnostic; native arm guards unchanged'},indent=2))
        return
    if '--girdle' in sys.argv:
        clavicle_basis=rig.pose.bones['clavicle_r'].matrix_basis.copy()
        for yaw,pitch in ((-15,0),(15,0),(0,-15),(-15,-15),(15,-15)):
            body_pose(body,basis,-8,-28);clavicle_pose(rig,clavicle_basis,yaw,pitch)
            right,_=body.frame();parent=build.matrices(rig,[arm.parent])[arm.parent]
            candidates,counts=analytic_candidates(arm,parent,TARGET,right)
            rows.append(dict(turn=-8,lean=-28,clavicle_yaw=yaw,clavicle_pitch=pitch,counts=counts,candidates=candidates))
            print('## R126 girdle',yaw,pitch,counts,'valid',len(candidates),flush=True)
        (OUT/'_work/girdle_reach.json').write_text(json.dumps({'target':list(TARGET),'rows':rows,
            'scope':'Connected shoulder girdle diagnostic; native arm guards unchanged'},indent=2))
        return
    if '--analytic' in sys.argv:
        for turn,lean in ((-8,-28),(0,-24),(-8,-34),(0,-34)):
            body_pose(body,basis,turn,lean);right,forward=body.frame()
            parent=build.matrices(rig,[arm.parent])[arm.parent]
            candidates,counts=analytic_candidates(arm,parent,TARGET,right)
            rows.append(dict(turn=turn,lean=lean,counts=counts,candidates=candidates))
            print('## R126 analytic',turn,lean,counts,'valid',len(candidates),flush=True)
        (OUT/'_work/analytic_reach.json').write_text(json.dumps({'target':list(TARGET),'rows':rows,
            'scope':'Analytic original native guard reach diagnosis; no anatomical approval'},indent=2))
        return
    for turn,lean in ((-24,-14),(-32,-24),(-40,-28),(-40,-34)):
        body_pose(body,basis,turn,lean);right,forward=body.frame()
        parent=build.matrices(rig,[arm.parent])[arm.parent]
        x,rep=arm.solve(TARGET,parent,seed,seed[3],right,forward);arm.apply(x)
        rows.append(dict(turn=turn,lean=lean,controls=x.tolist(),metrics=rep))
        print('## R126 reach',json.dumps(rows[-1]),flush=True)
    dest=OUT/'_work/reach.json';dest.write_text(json.dumps({'target':list(TARGET),'rows':rows,
        'scope':'Endpoint diagnosis only; no saved candidate or constraint edits'},indent=2))

if __name__=='__main__':main()
