"""Actual G79 row13, exact production extraction and unchanged grip predicate.

No Blender/BVH/native work. Narrow candidate changes only intersection-point
deduplication, keeping the original barycentric and physical grip criteria.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,ast,datetime,hashlib,json,sys
import numpy as np
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[6]
sys.path.insert(0,str(OWN.parent))
from contact_points_v3 import corrected_points
UNIT=OWN.parents[2];LEGACY=UNIT/'greeting'
FAILED=Path('D:/CodexArtWork/Lord_Greeting_R41/actor_r1')
RUN=Path('D:/CodexArtWork/Lord_Greeting_R41/actor_run_r1')
FREEZE=Path('D:/CodexArtWork/Lord_Greeting_R41/actor_inputs_r1/FREEZE.json')
HELPER=REPO/'art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py'
CRITICAL=LEGACY/'greeting_critical_v8.py'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def point_function(candidate=False):
    if candidate:return corrected_points(HELPER)
    text=HELPER.read_text()
    if candidate:
        old='np.linalg.norm(position - old) < 1e-7'
        assert text.count(old)==1;text=text.replace(old,'np.linalg.norm(position - old) < 1e-10')
    function=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='points')
    env={'np':np};exec(compile(ast.Module(body=[function],type_ignores=[]),str(HELPER),'exec'),env)
    return env['points']

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    assert not args.out.exists();args.out.mkdir(parents=True)
    assert sha(HELPER)=='d057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'
    assert sha(CRITICAL)=='0df561fb0b786e649d42593b31a10c94089e0dcb55d1aa9303d4f695010b45fa'
    spec=json.loads(FREEZE.read_text());assert all(sha(p)==h for p,h in spec['sha256'].items())
    collected=datetime.datetime.now(datetime.timezone.utc).isoformat()
    proof_files=[FREEZE,RUN/'COMPLETE.json',RUN/'blender.log',FAILED/'critical_checks/phase_013.json',FAILED/'geometry/COMPLETE_PREFIX.json',
        FAILED/'geometry/POSES_NATIVE.jsonl',FAILED/'ORIGINAL_SOURCE_PRE_FIT.json',FAILED/'source_provenance/SOURCE_PROVENANCE.json',
        FAILED/'source_provenance/SOURCE_PROVENANCE.npz',HELPER,CRITICAL,Path(__file__),OWN.parent/'contact_points_v3.py']
    proof_files += [FAILED/'geometry/durable_surface_rows'/name for name in ('Lord_Mace.npy','Lord_R30_Original_Closed_Hands.npy')]
    evidence={str(p):sha(p) for p in proof_files};meta=json.loads((FAILED/'source_provenance/SOURCE_PROVENANCE.json').read_text())
    rows={row['name']:row for row in meta['objects']};observed=json.loads((FAILED/'critical_checks/phase_013.json').read_text())
    assert observed['frame']==6.5 and observed['violations']==[{'kind':'weapon_nonshaft_or_nonpalm_hand_surface','object':'Lord_R30_Original_Closed_Hands','pairs':[[9431,1567]]}]
    witness=next(row for row in observed['holding_contact_witnesses'] if row['mace_face']==9431 and row['hand_face']==1567)
    assert witness['original_shaft_face'] and witness['genuine_hand_face'] and not witness['allowed']
    with np.load(meta['npz'],allow_pickle=False) as archive:
        triangles={name:archive[rows[name]['prefix']+'_evaluated_triangles'].copy() for name in ('Lord_Mace','Lord_R30_Original_Closed_Hands')}
    geometry={name:np.load(FAILED/'geometry/durable_surface_rows'/(name+'.npy'),mmap_mode='r')[13].copy() for name in triangles}
    a=geometry['Lord_Mace'][triangles['Lord_Mace'][9431]];b=geometry['Lord_R30_Original_Closed_Hands'][triangles['Lord_R30_Original_Closed_Hands'][1567]]
    old,new=point_function(False),point_function(True);oldpoints=np.asarray(old(a,b));newpoints=np.asarray(new(a,b))
    assert oldpoints.shape==(1,3) and newpoints.shape==(2,3)
    length=float(np.linalg.norm(newpoints[0]-newpoints[1]));assert 7.2e-8<length<7.4e-8
    assert np.min(np.linalg.norm(newpoints-oldpoints[0],axis=1))<1e-12
    # Current source calibration is reconstructed from captured native matrices.
    # Mathutils float32 inverses are not executed offline; compare observed
    # radial/axial values and disclose measured reconstruction error below.
    original=json.loads((FAILED/'ORIGINAL_SOURCE_PRE_FIT.json').read_text());source=original['source_joints']['Lord_R26_Original_Quaternius_Arm_Rig']
    palm_path=next(Path(p) for p in spec['sha256'] if p.replace('\\','/').endswith('carry_skirt_r28/arms_v9/candidate.json'))
    palms=json.loads(palm_path.read_text())['palms'];hand=np.asarray(source['world'])@np.asarray(source['pose']['hand_r'])
    native_mace=np.asarray(rows['Lord_Mace']['original_matrix_world']);calibration=np.linalg.inv(native_mace)@hand@np.asarray(palms['r'])
    pose=json.loads((FAILED/'geometry/POSES_NATIVE.jsonl').read_text().splitlines()[13]);inverse=np.linalg.inv(np.asarray(pose['mace_world']))
    local=(inverse@np.column_stack((newpoints,np.ones(2))).T).T[:,:3]
    native_local=np.asarray(witness['locus']['local_points'][0]);assert np.min(np.linalg.norm(local-native_local,axis=1))<1e-12
    span=float(np.linalg.norm(local-native_local,axis=1).max());native=witness['locus'];band=observed['calibrated_source_hand_axial_band_m']
    # Axial coordinate and distance to a unit-axis line are1-Lipschitz. This
    # bound uses the ACTUAL current native first-point scalar, with no inferred
    # shaft origin/axis, so the80.97nm second endpoint cannot cross mm margins.
    native_bound={'local_segment_length_m':span,'radial_upper_bound_m':native['radial_max_m']+span,
        'axial_lower_bound_m':native['axial_min_m']-span,'axial_upper_bound_m':native['axial_max_m']+span}
    assert span>1e-9 and native_bound['radial_upper_bound_m']<.035 and native_bound['axial_lower_bound_m']>=band[0]-1e-6 and native_bound['axial_upper_bound_m']<=band[1]+1e-6
    namespace={'np':np};definition=next(n for n in ast.parse(CRITICAL.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='GreetingCritical')
    exec(compile(ast.Module(body=[definition],type_ignores=[]),str(CRITICAL),'exec'),namespace)
    checker=namespace['GreetingCritical'].__new__(namespace['GreetingCritical']);checker.shaft_point=calibration[:3,3]
    checker.shaft_axis=calibration[:3,2]/np.linalg.norm(calibration[:3,2]);checker.haft_range=observed['calibrated_source_hand_axial_band_m']
    checker.hand_faces={s:set(v) for s,v in observed['original_genuine_hand_faces'].items()};checker.haft_faces=set(observed['calibrated_haft_face_ids'])
    old_locus=checker.grip_locus(oldpoints,inverse);new_locus=checker.grip_locus(newpoints,inverse)
    calibration_error=max(abs(old_locus[key]-witness['locus'][key]) for key in ('radial_min_m','radial_max_m','axial_min_m','axial_max_m'))
    assert calibration_error<1e-6,('Reconstructed local calibration differs',calibration_error)
    cases=[]
    def check(name,actual,expected):
        cases.append({'name':name,'actual':bool(actual),'expected':expected});assert bool(actual)==expected,name
    check('actual_old_production_row13_baseline_RED',checker.holding_contact_allowed(9431,1567,oldpoints,inverse),False)
    check('actual_two_endpoint_candidate_row13',checker.holding_contact_allowed(9431,1567,newpoints,inverse),True)
    # Original source face typing and entire-segment cylinder/slab predicates.
    axis=checker.shaft_axis;normal=np.cross(axis,[1.,0,0]);normal/=np.linalg.norm(normal);origin=checker.shaft_point
    def segment(radius=.012,lo=0.,hi=.001):return [origin+axis*lo+normal*radius,origin+axis*hi+normal*radius]
    valid=segment();shaft=9431;genuine=1567
    check('empty_still_refused',checker.holding_contact_allowed(shaft,genuine,[],np.eye(4)),False)
    check('one_point_still_refused',checker.holding_contact_allowed(shaft,genuine,[valid[0]],np.eye(4)),False)
    check('repeated_zero_length_still_refused',checker.holding_contact_allowed(shaft,genuine,[valid[0],valid[0]],np.eye(4)),False)
    check('subnanometre_segment_still_refused',checker.holding_contact_allowed(shaft,genuine,[valid[0],valid[0]+axis*5e-10],np.eye(4)),False)
    check('outside35mm_still_refused',checker.holding_contact_allowed(shaft,genuine,segment(radius=.035001),np.eye(4)),False)
    check('one_endpoint_outside35mm_still_refused',checker.holding_contact_allowed(shaft,genuine,[valid[0],segment(radius=.035001)[1]],np.eye(4)),False)
    check('outside_lower_band_still_refused',checker.holding_contact_allowed(shaft,genuine,segment(lo=checker.haft_range[0]-2e-6),np.eye(4)),False)
    check('outside_upper_band_still_refused',checker.holding_contact_allowed(shaft,genuine,segment(hi=checker.haft_range[1]+2e-6),np.eye(4)),False)
    nonhand=next(i for i in range(len(triangles['Lord_R30_Original_Closed_Hands'])) if i not in checker.hand_faces['l']|checker.hand_faces['r'])
    nonshaft=next(i for i in range(len(triangles['Lord_Mace'])) if i not in checker.haft_faces)
    check('nonhand_still_refused',checker.holding_contact_allowed(shaft,nonhand,valid,np.eye(4)),False)
    check('nonshaft_head_or_decoration_still_refused',checker.holding_contact_allowed(nonshaft,genuine,valid,np.eye(4)),False)
    flat=np.array([[0.,0,0],[1,0,0],[0,1,0]])
    check('coplanar_ambiguous_extraction_still_empty',new(flat,flat)==[],True)
    check('coplanar_empty_locus_still_refused',checker.holding_contact_allowed(shaft,genuine,new(flat,flat),np.eye(4)),False)
    check('nonfinite_still_refused',checker.holding_contact_allowed(shaft,genuine,[[float('nan'),0,0],valid[1]],np.eye(4)),False)
    origin=checker.shaft_point;gap=2e-9
    plane=np.array([[-.03,0,0],[0,0,0],[-.03,.03,0]])+origin
    separate=np.array([[gap,0,0],[.03+gap,0,0],[gap,0,.03]])+origin
    tangent=np.array([[0.,0,0],[.03,0,0],[0,0,.03]])+origin
    check('actual2nm_disjoint_extraction_not_rescued',len(new(plane,separate))==len(old(plane,separate))==1,True)
    check('actual2nm_disjoint_grip_refused',checker.holding_contact_allowed(shaft,genuine,new(plane,separate),np.eye(4)),False)
    check('actual_exact_point_tangent_extraction_not_rescued',len(new(plane,tangent))==len(old(plane,tangent))==1,True)
    check('actual_exact_point_tangent_grip_refused',checker.holding_contact_allowed(shaft,genuine,new(plane,tangent),np.eye(4)),False)
    repeated=np.repeat(plane[:1],3,axis=0)
    check('degenerate_exact_fallback_refused',__import__('contact_points_v3').exact_positive_segment(repeated,separate) is None,True)
    np.savez_compressed(args.out/'ACTUAL_ROW13.npz',mace_triangle=a,hand_triangle=b,old_points=oldpoints,new_points=newpoints,mace_inverse=inverse,
        shaft_point=checker.shaft_point,shaft_axis=checker.shaft_axis,haft_range=checker.haft_range)
    assert all(sha(p)==h for p,h in evidence.items()),'Evidence changed during collection'
    receipt={'status':'PASS actual baseline RED/candidate numeric extraction; NO native or animation acceptance','collected_utc':collected,
        'evidence_stable_during_collection':True,'authority':evidence,'fixture_sha256':sha(args.out/'ACTUAL_ROW13.npz'),
        'actual_phase':6.5,'actual_pair':[9431,1567],'baseline_point_count':1,'candidate_point_count':2,'actual_segment_length_m':length,
        'candidate_delta':'Original points unchanged for every normal output. Only original1point invokes exact-rational strictly positive noncoplanar overlap+both-triangle endpoint containment. No zero/point/coplanar waiver; original1nm minimum/physical gates unchanged.',
        'old_locus':old_locus,'candidate_locus':new_locus,'native_calibration_reconstruction_max_scalar_error_m':calibration_error,'cases':cases,
        'current_native_entire_segment_conservative_bound':native_bound,
        'limits':'Actual durable native row13 triangles and recorded identities, exact production AST points/grip predicates. Current native scalar margins conservatively bound the complete segment independently of reconstructed calibration. Offline reconstructed calibration differs by reported floating-point amount; no Blender/BVH recomputation, full565 gate or final visual acceptance. Other phases still need native review.'}
    write(args.out/'RESULT.json',receipt);print(json.dumps({'status':receipt['status'],'cases':len(cases),'receipt_sha256':sha(args.out/'RESULT.json')}))
if __name__=='__main__':main()
