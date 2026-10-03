"""Bind verified native diagnostics and actually opened image evidence to R23."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parents[2];ROOT=ART.parent
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def relative(p):return p.relative_to(ROOT).as_posix()
def main():
    native=read(HERE/'saved_scene_audit.json');audit=read(HERE/'audit.json');media=read(HERE/'media_audit.json');preserved=read(HERE/'preservation.json')
    candidate=HERE/'Sentinel_Continuous_Bow_R23.blend';digest=sha(candidate)
    assert all(d['candidate_sha256']==digest for d in (native,audit,media,preserved))
    assert audit['contacts_pass'] and audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5
    assert audit['string_length_max_error_m']<1e-6 and native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
    visual=read(HERE/'visual_review.json');assert visual['candidate_sha256']==digest and visual['remaining_defects']==[]
    tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker)
    previous=d.get('last_author_verdict');history=d.setdefault('author_verdict_history',[])
    if previous and previous not in history:history.append(previous)
    d['last_author_verdict']={'date':'2026-10-03','candidate':'review/stance_draw_r22/Sentinel_Full_Body_Flex_Bow_R22.blend','candidate_sha256':preserved['source_sha256'],'author_words':d['latest_motion_feedback']['author_quote'],'scope':'Bow smoothness correction using newly installed animation research; appearance and other-action approvals remain separate','status':'revision_requested'}
    d.update({'current_candidate':'review/bow_continuity_r23/Sentinel_Continuous_Bow_R23.blend','current_candidate_sha256':digest,'current_candidate_note':'R23 complete continuous shot with synchronized native prop controls, fixed-length string and lower recovery carry. Source R22 preserved as rejected smoothness checkpoint. Author review pending.',
              'request':d['latest_motion_feedback']['author_quote'],'changed_actions':['Sentinel_Continuous_Bow_R23'],'active_review':'review/bow_continuity_r23','status':'pending_author_visual_review',
              'preview':'review/bow_continuity_r23/out/fixed_views_phases.jpg','whole_figure':'review/bow_continuity_r23/out/fixed_views_phases.jpg','side_preview':'review/bow_continuity_r23/out/fixed_views_phases.jpg','arm_diagnostic':'review/bow_continuity_r23/out/fixed_views_phases.jpg',
              'timing':f"R23 native60fps, {native['samples']} keyed samples, {audit['duration_s']:.3f}s complete review loop. Current-look media samples actual native action at30fps; GIF timing quantized to10ms. Carrier timing remains pending.",
              'shooting_timing':f"R23 review duration {audit['duration_s']:.3f}s; no live-game/carrier timing claim.",
              'remaining_fit':audit['limitations']})
    d['preserved']='Fresh R23 native reopen verifies unchanged source meshes/materials/UVs/weights/rest/mounts and all164 earlier action curves. Original finger source path retained. Current helmet/body, R18 strap, R17 oval quiver and seven shield-pattern choices retained. Vendor equipment remains RAM-only; candidate scene stores the new action and dependent prop controls.'
    for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','left')]:d[key]=f'review/bow_continuity_r23/sentinel_bow_{view}_r23.gif'
    d['motion_reviews']=[r for r in d['motion_reviews'] if r['review']!='review/bow_continuity_r23']
    d['motion_reviews'].append({'action':'Sentinel_Continuous_Bow_R23','review':'review/bow_continuity_r23','status':'pending_author_visual_review','scope':'Complete native body/arm/prop interpolation and synchronized timing; world-foot support; remove unnecessary recovery bow turn near head','native_samples':native['samples'],'sample_fps':audit['sample_fps'],'contact_samples':audit['sample_count'],'duration_s':audit['duration_s'],'sampled_unwanted_arm_surface_pairs':audit['arm_crossings_total'],'sampled_contained_points':audit['contained_total'],'sampled_bow_string_pairs_outside_12cm_grips':audit['prop_crossings_total'],'native_matrix_max_error':native['native_matrix_max_error'],'up_down':'Other shot heights, game carrier conversion and installation pending.'})
    d['bow_continuity_refinement']={'review':'review/bow_continuity_r23','candidate_sha256':digest,'source_sha256':preserved['source_sha256'],'research':'review/bow_continuity_r23/CONTRACT.md','native_preservation':'review/bow_continuity_r23/saved_scene_audit.json','continuity_contact':'review/bow_continuity_r23/audit.json','visual_review':'review/bow_continuity_r23/visual_review.json','source_old_actions':native['source_action_count'],'author_review':'pending'}
    write(tracker,d)
    casepath=ART/'reference_workflow/cases/sentinel-bow-smooth-r23/case.json';case=read(casepath)
    case['candidate']={'path':relative(candidate),'sha256':digest};case['allowed_changes']=['Complete body/arm temporal interpolation and synchronized dependent prop controls','World-space supported foot solve','One connected lowering recovery instead of bow-turn flourish']
    case['protected_details']=['All clean meshes, materials, UVs, weights, rest bones, mounts and 164 prior actions','Original finger locals source path; appearance decisions: body/helmet, R18 strap, R17 quiver and seven shield patterns','Whole level shot including recovery; no game export/install or vendor meshes saved']
    refroot=ART/'reference_workflow/cases/sentinel-bow-continuity-r23/reference_kaykit'
    case['reference'].update({'visual_audition':'reviewed','exact_equipment_match':False,'equipment_mismatch':'Human-authored KayKit source aims/recoils with both hands forward as for a firearm; no bow draw, jaw anchor or archery release. Original complete sampled sequence opened; not a watched movie.',
                              'adaptation_plan':'Rejected as pose donor. Bounded correction preserves complete R22 action; inspected World Archery phase photographs inform connected draw/release and follow-through. No archery mocap retarget claimed.',
                              'evidence':[{'path':relative(refroot/'2H_Ranged_Shooting_complete_samples.jpg'),'sha256':sha(refroot/'2H_Ranged_Shooting_complete_samples.jpg'),'source_sha256':case['reference']['sha256'],'opened':True,'phases':case['required_phases']}]})
    case['evidence']=[{'path':relative(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':views,'phases':case['required_phases']} for name,views in [('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{view}_complete.jpg',['quarter' if view=='close' else view]) for view in ('close','front','left','right','rear')]]
    case['measurements']=[]
    for category,filename,count,values,limits in [('protected_assets','saved_scene_audit.json',native['samples'],{'original_action_count':native['source_action_count'],'native_matrix_max_error':native['native_matrix_max_error']},'Clean saved-native meshes/materials/rest/mounts/all prior action hashes; vendor gear exists only in RAM review. Source spatial/finger checkpoint is not quality proof.'),
        ('motion_continuity','audit.json',audit['sample_count'],{'duration_s':audit['duration_s'],'max_bow_angular_speed_deg_s':audit['max_angular_speed_deg_s']['bow'],'max_bow_halfstep_rotation_deg':audit['max_halfstep_rotation_deg']['bow']},audit['limitations']),
        ('contact_geometry','audit.json',audit['sample_count'],{'arm_surface_pairs':audit['arm_crossings_total'],'contained_points':audit['contained_total'],'bow_string_surface_pairs':audit['prop_crossings_total'],'sole_min_m':audit['sole_min_all_m'],'connection_max_m':audit['connection_max_m'],'string_length_max_error_m':audit['string_length_max_error_m']},audit['limitations'])]:
        case['measurements'].append({'category':category,'status':'pass','sample_count':count,'values':values,'limitations':limits,'candidate_sha256':digest,'report':{'path':relative(HERE/filename),'sha256':sha(HERE/filename)}})
    case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':'Codex agent; human approval pending','observations':visual['observations'],'remaining_defects':visual['remaining_defects']}
    case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
    inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['diagnostics']=['saved_scene_audit.json','audit.json','media_audit.json','visual_review.json'];write(HERE/'review_inputs.json',inputs)
    print('R23 current review recorded',digest)
if __name__=='__main__':main()
