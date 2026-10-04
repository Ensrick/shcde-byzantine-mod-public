"""Bind exact R35 evidence and preserve separate author verdicts."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];UNIT=ROOT/'art/sentinel';MEDIA=Path('D:/CodexArtReviews/sentinel_alert_elbow_r35');OUT=MEDIA/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
def main():
    scene=MEDIA/'Sentinel_Alert_Idle_R35.blend';h=sha(scene)
    records={n:read(HERE/(n+'.json')) for n in ('audit','saved_scene_audit','continuity','scope_audit','media_audit','visual_review','diagnostic_receipt','hand_review_receipt','review_inputs')}
    for n,r in records.items():assert r['candidate_sha256']==h,n
    audit=records['audit'];fresh=records['saved_scene_audit'];continuity=records['continuity'];scope=records['scope_audit'];visual=records['visual_review']
    assert audit['contacts_pass'] and audit['samples']==241 and audit['loop_matrix_error']<2e-5
    assert fresh['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved'] and fresh['source_action_count']==176
    assert continuity['loop_endpoint_matrix_error']<2e-5 and continuity['largest_native_step_deg']<2 and scope['pass'] and scope['samples']==241
    assert min(v for r in audit['records'] for v in r['sole_min_m'].values())>=0 and max(r['finger_local_error'] for r in audit['records'])<2e-5
    assert min(r['right_signed_elbow_deg'] for r in audit['records'])>20 and max(r['right_signed_elbow_deg'] for r in audit['records'])<45
    assert visual['status']=='reviewed' and not visual['remaining_defects']
    for path,digest in records['review_inputs']['source_inputs'].items():assert sha(ROOT/path)==digest,('changed input',path)
    for name in ('hands','diagnostic'):assert records['hand_review_receipt' if name=='hands' else 'diagnostic_receipt']['script_sha256']==sha(HERE/(name+'.py'))
    for view,row in records['media_audit']['views'].items():assert sha(MEDIA/row['path'])==row['sha256'] and row['duration_ms']==8070 and row['source_samples']==121 and row['decoded_frames']>=120,view
    case_path=ROOT/'art/reference_workflow/cases/sentinel-alert-elbow-r35/case.json';case=read(case_path);previous_path=ROOT/'art/reference_workflow/cases/sentinel-alert-arm-r34/case.json';previous=read(previous_path)
    case['allowed_changes']=['Only right upperarm/lowerarm local channels in a separate corrected alert idle','Original positive elbow bend branch with rearward pole and 30-degree flexion; independent 27.67-degree forearm pronation','Six-degree outward shoulder fitting for selected armor clearance']
    case['protected_details']=['All 176 old actions and separate accepted shooting checkpoints','All other local channels, including hand/finger poses; all bone worlds outside right arm','Eight-second scan, original breathing, left bow carry and stance','Mesh, material, weights, UVs, rest rig and mounts; accepted RAM-only R29 recurve recipe']
    case['candidate']={'path':rel(scene),'sha256':h};case['phase_mapping']=previous['phase_mapping']
    ref=case['reference'];ref.update(exact_equipment_match=False,visual_audition='reviewed',equipment_mismatch='Original unarmed Quaternius scan lacks current cuirass, shield, quiver and recurve; arm correction must fit actual equipment.',adaptation_plan='Unchanged R33 source-derived scan and original breathing retain original human-source audition evidence. Restore original native R6 positive hinge direction rather than accepting R34 opposite branch. Fit relaxed 30-degree flexion with a rearward elbow pole, then separately pronate distal forearm 27.67 degrees for inward palm. Hand/finger local matrices are protected. Native R6 frame is a reference guide, and dressed pixels/signed bend are independently inspected; rejected R34 is not a quality benchmark.',evidence=previous['reference']['evidence'])
    for e in ref['evidence']:assert sha(ROOT/e['path'])==e['sha256'] and e['opened']
    phases=case['required_phases'];case['evidence']=[]
    entries=[('fixed_views_cycle.jpg',['front','left','right','rear','quarter','game'],phases,'Six views across complete loop')]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v],phases,'Every decoded 15fps frame of the eight-second loop') for v in ('front','left','right','rear','close','game')]+[('diagnostic_arms_0001.png',['right'],['ready'],'Unobstructed entire right arm; gear hidden only for this render'),('after_hand_front.png',['front'],['ready'],'Native shoulder-to-hand close-up'),('after_hand_side.png',['right'],['ready'],'Native true side elbow and palm'),('hand_before_after.jpg',['front','right'],['ready'],'Identical-camera rejected R34 versus corrected R35; before action hash preserved in source receipt')]
    for name,views,covered,note in entries:
        p=OUT/name;case['evidence'].append({'path':rel(p),'sha256':sha(p),'candidate_sha256':h,'opened':True,'views':views,'phases':covered,'note':note})
    reports=[('protected_assets','saved_scene_audit',{'old_actions':176,'native_matrix_max_error':fresh['native_matrix_max_error']},'Fresh native geometry/rest/material/weight/UV/mount/action checks; no cloth simulation.'),('motion_continuity','continuity',{k:v for k,v in continuity.items() if isinstance(v,(int,float)) and not isinstance(v,bool)},continuity['limitations']),('scope_preservation','scope_audit',scope['values'],scope['limitations']),('contact_geometry','audit',{'arm_pairs':sum(r['arm_pairs'] for r in audit['records']),'contained':sum(r['contained'] for r in audit['records']),'bow_string_pairs':sum(sum(r['prop_pairs'].values()) for r in audit['records']),'arm_quiver_pairs':sum(sum(r['quiver_arm_pairs'].values()) for r in audit['records']),'sole_min_m':min(v for r in audit['records'] for v in r['sole_min_m'].values())},audit['limitations']),('signed_elbow_and_palm','audit',{'signed_elbow_min_deg':min(r['right_signed_elbow_deg'] for r in audit['records']),'signed_elbow_max_deg':max(r['right_signed_elbow_deg'] for r in audit['records']),'palm_inward_min_dot':min(r['palm_inward_dot'] for r in audit['records']),'palm_up_max_dot':max(r['palm_world_up_dot'] for r in audit['records'])},'Actual upper-arm hinge axis and shoulder/elbow/wrist positions, original index/pinky landmarks. Positive 20–45 degrees and inward >0.9 are scoped regression criteria, not medical ROM; visual skin review required.')]
    case['measurements']=[{'category':cat,'status':'pass','sample_count':241,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for cat,name,values,limits in reports]
    case['visual_review']=visual;case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(case_path,case)
    words="His elbow seems bent out too much like it's locked or almost double jointed on the right arm"
    previous['author_review']={'status':'changes_requested','candidate_sha256':previous['candidate']['sha256'],'evidence':{'date':'2026-10-04','author_words':words}}
    previous['visual_review']['remaining_defects']=['Author rejected right elbow as locked/double-jointed. R34 opposite bend-plane branch reversed original signed elbow flexion despite palm/unsigned-angle passes; corrected separately in R35.']
    previous['visual_review']['author_addendum']='Original static observations retained as history; later author feedback supersedes elbow quality conclusion.';write(previous_path,previous)
    p=UNIT/'CURRENT_REVIEW.json';tracker=read(p);feedback={'date':'2026-10-04','author_words':words,'status':'right_elbow_correction_requested','candidate':previous['candidate']['path'],'candidate_sha256':previous['candidate']['sha256'],'scope':'R34 right-elbow bend; no alert-idle approval inferred.'}
    tracker.update(date='2026-10-04',current_candidate=scene.as_posix(),current_candidate_sha256=h,current_candidate_note='R35 relaxed elbow with original positive bend direction and independent inward palm; complete alert idle awaiting author review. Native/render files on D: because C: was nearly full; accepted shooting checkpoints retained.',request=words,status='pending_author_corrected_alert_elbow_review',preview=(OUT/'fixed_views_cycle.jpg').as_posix(),whole_figure=(OUT/'fixed_views_cycle.jpg').as_posix(),side_preview=(OUT/'right_0001.png').as_posix(),arm_diagnostic=(OUT/'hand_before_after.jpg').as_posix(),animation_front_preview=(MEDIA/'sentinel_alert_front_r35.gif').as_posix(),animation_side_preview=(MEDIA/'sentinel_alert_right_r35.gif').as_posix(),changed_actions=['Sentinel_Alert_Idle_R35'])
    tracker['next_review']={'action':'alert_idle','status':'ready_for_author_review','review':'review/alert_elbow_r35','candidate_sha256':h};tracker['latest_motion_feedback']=feedback
    if feedback not in tracker['author_verdict_history']:tracker['author_verdict_history'].append(feedback)
    for row in tracker['motion_reviews']:
        if row.get('action')=='Sentinel_Alert_Idle_R34':row.update(status='author_rejected_right_elbow_bend',author_note=words,replacement='review/alert_elbow_r35')
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action')!='Sentinel_Alert_Idle_R35']
    tracker['motion_reviews'].append({'action':'Sentinel_Alert_Idle_R35','review':'review/alert_elbow_r35','candidate':scene.as_posix(),'candidate_sha256':h,'status':'pending_author_visual_review','duration_s':8,'contact_samples':241,'scope':'Original positive elbow hinge with relaxed 30-degree bend; palm adjusted through separate forearm pronation. Full-cycle selected dressed contacts and protected-channel checks, six complete views.'});write(p,tracker)
    line='Sentinel R35: author rejected R34 right elbow as locked/double-jointed. Restore original positive signed elbow bend, relaxed 30-degree flexion, separate inward-palm forearm pronation; scan and shooting approvals preserved. New review pending; art/sentinel/review/alert_elbow_r35.'
    if line.encode() not in (ROOT/'DESIGN.md').read_bytes():
        with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
    print('R35 evidence bound to',h)
if __name__=='__main__':main()
