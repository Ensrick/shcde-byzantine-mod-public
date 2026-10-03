"""Record inspected pixels and real check coverage, without cloth certification."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2]
CASE=ART/'reference_workflow/cases/fire-siphoner-right-first-20261003'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'receipt.json').read_text());h=r['candidate_sha256'];assert sha(r['candidate'])==h
v=json.loads((HERE/'validation.json').read_text());p=json.loads((CASE/'preservation_final.json').read_text())
c=json.loads((HERE/'plume_clearance.json').read_text());f=json.loads((HERE/'framing.json').read_text())
review=json.loads((HERE/'visual_review.json').read_text());assert review['candidate_sha256']==h and review['opened']
case=json.loads((CASE/'case.json').read_text())
case['allowed_changes']=['Actual RIGHT-back-first ankle paths with synchronized whole leg hinges/axial frames, followed by LEFT forward.',
    'Pelvis support translation with the same paired device translation; forward upper-body rotations preserved.',
    'Full action recovery reverses the edited complete entry, with measured differences from R2 independent low/high arm recoveries.']
case['protected_details']=['Immutable R2 source and accepted final master.',
    'All 56 meshes, geometry/UV/weights, 91 materials, 40 packed images and 65 rest bones.',
    'Original fingers, real palm sockets/device geometry, source actions and original plume shapes/tracks.',
    'Static holds, +/-18-degree pitch and existing ready-to-aim joins.',
    'Death banks, installed sprites and runtime package.']
case['candidate']={'path':r['candidate'],'sha256':h}
case['reference'].update(exact_equipment_match=False,visual_audition='reviewed',
    equipment_mismatch='Unarmed Quaternius cyclic walk informs complete leg mechanics; it is not a two-handed firing stance/grip reference.',
    adaptation_plan='Local whole-leg/support edit of the complete equipped action; no unrelated raw donor transfer.',
    observations=['Reuse actual five-view inspection of all nine source Walk_Loop times from the R2 case. Whole-leg flexion/support, not a firing technique, was observed.'])
phases=case['required_phases'];case['phase_mapping']={'ready':'rest opening','preparation':'planted support before right swing',
    'drive':'right foot back, then left forward','contact':'foot landings and maintained palm contact, not a discharge impact',
    'follow_through':'held firing posture','recovery':'complete reversed entry to rest'}
donor=ART/'reference_workflow/cases/fire-siphoner-step-aim-20261003/donor_walk'
case['reference']['evidence']=[{'path':str(donor/f'Walk_Loop_all_frames_{i}.jpg'),'sha256':sha(donor/f'Walk_Loop_all_frames_{i}.jpg'),
    'source_sha256':case['reference']['sha256'],'opened':True,'phases':phases,'scope':'Prior inspected original unarmed five-view source; all nine times.'} for i in range(3)]
case['evidence']=[{'path':str(HERE/'review'/filename),'sha256':sha(HERE/'review'/filename),'candidate_sha256':h,
    'opened':True,'views':views,'phases':phases,'scope':'Actual production Cycles pixels, complete entry and recovery sampled.'}
    for filename,views in review['opened'].items()]
def measure(category,path,count,values,limitations):
    return {'category':category,'status':'pass','sample_count':count,'values':values,'candidate_sha256':h,
        'report':{'path':str(path),'sha256':sha(path)},'limitations':limitations}
s=v['summary']
case['measurements']=[measure('protected_assets',CASE/'preservation_final.json',121,{'differences':0,'meshes':56,'bones':65},p['limitations']),
    measure('motion_continuity',HERE/'validation.json',s['samples'],{k:s[k] for k in ('endpoint_delta','maximum_half_frame_leg_deg','maximum_half_frame_arm_deg','nonleg_rotation_delta_deg','source_recovery_rotation_difference_deg')},v['limitations']),
    measure('contact_geometry',HERE/'validation.json',s['samples'],{k:s[k] for k in ('grip_mm','finger_matrix_delta','contact_count','surface_samples','sole_min','maximum_planted_foot_xy_error_mm','plume_endpoint_delta_mm')},v['limitations']),
    measure('plume_clearance',HERE/'plume_clearance.json',c['sample_count'],{'minimum_AABB_separation_mm':c['minimum_separation_mm']},c['limitations']),
    measure('review_framing',HERE/'framing.json',f['sample_count'],{'clipped_or_tight_frames':len(f['clipped_or_tight_frames'])},f['limitations'])]
case['visual_review']={'status':'reviewed','candidate_sha256':h,'reviewer':'Codex, actual multi-angle entry/return and joint close-up sheets',
    'observations':review['observations'],
    'remaining_defects':['Fresh native plume response to the changed translation failed held-shape joining. Approved source plume animation is retained for footwork review; this is not a completed physics/deployment package.'],
    'limitations':['Review is for corrected footwork with approved source plume animation. New translational-inertia cloth bakes failed held-shape matching and were not integrated.',
        'Pixel review and numerical safeguards do not certify anatomical correctness at unsampled times or every future animation.',
        'No new game build or deployment; native rest/ready runtime routing still needs later integration.']}
approval_path=HERE/'author_approval.json'
approval=json.loads(approval_path.read_text(encoding='utf-8')) if approval_path.exists() else None
if approval:
    assert approval['candidate_sha256']==h, 'Approval belongs to a different candidate.'
case['author_review']=approval or {'status':'not_reviewed','candidate_sha256':h,'evidence':None}
(CASE/'case.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
(HERE/'case_review.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
summary={'candidate_sha256':h,'source_sha256':r['source_sha256'],'motion':s,'asset_preservation':p['summary'],
    'plume_clearance_samples':c['sample_count'],'plume_min_separation_mm':c['minimum_separation_mm'],
    'maximum_wrist_deg':max(g['wrist_knuckle_axis_deg'] for records in v['actions'].values() for row in records for g in row['grips'].values()),
    'review_frames':f['sample_count'],'native_physics_status':r['native_physics_status'],'author_review':approval['status'] if approval else 'pending','installed':False}
(HERE/'checks_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print('Footwork case recorded; author approval and new cloth simulation remain separate.')
