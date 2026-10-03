"""Record scoped feedback and bind R24 measurements/media to the exact candidate."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];ROOT=ART.parent
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
    native=read(HERE/'saved_scene_audit.json');audit=read(HERE/'audit.json');media=read(HERE/'media_audit.json');scope=read(HERE/'scope_audit.json');pres=read(HERE/'preservation.json');visual=read(HERE/'visual_review.json')
    candidate=HERE/'Sentinel_Step_Arrow_R24.blend';digest=sha(candidate)
    assert all(x['candidate_sha256']==digest for x in (native,audit,media,scope,pres,visual))
    assert audit['contacts_pass'] and audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5
    assert max(audit['planted_ankle_max_drift_m'].values())<1e-4
    assert audit['string_length_max_error_m']<1e-6 and native['source_action_count']==165
    assert native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
    arrow=read(HERE/'alignment_summary.json');assert arrow['candidate_sha256']==digest and arrow['input_report_sha256']==sha(HERE/'audit.json')
    assert arrow['shaft_selected_count']>=8 and arrow['samples']>100
    assert arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001 and arrow['aim_max_deg']<.25 and arrow['rigid_error_max']<2e-5
    assert visual['remaining_defects']==[]
    tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker)
    words="Better, he doesn't step out quite enough, and we need to keep the arrow straigh"
    clarification=['in his hand','Toward the end of the motion, it looks like the arrow is dangling instead of pointing where he places it in the bow']
    previous=d.get('last_author_verdict');history=d.setdefault('author_verdict_history',[])
    if previous and previous not in history:history.append(previous)
    verdict={'date':'2026-10-03','candidate':'review/bow_continuity_r23/Sentinel_Continuous_Bow_R23.blend','candidate_sha256':pres['source_sha256'],'author_words':words,'clarifications':clarification,'scope':'Favorable R23 response with larger step and hand-arrow placement correction requested; no complete motion approval','status':'revision_requested'}
    d['last_author_verdict']=verdict;d['latest_motion_feedback']={'date':'2026-10-03','review':'review/bow_continuity_r23','author_quote':words,'clarifications':clarification,'status':'revision_requested','replacement_work':'review/step_arrow_r24','scope':verdict['scope']}
    d['bow_continuity_refinement']['author_review']='revision_requested'
    root='review/step_arrow_r24'
    d.update({'current_candidate':root+'/'+candidate.name,'current_candidate_sha256':digest,'current_candidate_note':'R24 larger supported step and rigid shaft aimed through the actual bow rest during placement; smooth R23 draw/recovery, fixed string and original natural hand/finger channels retained. Author review pending.',
              'request':words+'; '+'; '.join(clarification),'changed_actions':['Sentinel_Step_Arrow_R24'],'active_review':root,'status':'pending_author_visual_review','remaining_fit':audit['limitations'],
              'preserved':'Fresh R24 native reopen preserves clean meshes/materials/UVs/weights/rest/mounts and all 165 prior action curves. Actual saved source comparison includes unchanged original finger/arm/torso local channels. Current appearance and shield-pattern approvals retained. Downloaded equipment remains RAM-only.',
              'timing':f"R24 native60fps, {native['samples']} samples, {audit['duration_s']:.3f}s; native30fps media and audited GIF cadence. Game carrier timing remains pending.",'shooting_timing':f"R24 review duration {audit['duration_s']:.3f}s; game timing unverified."})
    for key in ('preview','whole_figure','side_preview','arm_diagnostic'):d[key]=root+'/out/fixed_views_phases.jpg'
    for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','left')]:d[key]=root+f'/sentinel_bow_{view}_r24.gif'
    for row in d['motion_reviews']:
        if row['review']=='review/bow_continuity_r23':row.update({'status':'author_requested_larger_step_and_arrow_placement_revision','replacement':root})
    d['motion_reviews']=[r for r in d['motion_reviews'] if r['review']!=root]
    d['motion_reviews'].append({'action':'Sentinel_Step_Arrow_R24','review':root,'status':'pending_author_visual_review','scope':'Larger supported step with dependent pelvis shift; correct rigid shaft direction/palm contact during bow placement; preserve natural arm/finger channels and whole R23 timing','native_samples':native['samples'],'contact_samples':audit['sample_count'],'duration_s':audit['duration_s'],'sampled_unwanted_arm_surface_pairs':audit['arm_crossings_total'],'sampled_contained_points':audit['contained_total'],'sampled_bow_string_pairs':audit['prop_crossings_total'],'sampled_placement_arrow_pairs':audit['arrow_crossings_total'],'native_matrix_max_error':native['native_matrix_max_error'],'up_down':'Other heights, carrier conversion and installation pending.'})
    d['step_arrow_refinement']={'review':root,'candidate_sha256':digest,'source_sha256':pres['source_sha256'],'scope_audit':root+'/scope_audit.json','contacts':root+'/audit.json','native_preservation':root+'/saved_scene_audit.json','visual_review':root+'/visual_review.json','author_review':'pending'}
    write(tracker,d)
    casepath=ART/'reference_workflow/cases/sentinel-step-arrow-r24/case.json';case=read(casepath)
    case['candidate']={'path':rel(candidate),'sha256':digest};case['allowed_changes']=['Larger supported complete-leg step and dependent pelvis/prop translation','Rigid arrow direction and palm contact during placement; existing complete smooth body timing retained']
    case['protected_details']=['All clean geometry/materials/UVs/weights/rest/mounts and165 prior actions','Original arm/hand/finger/torso local channels; appearance decisions and seven shield patterns','Whole shot including recovery, peak bow bend and fixed string; no game export/install']
    previous_case=read(ART/'reference_workflow/cases/sentinel-bow-smooth-r23/case.json');case['reference']=previous_case['reference']
    case['reference']['adaptation_plan']='Prior R23 complete sampled source audition rejected these firearm clips as archery donors. R24 is a bounded correction of R23; prior inspected human phase photographs remain phase evidence only. No new donor transfer.'
    views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{view}_complete.jpg',['quarter' if view=='close' else view]) for view in ('close','front','left','right','rear')]
    case['evidence']=[{'path':rel(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':angles,'phases':case['required_phases']} for name,angles in views]
    case['measurements']=[]
    for category,name,count,values in [('protected_assets','saved_scene_audit.json',native['samples'],{'source_actions':native['source_action_count'],'native_matrix_max_error':native['native_matrix_max_error']}),
        ('motion_continuity','scope_audit.json',scope['native_samples'],{'unchanged_arm_finger_torso_local_max_error':scope['unchanged_non_leg_non_pelvis_local_channels_max_error'],'left_step_travel_m':scope['step_comparison']['R24']['left_step_travel_m']}),
        ('contact_geometry','audit.json',audit['sample_count'],{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m']}),
        ('contact_geometry','alignment_summary.json',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})]:
        case['measurements'].append({'category':category,'status':'pass','sample_count':count,'values':values,'limitations':arrow['limits'] if name=='alignment_summary.json' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(HERE/name),'sha256':sha(HERE/name)}})
    case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':'Codex agent; author review pending','observations':visual['observations'],'remaining_defects':visual['remaining_defects']}
    case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
    inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['frozen_r23_recipe_sha256']=sha(HERE.parent/'bow_continuity_r23/motion.py');inputs['frozen_spatial_keys_sha256']=sha(HERE.parent/'stance_draw_r22/frames.json');inputs['diagnostics']=['saved_scene_audit.json','scope_audit.json','audit.json','alignment_summary.json','media_audit.json','visual_review.json','workbench_summary.json'];write(HERE/'review_inputs.json',inputs)
    print('R24 scoped current review recorded',digest)
if __name__=='__main__':main()
