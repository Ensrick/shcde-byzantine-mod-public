"""Complete coupled clearance curve; no framewise branch selection or rig edits."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,time
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import BSpline
from scipy.sparse import lil_matrix
REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39');OLD=WORK/'mapping_review/reachable_overhead_v7';NEW=WORK/'mapping_review/reachable_overhead_v19';ACTUAL=WORK/'mapping_review/native_overhead_v12_popen_r1/output'
sys.path[:0]=[str(OWN),str(OWN.parent/'existing_actions')]
from arm_model import ArmModel
from attack_batch import AttackBatch,unit_many,rotation_many
from strict_surface_contacts import contacts
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def unit(v):return v/np.linalg.norm(v)
def points(m,p):return (np.c_[p,np.ones(len(p))]@np.asarray(m).T)[:,:3]
def smoother(t):
    t=np.clip(t,0.,1.);return t*t*t*(t*(t*6.-15.)+10.)
def main():
    NEW.mkdir(exist_ok=False);started=time.monotonic();plan=load(OLD/'PLAN.json');slide=load(OLD/'AXIAL_SLIDE_CONTRACT.json')
    assert sha(OLD/'PLAN.json')==slide['plan_sha256']=='c4dc988e4de3a7b808f1cf857024e91c6fddba915818c96485e6e97230808a5a'
    meta=load(WORK/'existing_actions/samples_v2/overhead.json');source=np.load(meta['samples_file']);phases=source['phases']
    model=ArmModel(load(WORK/'inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
    baseline=load(WORK/'calm_walk/native_probe_v2/BASELINE.json');head=np.r_[baseline['actual_mace_local_head'],1];butt=np.r_[baseline['actual_mace_local_butt'],1]
    base=np.array([r['controls'] for r in plan['rows']]);worlds=np.array([r['arm_world'] for r in plan['rows']]);grasp=np.array(plan['current_native_grasp']);length=plan['current_mace_pca_length_world_m']
    engine=AttackBatch(model,worlds,grasp,base[0,-1],plan['current_actual_mace_mount'],head,butt,[r['source_axial_slide_world_m'] for r in plan['rows']])
    chest=source['world']@source['pose'][:,meta['bones'].index('spine_03')];front=chest[:,:3,2].copy();front[:,2]=0.;direction=unit_many(unit_many(front)+np.array([0.,0.,1.]))
    amplitude=.130*smoother((phases-31)/7)*(1-smoother((phases-50)/7));shift=direction*amplitude[:,None]
    right_base=np.array([r['right_cup_world'] for r in plan['rows']]);head_base=np.array([r['mace_head_world'] for r in plan['rows']]);rotation_base=rotation_many(np.array([r['weapon_world'] for r in plan['rows']])[:,:3,:3])
    knots=np.r_[np.repeat(31.,4),np.linspace(31.,57.,22)[1:-1],np.repeat(57.,4)]
    B=BSpline.design_matrix(np.clip(phases,31.,57.),knots,3).toarray()[:,3:-3]
    assert B.shape==(181,18) and np.all(B[phases<=31]==0) and np.all(B[phases>=57]==0)
    active=np.flatnonzero(B.sum(1)>0);nc=B.shape[1];nd=base.shape[1]
    # Every spline coefficient is bounded by the tightest original native margin
    # across its entire support. Positive basis weights sum <=1, so all complete
    # poses remain inside the original limits, not just knot poses.
    lower=np.r_[model.lo,.095];upper=np.r_[model.hi,.4];trust=np.r_[np.full(12,np.radians(30)),.025]
    clo=np.empty((nc,nd));chi=np.empty_like(clo)
    for j in range(nc):
        support=B[:,j]>0;clo[j]=np.maximum(np.max(lower-base[support],axis=0),-trust);chi[j]=np.minimum(np.min(upper-base[support],axis=0),trust)
    assert np.all(clo<0) and np.all(chi>0)
    widths=36;speed_indices=np.arange(61,115);curve_indices=np.arange(61,114)
    nrows=len(active)*widths+len(speed_indices)*nd+len(curve_indices)*nd;sparsity=lil_matrix((nrows,nc*nd),dtype=int)
    for row,i in enumerate(active):
        cols=np.concatenate([np.arange(j*nd,(j+1)*nd) for j in np.flatnonzero(B[i])]);sparsity[row*widths:(row+1)*widths,cols]=1
    offset=len(active)*widths
    for ri,i in enumerate(speed_indices):
        js=np.flatnonzero((B[i]!=0)|(B[i+1]!=0))
        for d in range(nd):sparsity[offset+ri*nd+d,js*nd+d]=1
    offset+=len(speed_indices)*nd
    for ri,i in enumerate(curve_indices):
        js=np.flatnonzero((B[i]!=0)|(B[i+1]!=0)|(B[i+2]!=0))
        for d in range(nd):sparsity[offset+ri*nd+d,js*nd+d]=1
    sparsity=sparsity.tocsr();coeff=np.array(load(WORK/'mapping_review/reachable_overhead_v18/PLAN.json')['coefficient_controls']);stages=[]
    assert coeff.shape==(nc,nd) and np.all(coeff>=clo) and np.all(coeff<=chi)
    def residual(flat,fraction):
        delta=B@flat.reshape(nc,nd);v=base+delta;f,r,l,goal,axis_goal,W,h,b,axis=engine.evaluate(v)
        projections=np.column_stack([np.einsum('ni,ni->n',c[:,:3,3]-b,axis) for c in (r,l)])
        rows=np.column_stack([6000*(l[:,:3,3]-goal),600*(unit_many(l[:,:3,2])-axis_goal),
            1200*(r[:,:3,3]-right_base-fraction*shift),35*(h-head_base-fraction*shift),
            8*(rotation_many(W[:,:3,:3])-rotation_base).reshape(181,9),1*delta,
            1500*np.maximum(0,.035-projections)])
        assert rows.shape==(181,widths)
        speed=140*np.diff(delta,axis=0)[speed_indices];curvature=400*np.diff(delta,n=2,axis=0)[curve_indices]
        result=np.r_[rows[active].ravel(),speed.ravel(),curvature.ravel()];assert len(result)==nrows
        return result
    for fraction in (1.,):
        fit=least_squares(lambda x:residual(x,fraction),coeff.ravel(),bounds=(clo.ravel(),chi.ravel()),jac_sparsity=sparsity,x_scale='jac',tr_solver='lsmr',max_nfev=120,ftol=1e-7,xtol=1e-8,gtol=1e-7)
        coeff=fit.x.reshape(nc,nd);stages.append(dict(fraction=fraction,nfev=fit.nfev,cost=fit.cost,message=fit.message));print('GLOBAL_COUPLED_STAGE',fraction,'nfev',fit.nfev,'cost',fit.cost,'seconds',round(time.monotonic()-started,2),flush=True)
    seed=base+B@coeff;frames,right,left,goal,axis_goal,weapon,heads,butts,axes=engine.evaluate(seed)
    # Whole-curve result is the pose reference. Tiny independent closure repair
    # may only stay within1.5deg/3mm of that reference, never choose a new branch.
    repaired=seed.copy();repairs=[]
    for i in active:
        ref=seed[i].copy();target_right=right[i,:3,3].copy();target_head=heads[i].copy();target_rot=rotation_many(weapon[i:i+1,:3,:3])[0]
        radius=np.r_[np.full(12,np.radians(1.5)),.003];lo=np.maximum(lower+1e-9,ref-radius);hi=np.minimum(upper-1e-9,ref+radius)
        def local(v):
            trial=seed.copy();trial[i]=v;f,r,l,g,a,W,h,b,axis=engine.evaluate(trial)
            return np.r_[40000*(l[i,:3,3]-g[i]),4000*(unit(l[i,:3,2])-a[i]),1000*(r[i,:3,3]-target_right),1000*(h[i]-target_head),200*(rotation_many(W[i:i+1,:3,:3])[0]-target_rot).ravel(),20*(v-ref)]
        fit=least_squares(local,np.clip(ref,lo+1e-10,hi-1e-10),bounds=(lo,hi),max_nfev=60,ftol=1e-9,xtol=1e-10,gtol=1e-9);repaired[i]=fit.x;repairs.append(float(np.max(abs(fit.x[:-1]-ref[:-1]))*180/np.pi))
    f,r,l,goal,axis_goal,W,h,b,axis=engine.evaluate(repaired);rows=[];bad=[];failures=[]
    waist=np.load(WORK/'mapping_review/reachable_overhead_v13_failed_capture/CALIBRATED_WAIST_WORLD.npz');provenance=load(ACTUAL/'source_provenance/SOURCE_PROVENANCE.json');assert sha(provenance['npz'])==provenance['npz_sha256'];raw=np.load(provenance['npz']);mace=next(o for o in provenance['objects'] if o['name']=='Lord_Mace');mv=raw[mace['prefix']+'_raw_points'];mt=raw[mace['prefix']+'_raw_triangles']
    for i,old in enumerate(plan['rows']):
        rec=copy.deepcopy(old);pos=float(np.linalg.norm(l[i,:3,3]-goal[i])*1000);ang=float(np.degrees(np.arccos(np.clip(unit(l[i,:3,2])@axis_goal[i],-1,1))));finite=[float((c[i,:3,3]-b[i])@axis[i]) for c in (r,l)]
        rec.update(controls=repaired[i].tolist(),weapon_world=W[i].tolist(),mace_head_world=h[i].tolist(),mace_butt_world=b[i].tolist(),shaft_axis=axis[i].tolist(),right_cup_world=r[i,:3,3].tolist(),left_cup_world=l[i,:3,3].tolist(),hand_butt_distances_m=finite,native_grasp_position_mm=pos,native_grasp_axis_deg=ang,clearance_target_excursion_mm=float(amplitude[i]*1000),clearance_head_target_mm=float(np.linalg.norm(h[i]-head_base[i]-shift[i])*1000));rows.append(rec)
        if pos>=.02 or ang>=.02 or not all(.025<d<length-.04 for d in finite):failures.append(dict(phase=old['source_phase'],grip_mm=pos,grip_deg=ang,finite=finite))
        c=contacts(points(W[i],mv),mt,waist['world'][i],waist['triangles'])
        if c['noncoplanar_crossing_pairs']:bad.append(dict(phase=old['source_phase'],pairs=c['noncoplanar_crossing_pairs']))
    assert np.all(repaired>=lower-1e-10) and np.all(repaired<=upper+1e-10)
    assert np.array_equal(repaired[amplitude==0],base[amplitude==0])
    correction_step=float(np.max(abs(np.diff(repaired[:,:-1]-base[:,:-1],axis=0)))*180/np.pi)
    result=copy.deepcopy(plan);result.update(status='GLOBAL COUPLED FORWARD/UP CORRECTION; native/pixels pending',recipe_sha256=sha(__file__),parent_v7_plan_sha256=sha(OLD/'PLAN.json'),rows=rows,stages=stages,coefficient_controls=coeff.tolist(),maximum_grasp_position_mm=max(row['native_grasp_position_mm'] for row in rows),maximum_grasp_axis_deg=max(row['native_grasp_axis_deg'] for row in rows),maximum_control_correction_deg=float(np.max(abs(repaired[:,:-1]-base[:,:-1]))*180/np.pi),maximum_controller_step_deg=float(np.max(abs(np.diff(repaired[:,:-1],axis=0)))*180/np.pi),maximum_correction_step_deg=correction_step,maximum_grip_repair_deg=max(repairs),source_body_unchanged=True,correction='Complete smooth additive coupled native controller curve over31..57; horizontal source-front/world-up45deg targets. Original whole body and source axial slide unchanged. Positive cubic coefficient support bounds imply unchanged native limits; exact endpoints and controls outside window. Tiny final grip projection <=1.5deg, no wrist/finger channels/model edits.',limitations='Offline FK and calibrated waist predictor only; all actual native anatomy/surfaces/haft rays/finger precision and current-model pixels remain required.')
    write(NEW/'PLAN.json',result);newslide=copy.deepcopy(slide);newslide['plan_sha256']=sha(NEW/'PLAN.json');write(NEW/'AXIAL_SLIDE_CONTRACT.json',newslide)
    receipt=dict(status='REJECTED offline' if bad or failures or correction_step>=2 else 'PASS offline only',plan_sha256=sha(NEW/'PLAN.json'),samples=181,bad=bad,failures=failures,maximum_correction_step_deg=correction_step,maximum_controller_step_deg=result['maximum_controller_step_deg'],maximum_control_correction_deg=result['maximum_control_correction_deg'],maximum_grip_repair_deg=max(repairs),maximum_grasp_position_mm=result['maximum_grasp_position_mm'],maximum_grasp_axis_deg=result['maximum_grasp_axis_deg'],elapsed_seconds=time.monotonic()-started);write(NEW/'CLEARANCE_FIT.json',receipt)
    assert not bad and not failures and correction_step<2,'Global correction failed waist/grasp/finite/smooth guards'
    spec=importlib.util.spec_from_file_location('unchanged_rigid_gate',OWN/'check_actual_rigid_v7.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.OWN=NEW;gate.main();print('COMPLETE_GLOBAL_CLEARANCE',NEW,flush=True)
if __name__=='__main__':main()
