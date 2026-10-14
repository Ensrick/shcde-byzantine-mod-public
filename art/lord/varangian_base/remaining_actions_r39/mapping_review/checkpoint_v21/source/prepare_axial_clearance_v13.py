"""Narrow source-led prop-slide correction for the actual G41 butt/waist contact.

Offline only. Preserve original V7/V12 controls and all actual source evidence.
This proves only the calibrated LBS waist predictor and transported rigid parts;
the corrected whole actor still requires native geometry and visual review.
"""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,time
import numpy as np

REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
OLD=WORK/'mapping_review/reachable_overhead_v7'
NEW=WORK/'mapping_review/reachable_overhead_v13'
ACTUAL=WORK/'mapping_review/native_overhead_v12_popen_r1/output'
sys.path.insert(0,str(OWN))
from strict_surface_contacts import contacts
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def points(m,p):return (np.c_[p,np.ones(len(p))]@np.asarray(m).T)[:,:3]
def smoother(t):
    t=np.clip(t,0.,1.);return t*t*t*(t*(t*6.-15.)+10.)

def main():
    started=time.monotonic();NEW.mkdir(exist_ok=False)
    plan=load(OLD/'PLAN.json');slide=load(OLD/'AXIAL_SLIDE_CONTRACT.json')
    assert sha(OLD/'PLAN.json')==slide['plan_sha256']=='c4dc988e4de3a7b808f1cf857024e91c6fddba915818c96485e6e97230808a5a'
    failure=load(ACTUAL/'FAILURE.json');assert failure['completed_native_phases']==78 and not failure['arm_keys_written'] and not failure['native_saved']
    assert failure['source_sha256']==plan['current_native_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
    provenance=load(ACTUAL/'source_provenance/SOURCE_PROVENANCE.json')
    assert sha(provenance['npz'])==provenance['npz_sha256']
    raw=np.load(provenance['npz']);capture=np.load(ACTUAL/'PARTIAL_ACTUAL_SURFACES.npz');mapping=load(ACTUAL/'PARTIAL_CAPTURE_MAP.json')
    geometry=load(WORK/'existing_actions/current_geometry_v1/RESULT.json')
    meta=load(WORK/'existing_actions/samples_v2/overhead.json');source=np.load(meta['samples_file'])
    waist=next(o for o in provenance['objects'] if o['name']=='Lord_R14_Waist_Cushion')
    assert waist['evaluated_to_raw_identity'] and waist['group_names']==['spine_01','pelvis','spine_02']
    assert [(m['type'],m['preserve_volume']) for m in waist['modifiers']]==[('ARMATURE',False),('COLLISION',None)]
    p=waist['prefix'];verts=raw[p+'_raw_points'];weights=raw[p+'_raw_weights'];triangles=raw[p+'_raw_triangles']
    assert np.max(abs(weights.sum(1)-1))<1e-7
    Q=np.linalg.inv(np.array(geometry['body_world']))@np.array(waist['original_matrix_world'])
    homogeneous=np.c_[verts,np.ones(len(verts))];waist_world=np.zeros((181,len(verts),4))
    for gi,bone in enumerate(waist['group_names']):
        rest=np.array(meta['rest'][bone]['matrix']);pose=source['pose'][:,meta['bones'].index(bone)]
        transforms=source['world']@pose@np.linalg.inv(rest)@Q
        waist_world+=np.einsum('pv,fkv->fpk',homogeneous,transforms)*weights[None,:,gi,None]
    actual=capture[mapping[waist['name']]['prefix']+'_world']
    calibration=np.linalg.norm(waist_world[:78,:,:3]-actual,axis=2)
    # This measures predictor correspondence, not a widened native body gate.
    assert calibration.max()<2e-6
    mace=next(o for o in provenance['objects'] if o['name']=='Lord_Mace');mp=mace['prefix']
    mace_raw=raw[mp+'_raw_points'];mace_triangles=raw[mp+'_raw_triangles']
    assert mace['evaluated_to_raw_identity'] and not mace['modifiers']
    length=plan['current_mace_pca_length_world_m'];phases=source['phases']
    bump=.020*smoother((phases-32)/6)*(1-smoother((phases-50)/6))
    assert bump[0]==bump[-1]==0 and bump.max()==.020 and len(bump)==181
    revised=copy.deepcopy(plan);revised_slide=copy.deepcopy(slide);waist_hits=[];finite=[]
    revised['parent_v7_plan_sha256']=sha(OLD/'PLAN.json');revised['recipe_sha256']=sha(__file__)
    revised['status']='PROPOSED20mm AXIAL BUTT/WAIST CLEARANCE; unchanged source body/native arms/fists, native/pixels pending'
    revised['axial_clearance_correction']=dict(maximum_m=.020,ramp_up_source_phases=[32,38],plateau_source_phases=[38,50],ramp_down_source_phases=[50,56],method='C2 smootherstep location-only safety offset along unchanged actual shaft; source-led slide otherwise retained',reason='Actual G41 phase38.5 butt/waist intersection,49 exact noncoplanar pairs; calibrated waist path contacts38.5..49',protected='Exact original arm controls/cups/body/prop rotation/scale/parent/raw model and exact entry/terminal mount')
    for i,row in enumerate(revised['rows']):
        amount=float(bump[i]);axis=np.array(row['shaft_axis']);translation=axis*amount
        row['axial_clearance_correction_mm']=amount*1000
        row['weapon_world']=np.array(row['weapon_world']);row['weapon_world'][:3,3]+=translation;row['weapon_world']=row['weapon_world'].tolist()
        for key in ('mace_head_world','mace_butt_world'):row[key]=(np.array(row[key])+translation).tolist()
        row['head_reference_mm']=float(np.linalg.norm(np.array(row['mace_head_world'])-row['source_led_head_target'])*1000)
        row['source_axial_slide_world_m']+=amount
        row['hand_butt_distances_m']=[float(d-amount) for d in row['hand_butt_distances_m']]
        assert row['controls']==plan['rows'][i]['controls'] and row['arm_world']==plan['rows'][i]['arm_world']
        assert row['right_cup_world']==plan['rows'][i]['right_cup_world'] and row['left_cup_world']==plan['rows'][i]['left_cup_world']
        assert all(.025<d<length-.04 for d in row['hand_butt_distances_m'])
        finite.extend(row['hand_butt_distances_m'])
        world=points(row['weapon_world'],mace_raw)
        contact=contacts(world,mace_triangles,waist_world[i,:,:3],triangles)
        if contact['noncoplanar_crossing_pairs']:waist_hits.append(dict(source_phase=row['source_phase'],pairs=contact['noncoplanar_crossing_pairs']))
    assert not waist_hits,'Candidate still intersects calibrated original waist'
    revised_slide['fraction_delta']=(np.array(slide['fraction_delta'])+bump/length).tolist()
    revised_slide['source_fraction_delta_original']=slide['fraction_delta']
    revised_slide['axial_clearance_correction_m']=bump.tolist()
    revised_slide['formula']='Original source-scaled axial location law plus C2 butt/waist safety offset divided by actual shaft length; unchanged original prop rotation/scale/parent/inverse and exact original endpoint mount.'
    revised_slide['status']='PROPOSED source-led location-only slide +20mm safety offset, exact native grasp/geometry pending'
    write(NEW/'PLAN.json',revised);revised_slide['plan_sha256']=sha(NEW/'PLAN.json');write(NEW/'AXIAL_SLIDE_CONTRACT.json',revised_slide)
    write(NEW/'WAIST_PREDICTOR.json',dict(status='NO PREDICTED181 WAIST CROSSINGS; calibrated78 actual phases, not native/fullactor acceptance',recipe_sha256=sha(__file__),plan_sha256=sha(NEW/'PLAN.json'),actual_source_sha256=failure['source_sha256'],calibration_samples=78,calibration_max_um=float(calibration.max()*1e6),calibration_rms_um=float(np.sqrt(np.mean(calibration**2))*1e6),samples=181,minimum_finite_palm_to_butt_m=min(finite),bad=waist_hits,inputs={str(ACTUAL/n):sha(ACTUAL/n) for n in ['FAILURE.json','PARTIAL_ACTUAL_SURFACES.npz','PARTIAL_CAPTURE_MAP.json','source_provenance/SOURCE_PROVENANCE.json']},limitations='Full original source body/waist LBS predictor only. Post38.5 native torso/arms/fists/physical rays and all other skinned equipment still require actual evaluation. No render/actor/cloth/export/game approval.'))
    spec=importlib.util.spec_from_file_location('unchanged_rigid_gate',OWN/'check_actual_rigid_v7.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate);gate.OWN=NEW;gate.main()
    print('COMPLETE_AXIAL_CLEARANCE_PLAN',str(NEW),'seconds',round(time.monotonic()-started,2),flush=True)

if __name__=='__main__':main()
