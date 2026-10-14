"""Local coupled hand/weapon clearance on the complete preserved source action.

No scene/model edits. Whole-body clip, source prop slide and native human limits
stay unchanged. A smooth source-chest-front target displacement is fitted by
both shoulder/elbow chains; strict actual geometry is still needed afterward.
"""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,time
import numpy as np
from scipy.optimize import least_squares
REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
OLD=WORK/'mapping_review/reachable_overhead_v7'
NEW=WORK/'mapping_review/reachable_overhead_v16'
ACTUAL=WORK/'mapping_review/native_overhead_v12_popen_r1/output'
sys.path[:0]=[str(OWN),str(OWN.parent/'existing_actions')]
from arm_model import ArmModel
from strict_surface_contacts import contacts
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def unit(v):return v/np.linalg.norm(v)
def rotation(r):
    u,s,v=np.linalg.svd(r);return u@v
def points(m,p):return (np.c_[p,np.ones(len(p))]@np.asarray(m).T)[:,:3]
def smoother(t):
    t=np.clip(t,0.,1.);return t*t*t*(t*(t*6.-15.)+10.)

def main():
    NEW.mkdir(exist_ok=False);started=time.monotonic()
    plan=load(OLD/'PLAN.json');slide=load(OLD/'AXIAL_SLIDE_CONTRACT.json')
    assert sha(OLD/'PLAN.json')==slide['plan_sha256']=='c4dc988e4de3a7b808f1cf857024e91c6fddba915818c96485e6e97230808a5a'
    meta=load(WORK/'existing_actions/samples_v2/overhead.json');samples=np.load(meta['samples_file'])
    model=ArmModel(load(WORK/'inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
    grasp=np.array(plan['current_native_grasp']);mount=np.array(plan['current_actual_mace_mount']);spacing=plan['rows'][0]['controls'][-1]
    baseline=load(WORK/'calm_walk/native_probe_v2/BASELINE.json');head=np.r_[baseline['actual_mace_local_head'],1];butt=np.r_[baseline['actual_mace_local_butt'],1]
    length=plan['current_mace_pca_length_world_m'];phases=samples['phases']
    # Actual calibrated full interval needs at most72mm. Eight-mm target margin;
    # source action/targets outside the two smooth ramps remain exactly intact.
    excursion=.080*smoother((phases-31)/7)*(1-smoother((phases-50)/7))
    assert excursion[0]==excursion[-1]==0 and excursion.max()==.080
    waist=np.load(WORK/'mapping_review/reachable_overhead_v13_failed_capture/CALIBRATED_WAIST_WORLD.npz')
    provenance=load(ACTUAL/'source_provenance/SOURCE_PROVENANCE.json');assert sha(provenance['npz'])==provenance['npz_sha256']
    raw=np.load(provenance['npz']);mace=next(o for o in provenance['objects'] if o['name']=='Lord_Mace');mv=raw[mace['prefix']+'_raw_points'];mt=raw[mace['prefix']+'_raw_triangles']
    original=load(ACTUAL/'PARTIAL_CAPTURE_MAP.json');actual=np.load(ACTUAL/'PARTIAL_ACTUAL_SURFACES.npz');error=np.linalg.norm(waist['world'][:78]-actual[original['Lord_R14_Waist_Cushion']['prefix']+'_world'],axis=2)
    assert error.max()<2e-6
    def evaluate(v,row):
        world=np.array(row['arm_world']);fk=model.fk(v[:-1],False)
        r=world@fk['hand_r']@model.palms['r'];l=world@fk['hand_l']@model.palms['l']
        offset=grasp[:3,3].copy();offset[2]*=v[-1]/spacing
        goal=r[:3,3]+r[:3,:3]@offset;axis_goal=unit(r[:3,:3]@grasp[:3,2])
        W=world@fk['hand_r']@mount;axis=unit((W@head)[:3]-(W@butt)[:3]);W[:3,3]+=axis*row['source_axial_slide_world_m']
        return r,l,goal,axis_goal,W,(W@head)[:3],(W@butt)[:3],axis
    rows=[];hits=[];previous=np.array(plan['rows'][0]['controls']);previous_base=previous.copy();failures=[]
    for i,old in enumerate(plan['rows']):
        base=np.array(old['controls']);chest=samples['world'][i]@samples['pose'][i,meta['bones'].index('spine_03')]
        front=chest[:3,2].copy();front[2]=0.;direction=unit(unit(front)+np.array([0.,0.,1.]))
        shift=direction*excursion[i];target=np.array(old['right_cup_world'])+shift
        target_head=np.array(old['mace_head_world'])+shift;target_rotation=rotation(np.array(old['weapon_world'])[:3,:3])
        # Trust region does not replace or expand the immutable native limits.
        step=np.r_[np.full(len(model.start),np.radians(25)),.025]
        lo=np.maximum(np.r_[model.lo,.095]+1e-9,base-step);hi=np.minimum(np.r_[model.hi,.4]-1e-9,base+step)
        def residual(v):
            r,l,goal,axis_goal,W,h,b,axis=evaluate(v,old)
            pro=[float((p[:3,3]-b)@axis) for p in (r,l)]
            return np.r_[40000*(l[:3,3]-goal),4000*(unit(l[:3,2])-axis_goal),
                1500*(r[:3,3]-target),1000*(h-target_head),300*(rotation(W[:3,:3])-target_rotation).reshape(-1),
                12*(v-base),25*(v-(previous+base-previous_base)),[1000*max(0,.035-q) for q in pro],[1000*max(0,q-length+.09) for q in pro]]
        if excursion[i]==0:v=base.copy();nfev=0
        else:
            solve=least_squares(residual,np.clip(previous+base-previous_base,lo+1e-10,hi-1e-10),bounds=(lo,hi),max_nfev=120,ftol=1e-9,xtol=1e-10,gtol=1e-9)
            v=solve.x;nfev=int(solve.nfev)
        r,l,goal,axis_goal,W,h,b,axis=evaluate(v,old)
        row=copy.deepcopy(old);row.update(controls=v.tolist(),weapon_world=W.tolist(),mace_head_world=h.tolist(),mace_butt_world=b.tolist(),shaft_axis=axis.tolist(),right_cup_world=r[:3,3].tolist(),left_cup_world=l[:3,3].tolist(),hand_butt_distances_m=[float((p[:3,3]-b)@axis) for p in (r,l)],native_grasp_position_mm=float(np.linalg.norm(l[:3,3]-goal)*1000),native_grasp_axis_deg=float(np.degrees(np.arccos(np.clip(unit(l[:3,2])@axis_goal,-1,1)))),clearance_target_excursion_mm=float(excursion[i]*1000),clearance_head_target_mm=float(np.linalg.norm(h-target_head)*1000),clearance_right_target_mm=float(np.linalg.norm(r[:3,3]-target)*1000),maximum_control_correction_deg=float(np.max(abs(v[:-1]-base[:-1]))*180/np.pi),head_reference_mm=float(np.linalg.norm(h-old['source_led_head_target'])*1000),nfev=nfev)
        rows.append(row);previous=v;previous_base=base.copy()
        for kind,ok in [('cup_closure',row['native_grasp_position_mm']<.02 and row['native_grasp_axis_deg']<.02),('finite_haft',all(.025<d<length-.04 for d in row['hand_butt_distances_m']))]:
            if not ok:failures.append(dict(phase=old['source_phase'],kind=kind))
        c=contacts(points(W,mv),mt,waist['world'][i],waist['triangles'])
        if c['noncoplanar_crossing_pairs']:hits.append(dict(phase=old['source_phase'],pairs=c['noncoplanar_crossing_pairs']))
        if i%30==0 or i==180:print('COUPLED_FORWARD',old['source_phase'],'grip',row['native_grasp_position_mm'],'target',row['clearance_head_target_mm'],'waist',c['noncoplanar_crossing_pairs'],flush=True)
    controls=np.array([r['controls'] for r in rows]);assert np.array_equal(controls[0],np.array(plan['rows'][0]['controls'])) and np.array_equal(controls[-1],np.array(plan['rows'][-1]['controls']))
    assert np.all(controls>=np.r_[model.lo,.095]-1e-10) and np.all(controls<=np.r_[model.hi,.4]+1e-10)
    assert all(np.array_equal(r['controls'],plan['rows'][i]['controls']) for i,r in enumerate(rows) if excursion[i]==0)
    revised=copy.deepcopy(plan);revised.update(status='PROPOSED local coupled forward clearance; native/pixel review pending',recipe_sha256=sha(__file__),parent_v7_plan_sha256=sha(OLD/'PLAN.json'),rows=rows,maximum_grasp_position_mm=max(r['native_grasp_position_mm'] for r in rows),maximum_grasp_axis_deg=max(r['native_grasp_axis_deg'] for r in rows),maximum_control_correction_deg=max(r['maximum_control_correction_deg'] for r in rows),maximum_controller_step_deg=float(np.max(abs(np.diff(controls[:,:-1],axis=0)))*180/np.pi),maximum_correction_step_deg=float(np.max(abs(np.diff(controls[:,:-1]-np.array([r['controls'][:-1] for r in plan['rows']]),axis=0)))*180/np.pi),correction='Coupled shoulder/elbow target displacement along source horizontal front + world up,45deg; avoids unreachable downward projection;0..80mm C2 window31..57; original whole body and source axial slide unchanged; original native bound intersections, closed fists, neutral wrists and exact entry/recovery remain protected',limitations='Offline native-FK grasp plus calibrated waist LBS/transported rigid checks only. All actual native skinned geometry, grip rays, source fingerprint and current-model pixels remain required.')
    write(NEW/'PLAN.json',revised);newslide=copy.deepcopy(slide);newslide['plan_sha256']=sha(NEW/'PLAN.json');write(NEW/'AXIAL_SLIDE_CONTRACT.json',newslide)
    receipt=dict(status='REJECTED offline bounded clearance' if hits or failures else 'PASS offline local correction only; native/fullactor review pending',plan_sha256=sha(NEW/'PLAN.json'),recipe_sha256=sha(__file__),waist_calibration_samples=78,waist_calibration_max_um=float(error.max()*1e6),samples=181,bad=hits,failures=failures,maximum_grasp_position_mm=revised['maximum_grasp_position_mm'],maximum_grasp_axis_deg=revised['maximum_grasp_axis_deg'],maximum_control_correction_deg=revised['maximum_control_correction_deg'],maximum_controller_step_deg=revised['maximum_controller_step_deg'],maximum_head_target_error_mm=max(r['clearance_head_target_mm'] for r in rows),maximum_correction_step_deg=revised['maximum_correction_step_deg'],elapsed_seconds=time.monotonic()-started)
    write(NEW/'CLEARANCE_FIT.json',receipt)
    assert not hits and not failures,'Local coupled path failed waist/grasp/finite guards'
    assert revised['maximum_correction_step_deg']<2.,'Forward correction switches a controller branch too abruptly'
    spec=importlib.util.spec_from_file_location('unchanged_rigid_gate',OWN/'check_actual_rigid_v7.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.OWN=NEW;gate.main()
    print('COMPLETE_COUPLED_CLEARANCE',NEW,'seconds',round(time.monotonic()-started,2),flush=True)
if __name__=='__main__':main()
