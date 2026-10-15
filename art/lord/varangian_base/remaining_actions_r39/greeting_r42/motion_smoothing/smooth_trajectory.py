"""Offline full-trajectory arm proposal; never imports Blender or edits a scene.

Owned scope: the twelve original scalar controls only. Source body/digit curves,
model, geometry, constraints and native guards are outside this proposal.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.environ.setdefault('OMP_NUM_THREADS', '2')
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import time
import numpy as np

OWN = Path(__file__).resolve().parent
CASE = OWN.parent
NATIVE = CASE/'actor_adapter/native_arms.py'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def native_model(record):
    spec = importlib.util.spec_from_file_location('r42_original_native_arms', NATIVE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model = module.CoupledArms.__new__(module.CoupledArms)
    for name in ('rest', 'static', 'rotation_eulers'):
        setattr(model, name, {n:np.asarray(m, float) for n,m in record[name].items()})
    model.parents = record['parents']
    model.params = [tuple(x) for x in record['params']]
    for name in ('initial', 'lo', 'hi'):
        setattr(model, name, np.asarray(record[name], float))
    model.local = {n:model.rest[n] if parent is None else np.linalg.inv(model.rest[parent])@model.rest[n]
                   for n,parent in model.parents.items()}
    return model


def eulers(values):
    x,y,z = values.T
    cx,sx,cy,sy,cz,sz = np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z)
    result = np.zeros((len(values),4,4))
    result[:,0,0]=cz*cy;result[:,0,1]=cz*sy*sx-sz*cx;result[:,0,2]=cz*sy*cx+sz*sx
    result[:,1,0]=sz*cy;result[:,1,1]=sz*sy*sx+cz*cx;result[:,1,2]=sz*sy*cx-cz*sx
    result[:,2,0]=-sy;result[:,2,1]=cy*sx;result[:,2,2]=cy*cx;result[:,3,3]=1
    return result


def batch_fk(model, controls):
    controls=np.asarray(controls,float)
    assert controls.ndim==2 and controls.shape[1]==12 and np.isfinite(controls).all()
    rotations={n:np.broadcast_to(model.rotation_eulers[n],(len(controls),3)).copy() for n,_ in model.params}
    for i,(name,axis) in enumerate(model.params):rotations[name][:,axis]=controls[:,i]
    bases={n:eulers(values) for n,values in rotations.items()}
    result={}
    def get(name):
        if name not in result:
            parent=model.parents[name]
            local=model.local[name]@bases.get(name,model.static[name])
            result[name]=local if parent is None else get(parent)@local
        return result[name]
    for side in ('l','r'):
        for stem in ('upperarm','lowerarm','hand'):get(stem+'_'+side)
    return result


def normalized(values):
    lengths=np.linalg.norm(values,axis=-1,keepdims=True)
    assert np.isfinite(values).all() and np.all(lengths>1e-10)
    return values/lengths


def openness(plan, count):
    values=[]
    for frame in range(count):
        t=frame/60;keys=plan['keyframes']
        right=next((i for i,k in enumerate(keys) if k['seconds']>=t),len(keys)-1)
        a,b=keys[max(0,right-1)],keys[right]
        u=0. if a['seconds']==b['seconds'] else np.clip((t-a['seconds'])/(b['seconds']-a['seconds']),0,1)
        u=u*u*u*(10+u*(-15+6*u))
        values.append((1-u)*a['openness']+u*b['openness'])
    return np.asarray(values)


def residual(model,q,targets,normals,opened):
    fk=batch_fk(model,q);pieces=[]
    for i,side in enumerate(('l','r')):
        hand=fk['hand_'+side]
        normal=normalized(hand[:,:3,:3]@normals[i])
        pieces.extend((40*(hand[:,:3,3]-targets[:,i,0]),
                       (.8+2.2*opened)[:,None]*(normal-targets[:,i,2]),
                       (8-4*opened)[:,None]*(fk['lowerarm_'+side][:,:3,3]-targets[:,i,1])))
    return np.concatenate(pieces,axis=1)


def temporal_gradient(q,velocity,acceleration):
    result=np.zeros_like(q)
    delta=np.diff(q,axis=0)*velocity**2
    result[:-1]-=delta;result[1:]+=delta
    second=np.diff(q,n=2,axis=0)*acceleration**2
    result[:-2]+=second;result[1:-1]-=2*second;result[2:]+=second
    return result


def objective(model,q,targets,normals,opened,anchor,velocity,acceleration,anchor_weight):
    r=residual(model,q,targets,normals,opened)
    return float(np.sum(r*r)+velocity**2*np.sum(np.diff(q,axis=0)**2)+
                 acceleration**2*np.sum(np.diff(q,n=2,axis=0)**2)+anchor_weight**2*np.sum((q-anchor)**2))


def pcg(matvec,b,diagonal,mask,iterations=240):
    x=np.zeros_like(b);r=b.copy();r[~mask]=0;z=r/diagonal;p=z.copy();rz=float(np.sum(r*z))
    initial=max(float(np.linalg.norm(r)),1e-15)
    for i in range(iterations):
        hp=matvec(p);den=float(np.sum(p*hp))
        if den<=1e-25:break
        alpha=rz/den;x+=alpha*p;r-=alpha*hp
        if np.linalg.norm(r)<initial*1e-5:break
        z=r/diagonal;updated=float(np.sum(r*z));p=z+(updated/rz)*p;rz=updated
    return x,i+1


def initial_smoothing(q,sigma,endpoint_frames):
    radius=int(np.ceil(4*sigma));x=np.arange(-radius,radius+1);kernel=np.exp(-.5*(x/sigma)**2);kernel/=kernel.sum()
    padded=np.pad(q,((radius,radius),(0,0)),mode='edge')
    result=np.stack([np.convolve(padded[:,j],kernel,mode='valid') for j in range(q.shape[1])],axis=1)
    # Convex endpoint easing never changes the native bounds; the first/last
    # TWO samples are exactly the original first pose, so endpoint velocity=0.
    distance=np.minimum(np.arange(len(q)),np.arange(len(q))[::-1])
    t=np.clip((distance-1)/endpoint_frames,0,1);weight=t*t*t*(10+t*(-15+6*t))
    result=q[0]+weight[:,None]*(result-q[0])
    result[:2]=q[0];result[-2:]=q[0]
    return result


def optimize(model,q,targets,normals,opened,iterations,velocity,acceleration):
    anchor=q.copy();history=[];anchor_weight=.03;eps=1e-5;damping=.03
    fixed=np.zeros_like(q,dtype=bool);fixed[:2]=True;fixed[-2:]=True
    for iteration in range(iterations):
        r=residual(model,q,targets,normals,opened)
        columns=[]
        for j in range(12):
            changed=q.copy();changed[:,j]+=eps
            columns.append((residual(model,changed,targets,normals,opened)-r)/eps)
        jac=np.stack(columns,axis=2)
        hessian=np.einsum('nri,nrj->nij',jac,jac)
        gradient=np.einsum('nri,nr->ni',jac,r)+temporal_gradient(q,velocity,acceleration)+anchor_weight**2*(q-anchor)
        # Projected active-set solve. Existing bounds remain literal; no
        # rest/constraint widening, control unwrapping or hidden joint occurs.
        mask=~fixed
        lo,hi=model.lo+1e-7,model.hi-1e-7
        mask &= ~(((q<=lo+1e-10)&(gradient>0))|((q>=hi-1e-10)&(gradient<0)))
        gradient[~mask]=0
        def matvec(p):
            v=p.copy();v[~mask]=0
            result=np.einsum('nij,nj->ni',hessian,v)+temporal_gradient(v,velocity,acceleration)+(anchor_weight**2+damping)*v
            result[~mask]=0
            return result
        diag=np.diagonal(hessian,axis1=1,axis2=2).copy()+2*velocity**2+6*acceleration**2+anchor_weight**2+damping
        step,cg=pcg(matvec,-gradient,diag,mask)
        old=objective(model,q,targets,normals,opened,anchor,velocity,acceleration,anchor_weight)
        accepted=False
        for power in range(12):
            factor=.5**power
            candidate=np.clip(q+factor*step,lo,hi)
            candidate[fixed]=anchor[fixed]
            cost=objective(model,candidate,targets,normals,opened,anchor,velocity,acceleration,anchor_weight)
            if cost<old:
                q=candidate;accepted=True;damping=max(.0001,damping*.7);break
        history.append(dict(iteration=iteration,cost_before=old,cost_after=cost,accepted=accepted,cg_iterations=cg,
                            max_change_deg=float(np.degrees(np.max(np.abs(factor*step))))))
        if not accepted:
            damping*=5
        elif old-cost<1e-6*old:break
    return q,history


def distribution(values):
    values=np.asarray(values,float)
    return dict(max=float(np.max(values)),p95=float(np.percentile(values,95)),rms=float(np.sqrt(np.mean(values*values))))


def metrics(model,q,targets,normals,opened):
    fk=batch_fk(model,q);sides={};perframe={};joint_motion={}
    for side in ('l','r'):
        for stem in ('upperarm','lowerarm','hand'):
            name=stem+'_'+side;position=fk[name][:,:3,3];rotation=fk[name][:,:3,:3]
            relative=np.swapaxes(rotation[:-1],1,2)@rotation[1:]
            angles=np.degrees(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)))
            joint_motion[name]=dict(step_rig_mm=distribution(np.linalg.norm(np.diff(position,axis=0),axis=1)*1000),
                                    acceleration_rig_mm_per_frame2=distribution(np.linalg.norm(np.diff(position,n=2,axis=0),axis=1)*1000),
                                    rotation_step_deg=distribution(angles))
    for i,side in enumerate(('l','r')):
        hand=fk['hand_'+side];normal=normalized(hand[:,:3,:3]@normals[i]);signed=np.sum(normal*targets[:,i,2],axis=1)
        wrist=np.linalg.norm(hand[:,:3,3]-targets[:,i,0],axis=1)*1000
        elbow=np.linalg.norm(fk['lowerarm_'+side][:,:3,3]-targets[:,i,1],axis=1)*1000
        angle=np.degrees(np.arccos(np.clip(signed,-1,1)))
        sides[side]=dict(wrist_target_error_rig_mm=distribution(wrist),elbow_guide_error_rig_mm=distribution(elbow),
                         palm_normal_target_error_deg=distribution(angle),minimum_signed_palm_target_dot=float(signed.min()),
                         opened_minimum_signed_palm_target_dot=float(signed[opened>.8].min()))
        perframe[side]=dict(wrist_target_error_rig_mm=wrist.tolist(),elbow_guide_error_rig_mm=elbow.tolist(),
                            palm_normal_target_error_deg=angle.tolist(),signed_palm_target_dot=signed.tolist())
    step=np.degrees(np.abs(np.diff(q,axis=0)));accel=np.degrees(np.abs(np.diff(q,n=2,axis=0)));jerk=np.degrees(np.abs(np.diff(q,n=3,axis=0)))
    return dict(sides=sides,joint_motion=joint_motion,control_step_deg_per_frame=distribution(step),control_acceleration_deg_per_frame2=distribution(accel),
                control_jerk_deg_per_frame3=distribution(jerk),worst_step_destination=int(np.unravel_index(step.argmax(),step.shape)[0]+1),
                endpoint_controls_exact=bool(np.array_equal(q[0],q[-1])),
                endpoint_velocity_exact_zero=bool(np.array_equal(q[0],q[1]) and np.array_equal(q[-2],q[-1])),
                bounds_exact=bool(np.all(q>=model.lo) and np.all(q<=model.hi))),perframe


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sigma',type=float,default=4.);p.add_argument('--endpoint-frames',type=int,default=36)
    p.add_argument('--iterations',type=int,default=18);p.add_argument('--velocity',type=float,default=8.);p.add_argument('--acceleration',type=float,default=60.)
    args=p.parse_args();assert not args.out.exists();args.out.mkdir(parents=True)
    authorities={str(path.resolve()):sha(path) for path in (args.source/'FIT_ROWS.json',args.source/'NATIVE_ARM_MODEL.json',args.source/'PALM_NORMALS.json',NATIVE,CASE/'macro_plan.json',Path(__file__))}
    rows=read(args.source/'FIT_ROWS.json');record=read(args.source/'NATIVE_ARM_MODEL.json');palms=read(args.source/'PALM_NORMALS.json')
    assert len(rows)==433 and [r['frame'] for r in rows]==list(range(433))
    model=native_model(record);q=np.asarray([r['controls'] for r in rows]);assert q.shape==(433,12)
    assert np.array_equal(q[0],q[-1]) and np.all(q>=model.lo) and np.all(q<=model.hi)
    targets=np.asarray([[[r['targets'][s][part] for part in ('wrist','elbow','normal')] for s in ('l','r')] for r in rows])
    normals=np.asarray([palms[s]['signed_normal_hand_local'] for s in ('l','r')]);opened=openness(read(CASE/'macro_plan.json'),len(q))
    batch=batch_fk(model,q[[0,78,210,432]])
    fk_max_error=max(float(np.max(np.abs(model.fk(q[frame])[n]-batch[n][i])))
                     for i,frame in enumerate((0,78,210,432)) for n in ('hand_l','hand_r','lowerarm_l','lowerarm_r'))
    assert fk_max_error<1e-12
    baseline,baseline_rows=metrics(model,q,targets,normals,opened)
    start=time.monotonic();initial=initial_smoothing(q,args.sigma,args.endpoint_frames)
    initial_metrics,_=metrics(model,initial,targets,normals,opened)
    candidate,history=optimize(model,initial,targets,normals,opened,args.iterations,args.velocity,args.acceleration)
    proposed,proposed_rows=metrics(model,candidate,targets,normals,opened)
    assert proposed['bounds_exact'] and proposed['endpoint_controls_exact'] and proposed['endpoint_velocity_exact_zero']
    np.save(args.out/'CONTROLS.npy',candidate,allow_pickle=False)
    write(args.out/'CONTROLS.json',dict(schema='lord_r42_offline_continuous_controls/1',status='NUMERICAL_PROPOSAL_ONLY',
        fps=60,frames=list(range(433)),params=record['params'],controls=candidate.tolist(),
        source_fit_rows=dict(path=str((args.source/'FIT_ROWS.json').resolve()),sha256=sha(args.source/'FIT_ROWS.json')),
        unchanged_scope='Body and40 source-derived digit channels must be replayed unchanged by native builder. No Blender/scene/model/guard changes performed here.'))
    write(args.out/'PER_FRAME_METRICS.json',dict(baseline=baseline_rows,candidate=proposed_rows))
    assert authorities=={path:sha(path) for path in authorities}
    report=dict(schema='lord_r42_global_controls_smoothing/1',status='OFFLINE_NUMERICAL_PROPOSAL_NATIVE_AND_VISUAL_PENDING',
        claim='Owned motion_smoothing only. Full433-frame scalar-control trajectory; no source/native/model/production-helper edit.',
        method='Convex Gaussian scalar-control initialization plus eased endpoint return, then globally coupled damped Gauss-Newton with joint velocity/acceleration regularization, projected literal source bounds and fixed first/last2 poses. No independent per-frame branch solve.',
        settings=vars(args)|dict(source=str(args.source),out=str(args.out)),runtime_seconds=time.monotonic()-start,
        fk_batch_vs_actual_production_max_abs=fk_max_error,source_native_calibration_error=record['native_calibration_error'],
        baseline=baseline,smoothed_initial=initial_metrics,candidate=proposed,optimization_history=history,
        authorities=authorities,outputs={str((args.out/n).resolve()):sha(args.out/n) for n in ('CONTROLS.json','CONTROLS.npy','PER_FRAME_METRICS.json')},
        limitations='Rig-local joint targets and signed palm normals measured with production FK. Actual native RNA float32 replay, bone quaternion half-frame steps, equipped geometry/collisions, feet, saved-model preservation, cloth, motion pixels, author verdict and game acceptance remain unverified. Scalar steps/accelerations are diagnostics, not universal anatomy. Original targets already have nonzero residuals.')
    write(args.out/'REPORT.json',report)
    print(json.dumps(dict(report=str(args.out/'REPORT.json'),sha256=sha(args.out/'REPORT.json'),runtime_seconds=report['runtime_seconds'],baseline=baseline,candidate=proposed)))


if __name__=='__main__':main()
