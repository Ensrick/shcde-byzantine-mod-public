"""Bind inspected pixel evidence and measured coverage to the exact candidate."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];UNIT=ROOT/'art/sentinel';OUT=HERE/'out'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def evidence(path,views,phases,h):return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'candidate_sha256':h,'opened':True,'views':views,'phases':phases}
def main():
    scene=HERE/'Sentinel_Ready_Idle_R32.blend';h=sha(scene);audit=read(HERE/'audit.json');fresh=read(HERE/'saved_scene_audit.json');continuity=read(HERE/'continuity.json');media=read(HERE/'media_audit.json')
    for r in [audit,fresh,continuity,media]:assert r['candidate_sha256']==h
    assert audit['contacts_pass'] and audit['samples']==301 and audit['loop_matrix_error']<2e-5
    assert fresh['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
    assert continuity['loop_endpoint_matrix_error']<2e-5 and continuity['largest_native_step_deg']<1
    assert min(v for r in audit['records'] for v in r['sole_min_m'].values())>=0
    assert max(r['finger_local_error'] for r in audit['records'])<2e-5
    for path,digest in read(HERE/'review_inputs.json')['source_inputs'].items():assert sha(ROOT/path)==digest,('changed render input',path)
    visual=read(HERE/'visual_review.json');assert visual['candidate_sha256']==h and visual['status']=='reviewed'
    case_path=ROOT/'art/reference_workflow/cases/sentinel-ready-idle-r32/case.json';case=read(case_path)
    case['allowed_changes']=['Add one complete breathing ready-idle action and dependent constant braced bow RAM adapter']
    case['protected_details']=['All 173 existing actions','Body/gear mesh, UV, weight, material and rest rig data','Original finger poses','R29 bow law and vendor equipment provenance']
    case['candidate']={'path':scene.relative_to(ROOT).as_posix(),'sha256':h}
    case['reference']['exact_equipment_match']=False
    case['reference']['equipment_mismatch']='Original unarmed donor has a forward-leaning base stance and relaxed arm swing; the Sentinel carries the accepted recurve, quiver and back shield in a bow-ready hold.'
    case['reference']['visual_audition']='reviewed'
    case['reference']['equipment_adaptation']='Unarmed forward-leaning donor: transfer original torso/head breathing deltas to accepted equipped bow-ready stance; arms follow torso with fixed local holds. Pelvis/feet/fingers retained. Donor arm/clavicle delta transfer rejected for skin intersections.'
    case['reference']['adaptation_plan']=case['reference']['equipment_adaptation']+' Measured endpoint residual closed with quintic cyclic correction.'
    case['reference']['evidence']=[{'path':(OUT/f'donor_complete_{j:02}.jpg').relative_to(ROOT).as_posix(),'sha256':sha(OUT/f'donor_complete_{j:02}.jpg'),'source_sha256':case['reference']['sha256'],'phases':['ready','preparation','drive','contact','follow_through','recovery'],'opened':True} for j in (0,8,16,24)]
    phases=['ready','preparation','drive','contact','follow_through','recovery']
    case['phase_mapping']={'ready':'cycle entry/closure','preparation':'inhalation begins','drive':'chest rises','contact':'breathing peak, no combat contact event','follow_through':'exhalation','recovery':'return to ready'}
    case['evidence']=[evidence(OUT/'fixed_views_cycle.jpg',['front','left','right','rear','quarter','game'],phases,h)]
    for view in ('front','left','right','rear','close','game'):
        case['evidence'].append(evidence(OUT/f'decoded_{view}_complete.jpg',['quarter' if view=='close' else view],phases,h))
    numeric_continuity={k:v for k,v in continuity.items() if isinstance(v,(int,float)) and not isinstance(v,bool)}
    reports=[('protected_assets','saved_scene_audit.json',151,{'old_actions':173,'native_matrix_max_error':fresh['native_matrix_max_error']},'Saved protected asset digest/rest/material/mount/action preservation; not a cloth or posed collision check.'),('motion_continuity','continuity.json',151,numeric_continuity,continuity['limitations']),('contact_geometry','audit.json',301,{'arm_pairs':sum(r['arm_pairs'] for r in audit['records']),'contained':sum(r['contained'] for r in audit['records']),'bow_string_pairs':sum(sum(r['prop_pairs'].values()) for r in audit['records']),'sole_min_m':min(v for r in audit['records'] for v in r['sole_min_m'].values()),'loop_error':audit['loop_matrix_error']},audit['limitations'])]
    case['measurements']=[{'category':category,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':(HERE/name).relative_to(ROOT).as_posix(),'sha256':sha(HERE/name)}} for category,name,count,values,limits in reports]
    case['visual_review']=visual;case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(case_path,case)
    tracker_path=UNIT/'CURRENT_REVIEW.json';tracker=read(tracker_path)
    tracker['current_candidate']=scene.relative_to(UNIT).as_posix();tracker['current_candidate_note']='R32 complete bow-ready breathing idle, pending author review. Accepted R31 up/down and R27 level shots retained.'
    tracker['preview']='review/idle_r32/out/fixed_views_cycle.jpg';tracker['request']='Good, we can use this. Next'
    tracker['changed_actions']=['Sentinel_Ready_Idle_R32'];tracker['next_review']={'action':'bow_ready_idle','status':'ready_for_author_review','review':'review/idle_r32','candidate_sha256':h}
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action')!='Sentinel_Ready_Idle_R32']
    tracker['motion_reviews'].append({'action':'Sentinel_Ready_Idle_R32','review':'review/idle_r32','status':'pending_author_visual_review','duration_s':2.5,'contact_samples':301,'scope':'Original donor torso/head breathing on accepted equipped ready stance; measured cyclic residual correction; arms follow torso, supported legs and original fingers preserved; six fixed views.'})
    write(tracker_path,tracker)
    if b'Sentinel R32 bow-ready idle: complete 2.5s' not in (ROOT/'DESIGN.md').read_bytes():
        with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:f.write('\nSentinel R32 bow-ready idle: complete 2.5s breathing loop using original Quaternius Idle_Loop torso/head deltas with accepted equipped ready holds. Initial donor arm/clavicle deltas rejected for skin contact; final 301 sampled equipped checks passed and all six complete decoded pixel sequences reviewed. All 173 old actions preserved; author idle, sprites/carrier timing and live-game acceptance remain pending. See art/sentinel/review/idle_r32.\n')
    print('R32 review bound to',h)
if __name__=='__main__':main()
