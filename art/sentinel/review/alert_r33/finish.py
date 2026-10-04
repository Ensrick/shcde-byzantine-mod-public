"""Record exact reviewed candidate evidence without inferring author approval."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=HERE/'out';UNIT=ROOT/'art/sentinel'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def main():
    scene=HERE/'Sentinel_Alert_Idle_R33.blend';h=sha(scene);audit=read(HERE/'audit.json');fresh=read(HERE/'saved_scene_audit.json');continuity=read(HERE/'continuity.json');media=read(HERE/'media_audit.json');visual=read(HERE/'visual_review.json')
    for data in (audit,fresh,continuity,media,visual):assert data['candidate_sha256']==h
    assert audit['contacts_pass'] and audit['samples']==241 and audit['loop_matrix_error']<2e-5
    assert fresh['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved'] and fresh['source_action_count']==174
    assert continuity['loop_endpoint_matrix_error']<2e-5 and continuity['largest_native_step_deg']<2
    assert min(v for r in audit['records'] for v in r['sole_min_m'].values())>=0 and max(r['finger_local_error'] for r in audit['records'])<2e-5
    assert visual['status']=='reviewed' and not visual['remaining_defects']
    for path,digest in read(HERE/'review_inputs.json')['source_inputs'].items():assert sha(ROOT/path)==digest,('changed render input',path)
    case_path=ROOT/'art/reference_workflow/cases/sentinel-alert-idle-r33/case.json';case=read(case_path)
    case['allowed_changes']=['Add one eight-second upright alert idle with slow source-derived horizontal scan','Fit relaxed arms and lowered bow carry without changing equipment geometry','Whole-root 3.2mm floor correction for the source upright pose']
    case['protected_details']=['All 174 existing actions and accepted shots','Body and gear geometry, weights, UVs, materials, rest rig and native mounts','Original finger local poses','Accepted R29 recurve law; vendor equipment loaded only in RAM']
    case['candidate']={'path':scene.relative_to(ROOT).as_posix(),'sha256':h}
    ref=case['reference'];ref['exact_equipment_match']=False;ref['visual_audition']='reviewed'
    ref['equipment_mismatch']='Original unarmed clip scans with head dipping and a leaned base stance. Current Sentinel wears cuirass, quiver and back shield and carries a recurve.'
    ref['adaptation_plan']='Retain broad original Idle_No_Loop horizontal excursions at source indices 0/5/10/15/24/30, mapped to 0/1.6/4.4/6.4/7.4/8 seconds; omit intermediate rapid head-shake reversals rejected in full-loop review. Remove head dip/roll and distribute yaw across torso 8%, neck 32%, head 60%; amplitude gain 1.5. Monotone PCHIP with zero turnaround slopes and measured endpoint closure. Upright R6 base with fitted arms and lowered bow. Original UAL1 torso-only breathing runs twice at four seconds; fingers and legs fixed. Failed horizontal carry, quiver intersection and full-key scan retained separately.'
    phases=['ready','preparation','drive','contact','follow_through','recovery']
    donor_phases={0:['ready','preparation','drive'],8:['drive','contact','follow_through'],16:['drive','contact','follow_through'],24:['follow_through','recovery','ready']}
    ref['evidence']=[{'path':(OUT/f'donor_complete_{j:02}.jpg').relative_to(ROOT).as_posix(),'sha256':sha(OUT/f'donor_complete_{j:02}.jpg'),'source_sha256':ref['sha256'],'phases':donor_phases[j],'opened':True} for j in (0,8,16,24)]
    case['phase_mapping']={'ready':'forward entry/closure','preparation':'first slow turn','drive':'look to side','contact':'scan extreme; no combat contact event','follow_through':'look toward opposite side','recovery':'return to forward entry'}
    case['evidence']=[{'path':(OUT/'fixed_views_cycle.jpg').relative_to(ROOT).as_posix(),'sha256':sha(OUT/'fixed_views_cycle.jpg'),'candidate_sha256':h,'opened':True,'views':['front','left','right','rear','quarter','game'],'phases':phases}]
    for view in ('front','left','right','rear','close','game'):
        path=OUT/f'decoded_{view}_complete.jpg';case['evidence'].append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'candidate_sha256':h,'opened':True,'views':['quarter' if view=='close' else view],'phases':phases})
    assert read(HERE/'diagnostic_receipt.json')['candidate_sha256']==h
    path=OUT/'diagnostic_arms_0001.png';case['evidence'].append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'candidate_sha256':h,'opened':True,'views':['right'],'phases':['ready'],'note':'Unobstructed shoulder-to-hand diagnostic; back shield/quiver hidden for this render only.'})
    reports=[('protected_assets','saved_scene_audit.json',241,{'old_actions':174,'native_matrix_max_error':fresh['native_matrix_max_error']},'Freshly reopened native digest/rest/material/weight/UV/mount/action checks. Not a cloth simulation.'),('motion_continuity','continuity.json',241,{k:v for k,v in continuity.items() if isinstance(v,(int,float)) and not isinstance(v,bool)},continuity['limitations']),('contact_geometry','audit.json',241,{'arm_pairs':sum(r['arm_pairs'] for r in audit['records']),'contained':sum(r['contained'] for r in audit['records']),'bow_string_pairs':sum(sum(r['prop_pairs'].values()) for r in audit['records']),'arm_quiver_pairs':sum(sum(r['quiver_arm_pairs'].values()) for r in audit['records']),'sole_min_m':min(v for r in audit['records'] for v in r['sole_min_m'].values()),'loop_error':audit['loop_matrix_error']},audit['limitations'])]
    case['measurements']=[{'category':category,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':(HERE/name).relative_to(ROOT).as_posix(),'sha256':sha(HERE/name)}} for category,name,count,values,limits in reports]
    case['visual_review']=visual;case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(case_path,case)
    path=UNIT/'CURRENT_REVIEW.json';tracker=read(path)
    tracker['current_candidate']=scene.relative_to(UNIT).as_posix();tracker['current_candidate_note']='R33 eight-second upright alert idle, lowered bow and slow look around; pending author review. Approved R27 level and R31 up/down shots retained. R32 optional ready idle remains unapproved.'
    tracker['preview']='review/alert_r33/out/fixed_views_cycle.jpg';tracker['request']="Ok, I don't know if that's necessary, let's see an alert idle looking around slowly"
    tracker['status']='pending_author_alert_idle_review';tracker['side_preview']='review/alert_r33/out/left_0001.png';tracker['whole_figure']=tracker['preview']
    tracker['changed_actions']=['Sentinel_Alert_Idle_R33'];tracker['next_review']={'action':'alert_idle','status':'ready_for_author_review','review':'review/alert_r33','candidate_sha256':h}
    for row in tracker['motion_reviews']:
        if row.get('action')=='Sentinel_Ready_Idle_R32':row['author_note']='Author questioned whether ready-to-attack idle is needed; requested separate alert idle. No approval inferred.'
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action')!='Sentinel_Alert_Idle_R33']
    tracker['motion_reviews'].append({'action':'Sentinel_Alert_Idle_R33','review':'review/alert_r33','candidate':scene.relative_to(UNIT).as_posix(),'candidate_sha256':h,'status':'pending_author_visual_review','duration_s':8,'contact_samples':241,'scope':'Primary original Quaternius horizontal excursions spaced across eight seconds, intermediate head shakes omitted; upright stance, fitted lowered bow and arms, native preservation and six complete views.'});write(path,tracker)
    line='Sentinel R33 alert idle: eight-second original Quaternius horizontal scan on upright stance with lowered bow; all 174 existing actions protected. Full equipped contacts at 241 native frames, six complete decoded pixel sequences, fresh native preservation and loop closure checked. Author approval pending; see art/sentinel/review/alert_r33.'
    if line.encode() not in (ROOT/'DESIGN.md').read_bytes():
        with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
    print('R33 evidence bound to',h)
if __name__=='__main__':main()
