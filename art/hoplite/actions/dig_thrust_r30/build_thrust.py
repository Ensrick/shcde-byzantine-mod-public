"""Bake only the p14 approach and axial soil entry to the R29 finish.

Run on the immutable approved p14 native scene. Original hands/fingers and
physical bounds are preserved; the permitted lower hand slide is axial only.
No historical trajectory, lift, recovery, export or installation is called.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
REPO = H.parents[3]
SOURCE = H.parent / 'dig_r20/out/key/p14.blend'
SOURCE_SHA = '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
CONTACT_PARAMS = H.parent / 'dig_end_pose_r28/out/probe_clear_sleeve_C.json'
FINISH_PARAMS = H.parent / 'dig_end_pose_r29/end_pose.json'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def vec(v): return [float(x) for x in v]
def matrix(M): return [vec(r) for r in M]
def smooth(u):
    u=max(0.,min(1.,u)); return u*u*(3-2*u)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--params',type=Path,default=H/'case.json')
    ap.add_argument('--out',type=Path,default=H/'out/hoplite_thrust_r30_a.blend')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=SOURCE_SHA:
        raise ValueError('Load the pinned approved p14; never a rejected animation')
    dst=a.out.resolve()
    if not dst.is_relative_to((H/'out').resolve()): raise ValueError('Only own R30 out is writable')
    cfg=json.loads(a.params.read_text(encoding='utf-8'))
    contact=json.loads(CONTACT_PARAMS.read_text(encoding='utf-8'))
    final=json.loads(FINISH_PARAMS.read_text(encoding='utf-8'))
    C,F=contact['params'],final['params']
    sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
    import build_cycle as d
    from contact_path import scalar_at,contact_matrix
    from arm_solver import wrist_decomp
    pb,W,solver=d.pb,d.W,d.solver
    source_E={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
    cE={s:Vector(contact['arms'][s]['elbow']) for s in 'lr'}
    z={n:0. for n in ('lean','drop','forward','shift','turn','shoulder_l','shoulder_drop_l','shoulder_r','shoulder_drop_r')}
    z.update(pitch=math.degrees(d.pitch0),yaw=0.,roll=0.,tip=d.TIP0.copy(),slide_l=0.)
    previous={s:{**solver.baseline[s],'shoulder':vec((W@pb['upperarm_'+s].matrix).translation),
        'elbow':vec(source_E[s]),'wrist':vec((W@pb['hand_'+s].matrix).translation),
        'upperarm_quaternion':list(solver.upper_quaternion(s,(W@pb['upperarm_'+s].matrix).translation,source_E[s],(W@pb['hand_'+s].matrix).translation))} for s in 'lr'}
    for o in (d.rig,d.shovel,d.soil,d.shield):
        o.animation_data_clear()
        if o!=d.rig:o.rotation_mode='QUATERNION'
    d.PREVIOUS_QUAT.clear();solver.previous_applied_twist={}
    solver.selection_interior_margin_deg=.05
    fps=int(cfg['fps']);duration=float(cfg['duration']);ct=float(cfg['contact_time'])
    count=round(duration*fps)+1
    scene=bpy.context.scene;scene.render.fps=fps;scene.render.fps_base=1.
    scene.frame_start=1;scene.frame_end=count
    rows=[]
    for i in range(count):
        frame=i+1;t=i/fps;scene.frame_set(frame)
        if t<=ct+1e-8:
            w=smooth(t/ct)
            p={n:float(z[n])*(1-w)+float(C[n])*w for n in z if n!='tip'}
            p['tip']=d.TIP0.lerp(Vector(C['tip']),w)
            # Small timing correction demonstrated by native mesh probes;
            # no contact, equipment, skinning or anatomy limit is modified.
            p['shoulder_drop_l']=max(0.,float(C['shoulder_drop_l'])*w-cfg['trajectory_control']['left_depression_relief_deg']*math.sin(math.pi*w))
            guide={s:source_E[s].lerp(cE[s],w) for s in 'lr'}
            phase='approach' if t<ct-1e-8 else 'surface_contact'
        else:
            w=smooth((t-ct)/(duration-ct))
            p={n:float(C[n])*(1-w)+float(F[n])*w for n in z if n!='tip'}
            p['tip']=Vector(C['tip']).lerp(Vector(F['tip']),w)
            delta=p['tip']-Vector(C['tip'])
            guide={s:cE[s]+delta for s in 'lr'}
            phase='soil_entry'
        p['slide_l']=scalar_at(cfg['knots'],t,'slide_l')
        row={'frame':frame,'t':t,'phase':phase,'params':{n:vec(v) if isinstance(v,Vector) else v for n,v in p.items()},'arms':{}}
        try:
            if i==0:
                for n,M in d.BASE.items():pb[n].matrix_basis=M
                d.shovel.matrix_world=d.T0
                d.shield.matrix_world=W@pb['spine_02'].matrix@d.shield_mount
                row['exact_source']=True
            else:
                row['knees_deg']=d.body(p,legs=True)
                T=d.tool_from_tip(p);d.shovel.matrix_world=T
                solver.clearance=d.clearance_factory()
                solver.minimum_clearance={'torso':.02,'shield':.05}
                solver.preferred_clearance={'torso':.035,'shield':.075}
                solver.guide_weight=100
                for s in 'lr':
                    target=T@contact_matrix(d.G[s],s,p['slide_l'])
                    if t>=ct-1e-8:
                        # Frozen C arm relationship carried through exact axial
                        # translation. Do not re-fit this near-locked endpoint.
                        E=guide[s];solver.apply(s,target,E)
                        S=(W@pb['upperarm_'+s].matrix).translation
                        E=(W@pb['lowerarm_'+s].matrix).translation
                        hand=W@pb['hand_'+s].matrix
                        arm=wrist_decomp(s,S,E,hand.translation,hand.to_3x3(),solver.axes[s],T.to_3x3().col[2])
                        arm.update(shoulder=vec(S),elbow=vec(E),wrist=vec(hand.translation),elbow_flexion=180-math.degrees((S-E).angle(hand.translation-E)))
                    else:
                        E,arm=solver.solve(s,target,guide[s],previous=previous[s])
                        # Finish on the exact endpoint hinge plane gradually.
                        # Millimetres of elbow difference become large roll
                        # differences when an arm is nearly straight.
                        onset=cfg['trajectory_control']['endpoint_pole_blend_start_progress']
                        blend=smooth((w-onset)/(1-onset))
                        if blend>0:
                            S=(W@pb['upperarm_'+s].matrix).translation
                            center,radius,axis=solver._circle(s,S,target.translation)
                            v=(E-center).normalized()
                            want=guide[s]-center;want-=axis*want.dot(axis);want.normalize()
                            angle=math.atan2(axis.dot(v.cross(want)),v.dot(want))
                            from mathutils import Quaternion
                            E=center+radius*(Quaternion(axis,angle*blend)@v)
                            arm=wrist_decomp(s,S,E,target.translation,target.to_3x3(),solver.axes[s],d.shovel.matrix_world.to_3x3().col[2])
                            q=solver.upper_quaternion(s,S,E,target.translation)
                            prevq=Quaternion(previous[s]['upperarm_quaternion'])
                            delta=(q@prevq.inverted()).normalized()
                            arm.update(shoulder=vec(S),elbow=vec(E),wrist=vec(target.translation),
                                upperarm_quaternion=list(q),upperarm_rotation_delta_quaternion=list(delta),
                                elbow_flexion=180-math.degrees((S-E).angle(target.translation-E)),endpoint_pole_blend=blend)
                        solver.apply(s,target,E);previous[s]=arm
                    row['arms'][s]=arm
                row['gaze_error_deg']=d.look_at({'tip':p['tip']},T)
            d.soil.hide_render=True;d.soil.matrix_world=Matrix(d.K['soil'])
            bpy.context.view_layer.update()
            d.save_keys(frame)
            rows.append(row)
        except Exception as ex:
            row['error']=str(ex);rows.append(row)
            dst.with_suffix('.failed.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
            print('R30_BUILD_FAIL',json.dumps({'frame':frame,'t':t,'error':str(ex)}),flush=True)
            raise
    for o in (d.rig,d.shovel,d.soil,d.shield):
        o.animation_data.action.name='Hoplite_R30_Connecting_Thrust' if o==d.rig else 'R30_'+o.name
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    scene.frame_set(1);bpy.context.preferences.filepaths.save_version=0
    dst.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    report={'schema':'hoplite_connected_thrust_build/1','scope':cfg['scope'],'candidate':dst.relative_to(REPO).as_posix(),
        'candidate_sha256':sha(dst),'source_sha256':SOURCE_SHA,'case_sha256':sha(a.params),
        'builder_sha256':sha(__file__),'native_helper_sha256':sha(d.__file__),
        'arm_solver_sha256':sha(H.parent/'dig_arm_push_r26/arm_solver.py'),
        'frame_count':count,'fps':fps,'duration':duration,'contact_time':ct,
        'physical_bounds':solver.bounds,'author_approved':False,'installed':False,'rows':rows}
    dst.with_suffix('.build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if sha(SOURCE)!=SOURCE_SHA:raise RuntimeError('Protected source changed')
    print('R30_BUILD_DONE',json.dumps({k:report[k] for k in ('candidate','candidate_sha256','frame_count','duration')}),flush=True)

if __name__=='__main__':main()
