"""Bind reviewed R34 evidence; record the author's R33 rejection separately."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=HERE/'out';UNIT=ROOT/'art/sentinel'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def main():
    scene=HERE/'Sentinel_Alert_Idle_R34.blend';h=sha(scene)
    audit=read(HERE/'audit.json');fresh=read(HERE/'saved_scene_audit.json');continuity=read(HERE/'continuity.json');scope=read(HERE/'scope_audit.json');visual=read(HERE/'visual_review.json')
    for name in ('audit','saved_scene_audit','continuity','scope_audit','media_audit','visual_review','diagnostic_receipt','hand_review_receipt','review_inputs'):
        assert read(HERE/(name+'.json'))['candidate_sha256']==h,name
    assert audit['contacts_pass'] and audit['samples']==241 and audit['loop_matrix_error']<2e-5
    assert fresh['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved'] and fresh['source_action_count']==175
    assert continuity['loop_endpoint_matrix_error']<2e-5 and continuity['largest_native_step_deg']<2
    assert scope['pass'] and scope['samples']==241
    assert min(v for r in audit['records'] for v in r['sole_min_m'].values())>=0 and max(r['finger_local_error'] for r in audit['records'])<2e-5
    assert visual['status']=='reviewed' and not visual['remaining_defects']
    for view,row in read(HERE/'media_audit.json')['views'].items():
        assert sha(HERE/row['path'])==row['sha256'] and row['duration_ms']==8070 and row['source_samples']==121 and row['decoded_frames']>=120,view
    assert read(HERE/'hand_review_receipt.json')['script_sha256']==sha(HERE/'hands.py')
    assert read(HERE/'diagnostic_receipt.json')['script_sha256']==sha(HERE/'diagnostic.py')
    for path,digest in read(HERE/'review_inputs.json')['source_inputs'].items():assert sha(ROOT/path)==digest,('changed render input',path)
    case_path=ROOT/'art/reference_workflow/cases/sentinel-alert-arm-r34/case.json';case=read(case_path)
    previous_path=ROOT/'art/reference_workflow/cases/sentinel-alert-idle-r33/case.json';previous=read(previous_path)
    case['allowed_changes']=['Only right upperarm/lowerarm local channels in one separate corrected alert idle','Alternate whole-arm bend-plane branch and four-degree outward shoulder adjustment for sleeve clearance']
    case['protected_details']=['All 175 old actions, including accepted shooting actions present in this source','All local channels outside right upperarm/lowerarm, including hand and fingers','All world bone matrices outside right arm subtree, scan and breathing timing, stance and left bow carry','Geometry, weights, UVs, materials, rig rest and native mounts; accepted R29 RAM-only bow recipe']
    case['candidate']={'path':scene.relative_to(ROOT).as_posix(),'sha256':h}
    ref=case['reference'];ref['exact_equipment_match']=False;ref['visual_audition']='reviewed'
    ref['equipment_mismatch']='Original unarmed Quaternius head scan has no current armor, quiver, shield or recurve; right-arm correction is specific to dressed Sentinel.'
    ref['adaptation_plan']='Preserve the R33 source-derived broad horizontal scan and original breathing unchanged. Original UAL2 source audition evidence reused because that reference motion is unchanged. Native original R6 upper-arm frame guides bend-plane selection; actual index/pinky landmarks and rendered palm establish facing. Reject distal-only 180-degree roll because it visibly spirals the sleeve. Fit the entire upper/lower chain together, preserving hand/finger local matrices, with four-degree outward shoulder clearance. Frozen R33 is a rejected source, not a quality reference.'
    ref['evidence']=previous['reference']['evidence']
    for e in ref['evidence']:assert sha(ROOT/e['path'])==e['sha256'] and e['opened']
    case['phase_mapping']=previous['phase_mapping'];phases=case['required_phases']
    case['evidence']=[]
    for name,views,covered,note in [('fixed_views_cycle.jpg',['front','left','right','rear','quarter','game'],phases,'Six fixed views across full loop')]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v],phases,'Every decoded frame of complete 15fps loop') for v in ('front','left','right','rear','close','game')]+[('diagnostic_arms_0001.png',['right'],['ready'],'Native right arm exposed by hiding back gear only for diagnostic render'),('after_hand_front.png',['front'],['ready'],'Native hand/cuff close-up'),('after_hand_side.png',['right'],['ready'],'Native side palm/thumb close-up'),('hand_before_after.jpg',['front','right'],['ready'],'Identical cameras: rejected preserved R33 action versus corrected R34, source/candidate SHA in hand_review_receipt.json')]:
        p=OUT/name;case['evidence'].append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'candidate_sha256':h,'opened':True,'views':views,'phases':covered,'note':note})
    reports=[('protected_assets','saved_scene_audit.json',{'old_actions':175,'native_matrix_max_error':fresh['native_matrix_max_error']},'Fresh native assets/rest/material/weight/UV/mount/action checks; not cloth simulation.'),('motion_continuity','continuity.json',{k:v for k,v in continuity.items() if isinstance(v,(int,float)) and not isinstance(v,bool)},continuity['limitations']),('scope_preservation','scope_audit.json',scope['values'],scope['limitations']),('contact_geometry','audit.json',{'arm_pairs':sum(r['arm_pairs'] for r in audit['records']),'contained':sum(r['contained'] for r in audit['records']),'bow_string_pairs':sum(sum(r['prop_pairs'].values()) for r in audit['records']),'arm_quiver_pairs':sum(sum(r['quiver_arm_pairs'].values()) for r in audit['records']),'sole_min_m':min(v for r in audit['records'] for v in r['sole_min_m'].values()),'loop_error':audit['loop_matrix_error']},audit['limitations']),('palm_facing','audit.json',{'min_inward_dot':min(r['palm_inward_dot'] for r in audit['records']),'max_world_up_dot':max(r['palm_world_up_dot'] for r in audit['records'])},'Actual index/pinky finger-base cross-product sign checked against rendered palm. Inward >0.9 and world-up <0.15 are this pose regression gates, not medical ROM or anatomical certification.')]
    case['measurements']=[{'category':cat,'status':'pass','sample_count':241,'values':values,'limitations':limits,'candidate_sha256':h,'report':{'path':(HERE/name).relative_to(ROOT).as_posix(),'sha256':sha(HERE/name)}} for cat,name,values,limits in reports]
    case['visual_review']=visual;case['author_review']={'status':'not_reviewed','candidate_sha256':h,'evidence':None};write(case_path,case)
    words='His right arm is twisted with the palm up'
    previous['author_review']={'status':'changes_requested','candidate_sha256':previous['candidate']['sha256'],'evidence':{'date':'2026-10-04','author_words':words}}
    previous['visual_review']['remaining_defects']=['Author identified twisted palm-up right arm after Codex static review; wrist-swing metric missed palm facing. Corrected separately in R34.']
    previous['visual_review']['author_addendum']='Preserve original observations as review history; subsequent author feedback supersedes right-arm quality conclusion.'
    write(previous_path,previous)
    path=UNIT/'CURRENT_REVIEW.json';tracker=read(path)
    tracker.update(date='2026-10-04',current_candidate=scene.relative_to(UNIT).as_posix(),current_candidate_sha256=h,current_candidate_note='R34 corrects rejected R33 right-arm twist/palm facing; same slow alert scan and left bow carry. Pending author review; approved shooting checkpoints retained.',request=words,status='pending_author_corrected_alert_idle_review',preview='review/alert_arm_r34/out/fixed_views_cycle.jpg',side_preview='review/alert_arm_r34/out/right_0001.png',whole_figure='review/alert_arm_r34/out/fixed_views_cycle.jpg',arm_diagnostic='review/alert_arm_r34/out/hand_before_after.jpg',animation_front_preview='review/alert_arm_r34/sentinel_alert_front_r34.gif',animation_side_preview='review/alert_arm_r34/sentinel_alert_right_r34.gif',changed_actions=['Sentinel_Alert_Idle_R34'])
    tracker['next_review']={'action':'alert_idle','status':'ready_for_author_review','review':'review/alert_arm_r34','candidate_sha256':h}
    feedback={'date':'2026-10-04','author_words':words,'status':'right_arm_correction_requested','candidate':'review/alert_r33/Sentinel_Alert_Idle_R33.blend','candidate_sha256':previous['candidate']['sha256'],'scope':'R33 alert right-arm palm facing; no alert-idle approval inferred.'}
    if feedback not in tracker['author_verdict_history']:tracker['author_verdict_history'].append(feedback)
    tracker['latest_motion_feedback']=feedback
    for row in tracker['motion_reviews']:
        if row.get('action')=='Sentinel_Alert_Idle_R33':row.update(status='author_rejected_right_arm_twist',author_note=words,replacement='review/alert_arm_r34')
    tracker['motion_reviews']=[r for r in tracker['motion_reviews'] if r.get('action')!='Sentinel_Alert_Idle_R34']
    tracker['motion_reviews'].append({'action':'Sentinel_Alert_Idle_R34','review':'review/alert_arm_r34','candidate':scene.relative_to(UNIT).as_posix(),'candidate_sha256':h,'status':'pending_author_visual_review','duration_s':8,'contact_samples':241,'scope':'Whole right-arm branch correction with small outward shoulder fit; palm facing and all native samples checked. Scan, left carry and hand/finger local channels preserved.'})
    write(path,tracker)
    print('R34 evidence bound to',h)
if __name__=='__main__':main()
