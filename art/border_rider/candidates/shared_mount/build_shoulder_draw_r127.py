"""Complete medium thrust candidate from R46/R124, slower deeper preparation.

No R126 falling-back posture. R127's smaller usable draw is explicit; the30cm
marker remains unmet. Original native arm guards/fist and all model data retained.
"""
import sys,json,math,inspect,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoulder_draw_r127 as fitting
import rear_draw_r124 as prior
import straight_jab_r47 as r47
import build_low_jab_r45 as checks
base=prior.base;build=prior.build;OUT=fitting.OUT
FRAMES=61;FPS=24;ACTION='Border_Rider_Shoulder_Draw_R127_REVIEW'
ease=checks.ease

def source_frame(f):
    for a,b,c,d in ((1,13,1,7),(13,26,7,17),(26,30,17,20),(30,55,20,43),(55,61,43,49)):
        if f<=b:return c+(d-c)*(f-a)/(b-a)
    return 49.

def weights(f):
    if f<=13:return ease((f-1)/12),0.
    if f<=26:
        w=ease((f-13)/13);return 1-w,w
    if f<=30:return 0.,1.
    if f<=55:return 0.,1-ease((f-30)/25)
    return 0.,0.

class Arm(prior.Arm):
    def __init__(self,*args):
        super().__init__(*args)
        # Search the original installed bounds. No saved guard is changed.
        self.lo[3:]=[12,-70,-35,-15];self.hi[3:]=[118,70,35,15]
    def solve(self,target,parent,seed,flex,right,forward):
        x=np.clip(seed,self.lo,self.hi);rest=x.copy();wanted=np.array(target);R=np.array(right);hinge=np.array(self.hinge)
        def error(v):
            m,p,d,palm=self.features64(v,parent);s=m['upperarm_r'][:3,3];e=m['lowerarm_r'][:3,3]
            u=(e-s)/np.linalg.norm(e-s);h=m['upperarm_r'][:3,:3]@hinge;h/=np.linalg.norm(h)
            guide=R-u*np.dot(R,u);guide/=np.linalg.norm(guide)
            return np.r_[(p-wanted)*75,(d-np.array((0,-1,0)))*600,
                max(0,.81+palm[2])*250,max(0,.045-np.dot(e-s,R))*250,
                max(0,math.cos(math.radians(27))-np.dot(h,guide))*160,(v-rest)*.006]
        best=(float('inf'),x.copy())
        for _ in range(220):
            res=error(x);cost=float(res@res)
            if cost<best[0]:best=(cost,x.copy())
            j=r47.r.bounded_jacobian(error,x,self.lo,self.hi,eps=.02);g=j.T@res
            free=~(((x<=self.lo+1e-7)&(g>0))|((x>=self.hi-1e-7)&(g<0)))
            step=np.zeros(7);jf=j[:,free]
            step[free]=np.linalg.solve(jf.T@jf+np.eye(sum(free))*.001,-g[free])
            step*=min(1,4/max(1e-10,np.max(np.abs(step))));trial=x.copy()
            for s in (1,.5,.2,.05,.01):
                t=np.clip(x+s*step,self.lo,self.hi)
                if error(t)@error(t)<cost:trial=t;break
            if np.linalg.norm(trial-x)<.00005:break
            x=trial
        x=best[1];m,p,d,palm=self.features(x,parent)
        return x,dict(grip=list(p),target_error_m=(p-Vector(target)).length,
            shaft=list(d),palm_down_dot=-palm.z,cost=best[0])

def native_checks(source,rig,old):
    # Reuse actual R45 production checks with two explicit local adaptations:
    # 61frames, and pelvis orientation is allowed to rock6deg while its origin
    # remains fixed. Attached leg chains are checked separately for original
    # orientation/length and a bounded small foot shift, not detached sockets.
    code=inspect.getsource(checks.check_action)
    oldline="fixed_names=['pelvis','thigh_r','calf_r','foot_r','thigh_l','calf_l','foot_l']"
    assert code.count(oldline)==1
    code=code.replace(oldline,"fixed_names=[] # R127 separately audits attached hip/legs",1)
    namespace=dict(checks.__dict__);namespace['FRAMES']=FRAMES;namespace['FPS']=FPS
    exec(compile(code,'R127_explicit_check_action_adapter','exec'),namespace)
    return namespace['check_action'](source,rig,Matrix(old['socket_hand_local']),Matrix(old['shield_forearm_local']),Matrix(old['spear_hand_local']))

def main():
    OUT.mkdir(parents=True,exist_ok=True);work=OUT/'_work';work.mkdir(exist_ok=True)
    prior.use_direction();old,source,rig,body,_=prior.receipt()
    original=rig.animation_data.action
    control_names=set(source['setup']['controls'].values())
    allowed=control_names|set(body.names)|{'clavicle_r','pelvis','thigh_r','thigh_l'}
    arm=Arm(rig,source['setup'],Matrix(old['socket_hand_local']),source['calibration'])
    baseline=[]
    for f in range(1,FRAMES+1):
        sf=source_frame(f);bpy.context.scene.frame_set(int(sf),subframe=sf-int(sf))
        baseline.append(dict(frame=f,source_frame=sf,basis={p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones},
            pelvis=list(map(list,build.matrices(rig,['pelvis'])['pelvis'])),
            thighs={n:list(map(list,m)) for n,m in build.matrices(rig,['thigh_r','thigh_l']).items()}))
    fit=json.loads((work/'nearer_fit.json').read_text());wind=np.array(fit['rows'][0]['controls']);back=Vector(fit['rows'][0]['metrics']['grip'])
    prior_receipt=json.loads((prior.OUT/'build_receipt.json').read_text())
    motion=json.loads((base.REPO/prior_receipt['sampled_proof']).read_text())
    # Exact earlier actual entry/delivery; don't assume its target was reached.
    old_fit=json.loads((prior.OUT/'_work/fit_diagnostic.json').read_text())
    # Compact receipt stores direction summary; original actual samples in proof.
    points=motion['direction_checks_samples']
    ready=Vector(points[0]['grip']);reach=Vector(points[32]['grip'])
    action=original.copy();action.name=ACTION
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if fc.data_path.startswith('pose.bones['):bag.fcurves.remove(fc)
    rig.animation_data.action=action;rows=[]
    for row in baseline:
        f=row['frame'];bpy.context.scene.frame_set(f)
        for n,m in row['basis'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
        bpy.context.view_layer.update()
        a,b=weights(f)
        # Smoothly enter the new shoulder draw, then use the original delivery.
        body_x=wind[:7]*a+np.array([prior.TURN_IN_DEG,prior.LEAN_IN_DEG,0,0,0,0,0])*b
        fitter=fitting.ShoulderFit(rig,body,arm,{n:Matrix(row['basis'][n]) for n in body.names},Matrix(row['basis']['clavicle_r']))
        # ShoulderFit stores an evaluated pelvis root; use the original sample,
        # not a previous-frame candidate. Source thigh counterrotation is exact.
        fitter.old.root=Matrix(row['pelvis'])
        if f<=13:target=ready.lerp(back,a)
        elif f<=26:target=back.lerp(reach,b)
        elif f<=30:target=reach.copy()
        else:target=ready.lerp(reach,b)
        sf=row['source_frame'];i=min(47,int(sf)-1);t=sf-(i+1)
        seed=np.array(old_fit[i]['controls'])*(1-t)+np.array(old_fit[i+1]['controls'])*t
        seed+=(wind[7:]-np.array(old_fit[6]['controls']))*a
        x=np.r_[body_x,seed]
        parent,right=fitter.parent(x)
        # Apply the connected body/girdle before setting the bounded arm.
        fitting.hip_pose(rig,Matrix(row['pelvis']),{n:Matrix(m) for n,m in row['thighs'].items()},body_x[6])
        fitting.failed.body_pose(body,{n:Matrix(row['basis'][n]) for n in body.names},*body_x[:3])
        rig.pose.bones['clavicle_r'].matrix=parent;bpy.context.view_layer.update()
        actual=build.matrices(rig,[arm.parent])[arm.parent]
        assert np.max(np.abs(np.array(actual)-np.array(parent)))<4e-6,'Native body FK mismatch'
        xx,rep=arm.solve(target,parent,seed,seed[3],right,Vector((0,-1,0)));arm.apply(xx)
        if f>=55 and rows:
            # Preserve one checked closing pose, not repeated fitting of a hold.
            for n,m in rows[0]['complete_pose'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
            bpy.context.view_layer.update()
        complete={p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones}
        for pb in rig.pose.bones:
            rotation='rotation_euler' if pb.rotation_mode not in ('QUATERNION','AXIS_ANGLE') else ('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_axis_angle')
            for prop in ('location',rotation,'scale'):pb.keyframe_insert(prop,frame=f,group=pb.name)
        rows.append(dict(frame=f,source_frame=sf,body_parameters=body_x.tolist(),arm_controls=xx.tolist(),metrics=rep,complete_pose=complete))
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=FRAMES;scene.render.fps=FPS;scene.frame_set(1)
    (work/'bake_proof.json').write_text(json.dumps(dict(baseline=baseline,rows=rows,source=old,allowed=sorted(allowed)),indent=2),newline='\n')
    dest=work/'Border_Rider_Shoulder_Draw_R127.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    receipt=dict(source_scene=old['candidate_scene'],source_sha256=old['candidate_sha256'],candidate=dest.relative_to(base.REPO).as_posix(),
        candidate_sha256=base.sha(dest),action=ACTION,frames=FRAMES,fps=FPS,reference=old['reference'],native_setup=source['setup'],
        socket_hand_local=old['socket_hand_local'],spear_hand_local=old['spear_hand_local'],shield_forearm_local=old['shield_forearm_local'],
        original_spatial_goal=list(fitting.TARGET),selected_windup_target=list(back),
        posture_scope='R124 reference with max6deg hip rock, max18deg rearward three-spine overlay; attached legs counterrotate without translation/stretch; foot displacement checked separately; original native arm guards retained',
        complete_bake=True,saved_motion_checks_pending=True,author_review='pending',installed=False,
        recipe_sha256={p.relative_to(base.REPO).as_posix():base.sha(p) for p in (Path(__file__),Path(fitting.__file__),Path(fitting.failed.__file__))})
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
    print('## R127 full action baked',FRAMES,'frames; fresh checks pending',flush=True)

if __name__=='__main__':main()
