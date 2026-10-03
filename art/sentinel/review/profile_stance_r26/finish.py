"""Bind verified R26 evidence and the author's scoped R25 stance feedback."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];ROOT=ART.parent
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
    names=['saved_scene_audit','audit','media_audit','scope_audit','preservation','visual_review','alignment_summary','support_audit']
    reports={n:read(HERE/(n+'.json')) for n in names}
    native=reports['saved_scene_audit'];audit=reports['audit'];scope=reports['scope_audit'];pres=reports['preservation'];visual=reports['visual_review'];arrow=reports['alignment_summary']
    candidate=HERE/'Sentinel_Profile_Stance_Bow_R26.blend';digest=sha(candidate)
    assert all(r['candidate_sha256']==digest for r in reports.values())
    generic=read(HERE/'workbench_summary.json')
    assert generic['input_sha256']==digest and generic['source_file_unchanged'] and generic['rotation_jump_review']['events']==[]
    assert native['source_action_count']==167 and native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
    assert native['native_matrix_max_error']<2e-5
    assert audit['contacts_pass'] and audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5
    assert max(audit['planted_ankle_max_drift_m'].values())<1e-4 and audit['string_length_max_error_m']<1e-6
    assert scope['unchanged_non_leg_non_pelvis_local_channels_max_error']<2e-5 and scope['unchanged_all_bow_arrow_nock_loaded_phase_controls_max_error']<2e-5
    assert scope['step_comparison']['R26']['feet_line_to_shot_deg']<5
    assert arrow['input_report_sha256']==sha(HERE/'audit.json') and arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001
    assert visual['remaining_defects']==[]
    quote="I little bit more so that he's standing in profile, we want the point from leg a to b to be along a similar parallel ads the shot"
    follow="To allow his shoulders to rotate enough to shoot"
    root='review/profile_stance_r26';tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker)
    history=d.setdefault('author_verdict_history',[]);previous=d.get('last_author_verdict')
    if previous and previous not in history:history.append(previous)
    verdict={'date':'2026-10-03','candidate':'review/right_step_r25/Sentinel_Right_Step_Bow_R25.blend','candidate_sha256':pres['source_sha256'],'author_words':quote,'follow_up':follow,'scope':'R25 favorable with stance revision requested: align the feet with the shot to support the shoulder turn. No broad motion approval inferred.','status':'stance_alignment_revision_requested'}
    d['last_author_verdict']=verdict;d['latest_motion_feedback']={**verdict,'review':'review/right_step_r25','replacement_work':root}
    d.update({'current_candidate':root+'/'+candidate.name,'current_candidate_sha256':digest,'active_review':root,'status':'pending_author_visual_review',
        'current_candidate_note':'R26 rear right foot moves into a profile stance; foot-to-foot line nearly parallel to shot and shoulder line. Small left shift/pivot; supported weight, complete draw and corrected arrow retained. Author review pending.',
        'request':quote+' '+follow,'changed_actions':['Sentinel_Profile_Stance_Bow_R26'],'remaining_fit':audit['limitations'],
        'preserved':'Fresh native reopen preserves all167 prior actions and geometry/materials/UVs/weights/rest/mounts. Saved source comparison protects non-leg/non-pelvis local channels and all bow/arrow controls; original fingers and appearance retained. Vendor review equipment remains RAM-only.',
        'timing':f"R26 native60fps, {native['samples']} frames, {audit['duration_s']:.3f}s; complete native30fps review GIFs with audited cadence. Game timing pending.",'shooting_timing':f"R26 review duration {audit['duration_s']:.3f}s; game timing unverified."})
    for key in ('preview','whole_figure','side_preview','arm_diagnostic'):d[key]=root+'/out/fixed_views_phases.jpg'
    for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','right')]:d[key]=root+f'/sentinel_bow_{view}_r26.gif'
    if 'right_step_refinement' in d:d['right_step_refinement']['author_review']='favorable_response_stance_alignment_revision_requested'
    for row in d['motion_reviews']:
        if row['review']=='review/right_step_r25':row.update({'status':'author_favorable_response_stance_alignment_revision_requested','replacement':root})
    d['motion_reviews']=[r for r in d['motion_reviews'] if r['review']!=root]
    d['motion_reviews'].append({'action':'Sentinel_Profile_Stance_Bow_R26','review':root,'status':'pending_author_visual_review','scope':'Profile foot placement and supported complete legs, common body translation; protected upper-body draw and arrow controls','native_samples':native['samples'],'contact_samples':audit['sample_count'],'duration_s':audit['duration_s'],'foot_line_to_shot_deg':scope['step_comparison']['R26']['feet_line_to_shot_deg'],'shoulder_line_to_shot_deg':scope['step_comparison']['R26']['shoulder_line_to_shot_deg'],'up_down':'Other shooting heights and installation pending.'})
    d['profile_stance_refinement']={'review':root,'candidate_sha256':digest,'source_sha256':pres['source_sha256'],'scope_audit':root+'/scope_audit.json','contacts':root+'/audit.json','visual_review':root+'/visual_review.json','author_review':'pending'};write(tracker,d)
    casepath=ART/'reference_workflow/cases/sentinel-profile-stance-r26/case.json';case=read(casepath);case['candidate']={'path':rel(candidate),'sha256':digest}
    views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v]) for v in ('close','front','left','right','rear')]
    case['evidence']=[{'path':rel(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':angles,'phases':case['required_phases']} for name,angles in views]
    values={'saved_scene_audit':('protected_assets',native['samples'],{'source_actions':167,'native_matrix_max_error':native['native_matrix_max_error']}),
        'scope_audit':('motion_continuity',scope['native_samples'],{'source_feet_line_to_shot_deg':scope['step_comparison']['R25']['feet_line_to_shot_deg'],'feet_line_to_shot_deg':scope['step_comparison']['R26']['feet_line_to_shot_deg'],'shoulder_line_to_shot_deg':scope['step_comparison']['R26']['shoulder_line_to_shot_deg'],'upper_local_max_error':scope['unchanged_non_leg_non_pelvis_local_channels_max_error']}),
        'audit':('contact_geometry',audit['sample_count'],{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m']}),
        'alignment_summary':('contact_geometry',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})}
    case['measurements']=[{'category':category,'status':'pass','sample_count':count,'values':v,'limitations':arrow['limits'] if name=='alignment_summary' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for name,(category,count,v) in values.items()]
    case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':'Codex agent; human review pending','observations':visual['observations'],'remaining_defects':visual['remaining_defects']};case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
    inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['frozen_r24_recipe_sha256']=sha(HERE.parent/'step_arrow_r24/motion.py');inputs['diagnostics']=[n+'.json' for n in names]+['workbench_summary.json'];write(HERE/'review_inputs.json',inputs)
    print('R26 verified current review recorded',digest)
if __name__=='__main__':main()
