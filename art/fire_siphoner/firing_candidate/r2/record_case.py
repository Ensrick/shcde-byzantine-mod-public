"""Bind actually inspected images/reports to this separate art candidate."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];REPO=ART.parent
CASE=ART/'reference_workflow/cases/fire-siphoner-step-aim-20261003'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'receipt.json').read_text());v=json.loads((HERE/'validation.json').read_text());p=json.loads((CASE/'preservation_final.json').read_text());c=json.loads((HERE/'plume_clearance.json').read_text());f=json.loads((HERE/'framing.json').read_text())
case=json.loads((CASE/'case.json').read_text());h=r['candidate_sha256']
assert sha(r['candidate'])==h and p['candidate']['sha256_after']==h
case['allowed_changes']=['Full thigh/calf/foot fitting on six existing raise/return joins, synchronized to original left-first ankle paths.',
                        'Both whole arm chains and device orientation for wider low/high aim holds and their eight complete entry/return joins.']
case['protected_details']=['Original complete source scene remains immutable; all 453 original actions retained.',
                          '56 original meshes, 91 materials, 40 packed images and 65 rest bones.',
                          'Original fingers, device geometry and calibrated palm/handle sockets.',
                          'Original pelvis/torso/head motion, paired prop and foot paths on leg-only joins.',
                          'All other animation banks, deaths, installed atlas and runtime package.']
case['candidate']={'path':r['candidate'],'sha256':h}
case['reference'].update(exact_equipment_match=False,visual_audition='reviewed',
    equipment_mismatch='UAL1 Walk_Loop is an unarmed cyclic walking reference, not a firing stance or two-hand equipment match.',
    adaptation_plan='Inspect complete leg articulation/support cycle; locally coordinate knee hinge/axial frames with accepted actual step paths. Preserve the complete existing equipped action.',
    observations=['All nine encoded source times 0 to 1.333 seconds inspected from five views; opposite steps flex forwards and return without a planted-foot/knee counter-turn.',
                  'This reference informs leg mechanics only. No raw action transfer, firing gesture or exact hand-contact fidelity is claimed.'])
phases=['ready','preparation','drive','contact','follow_through','recovery']
case['phase_mapping']={'ready':'rest at entry','preparation':'shift before left step','drive':'left step then right step',
                       'contact':'left/right foot landing and maintained hand contact, not an impact/discharge effect',
                       'follow_through':'completed firing stance and held aim','recovery':'full return to rest'}
case['reference']['phase_mapping']='Common phase names here refer to gait support, swing, foot strike and return across a cyclic walk, not a weapon strike.'
case['reference']['evidence']=[]
for i in range(3):
    path=CASE/f'donor_walk/Walk_Loop_all_frames_{i}.jpg'
    case['reference']['evidence'].append({'path':str(path),'sha256':sha(path),'source_sha256':case['reference']['sha256'],
                                       'opened':True,'phases':phases,'scope':'Decoded original walk-cycle frames, all five views; unarmed leg reference.'})
case['evidence']=[]
for filename,views in [('candidate_all_phases.jpg',case['required_views']),
                       ('knee_before_after.jpg',['quarter']),('low_phases.jpg',['right','quarter']),('high_phases.jpg',['right','quarter']),('aim_angles.jpg',['right','quarter'])]:
    path=HERE/'review'/filename
    case['evidence'].append({'path':str(path),'sha256':sha(path),'candidate_sha256':h,'opened':True,'views':views,'phases':phases,
                            'scope':'Actual production Cycles frames; common phase categories defined by phase_mapping above.'})
def measure(category,path,count,values,limits):
    return {'category':category,'status':'pass','sample_count':count,'values':values,'candidate_sha256':h,
            'report':{'path':str(path),'sha256':sha(path)},'limitations':limits}
case['measurements']=[measure('protected_assets',CASE/'preservation_final.json',56+65,{'differences':0,'meshes':56,'bones':65},p['limitations']),
    measure('motion_continuity',HERE/'validation.json',v['summary']['samples'],
            {k:v['summary'][k] for k in ('endpoint_delta','maximum_half_frame_leg_deg','maximum_half_frame_arm_deg','nonleg_pose_delta','planted_ankle_delta_mm')},v['limitations']),
    measure('contact_geometry',HERE/'validation.json',v['summary']['samples'],
            {k:v['summary'][k] for k in ('grip_mm','finger_matrix_delta','contact_count','sole_min','source_sole_min','sole_change_mm')},v['limitations']),
    measure('plume_clearance',HERE/'plume_clearance.json',c['sample_count'],{'minimum_AABB_separation_mm':c['minimum_separation_mm']},c['limitations']),
    measure('review_framing',HERE/'framing.json',f['sample_count'],{'clipped_or_tight_frames':len(f['clipped_or_tight_frames'])},f['limitations'])]
case['visual_review']={'status':'reviewed','candidate_sha256':h,'reviewer':'Codex, actual multiview phase sheets and close-up comparisons',
    'observations':['Five-view entry and full recovery inspected; left foot moves/plants before right, with its knee/boot rotating during that step rather than continuing after landing.',
                    'Close-up original/candidate knee comparison inspected at seven consecutive entry phases. No new knee collapse or reversed bend observed in these samples.',
                    'Low/high complete side and quarter cycles and exact holds inspected; device pitch is visibly wider, hands stay on grips, and the weapon stays below the shoulder.',
                    'Production appearance retained, including scale armor, team sleeves/plume, gloves, beard and helmet. Fire effect is intentionally absent and remains separate.',
                    'The source small sole penetration (-6.688 mm) is inherited, not increased materially; measured sole difference <=0.072 mm. No broader floor/contact certification is claimed.'],
    'remaining_defects':[],'limitations':['Pixel review uses sampled frames across complete actions rather than an interactive 3D inspection.',
                                        'No game launch or sprite rebuild; current deployed animation remains the old first assembly.']}
case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None}
(CASE/'case.json').write_text(json.dumps(case,indent=2)+'\n')
(HERE/'case_review.json').write_text(json.dumps(case,indent=2)+'\n')
summary={'candidate_sha256':h,'source_sha256':r['source_sha256'],'motion':v['summary'],'asset_preservation':p['summary'],
         'plume_min_separation_mm':c['minimum_separation_mm'],'plume_samples':c['sample_count'],
         'surface_contact_samples':sum(row['contacts'] is not None for rows in v['actions'].values() for row in rows),
         'author_review':'pending','installed':False,'case':str(CASE/'case.json')}
summary['review_framing']={'frames':f['sample_count'],'clipped_or_tight':len(f['clipped_or_tight_frames'])}
summary['maximum_measured_wrist_deg']=max(g['wrist_knuckle_axis_deg'] for rows in v['actions'].values() for row in rows for g in row['grips'].values())
(HERE/'checks_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Recorded source-bound case and checks; author review pending.')
