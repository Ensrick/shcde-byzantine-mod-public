"""Bind reviewed R29 bow-only correction and preserve historical approvals."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];ART=ROOT/'art'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
 candidate=HERE/'Sentinel_Recurve_Opening_R29.blend';digest=sha(candidate);receipt=read(HERE/'preservation.json')
 reports={n:read(HERE/(n+'.json')) for n in ['saved_scene_audit','audit','alignment_summary','media_audit','visual_review']}
 assert receipt['candidate_sha256']==digest and all(r['candidate_sha256']==digest for r in reports.values())
 native=reports['saved_scene_audit'];audit=reports['audit'];arrow=reports['alignment_summary'];visual=reports['visual_review'];geom=read(HERE/'bow_geometry_audit.json')
 assert geom['source_sha256']==receipt['source_sha256'] and geom['bow_recipe_sha256']==sha(HERE/'bow.py')==receipt['bow_recipe_sha256']
 assert native['source_action_count']==170 and native['exact_all_body_and_prop_fcurves_preserved'] and native['protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved']
 assert native['native_samples']==471 and native['native_matrix_max_error']==0 and native['control_max_error']==0
 assert audit['sample_count']==471 and audit['contacts_pass'] and audit['sole_min_all_m']>=-1e-5 and audit['connection_max_m']<2e-5 and max(audit['planted_ankle_max_drift_m'].values())<1e-4
 assert audit['loaded_reverse_turn_max_rad']==geom['loaded_reverse_turn_max_rad']==0 and audit['string_length_max_error_m']<1e-6 and geom['centreline_segment_length_max_error_m']<1e-8
 assert geom['fixed_grip_max_error_m']==0 and max(geom['first_last_braced_mesh_error_m'])<1e-7
 assert arrow['input_report_sha256']==sha(HERE/'audit.json') and arrow['bow_pass_axis_max_m']<.001 and arrow['palm_axis_max_m']<.001 and visual['remaining_defects']==[]
 assert all(v['decoded_frames']==119 and abs(v['duration_ms']/1000-audit['duration_s'])<.04 for v in reports['media_audit']['views'].values())
 geom['candidate_sha256']=digest;geom['binding_note']='Geometry sampled with exact source R28 motion; fresh saved R29 action is channel/matrix/control identical over471 samples. Candidate and scoped recipe jointly define the RAM equipped review.';write(HERE/'bow_geometry_audit.json',geom)
 casepath=ART/'reference_workflow/cases/sentinel-recurve-unwind-r29/case.json';case=read(casepath);previous=read(ART/'reference_workflow/cases/sentinel-upward-shot-r28/case.json')
 case['reference']=previous['reference'];case['reference']['adaptation_plan']='Existing historical KayKit audition remains rejected firearm donor; no new retarget. Exact R28 native body/prop motion preserved. Bow-only progressive opening adapted from existing human-provided recurve geometry and requested silhouette; primary references described in CONTRACT.md with explicit pixel gap.'
 case['human_bow_reference']={'model':'Recurve Bow by formidabelt','url':'https://www.cgtrader.com/free-3d-models/sports/equipment/recurve-bow-d66eac16-4ffd-4aca-99a7-6038b553f9bc','prepared_source':'art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend','prepared_sha256':sha(ART/'shared_gear/recurve_bow/_source/prepared/recurve_bow.blend'),'access':'Human-provided geometry inspected in actual colored bow previews; RAM-only licensed adapter','primary_text':['https://www.worldarchery.sport/sport/equipment/recurve','https://www.borderbows.com/uploads/Covert%20Hunter.pdf'],'reference_gap':'Border PDF diagrams could not be inspected; no universal all-recurve or material-force claim.'}
 case['allowed_changes']=['Bow limb deformation distribution; smooth opening of reverse curves into convex loaded silhouette','Dependent fixed-length string/contact solution with new explicit total-turn bracket','Scoped RAM review adapter only']
 case['protected_details']=['All170 existing source actions and native assets/materials/UVs/weights/rest/mounts','Exact complete R28 body/fingers/feet/bow grip/arrow/nock and timing','Braced bow shape, fixed grip, fixed string portions and120 centreline segments per limb','Historical approved R27 level shot unchanged; no sprites/export/install']
 case['candidate']={'path':rel(candidate),'sha256':digest,'equipment_recipe':{'path':rel(HERE/'bow.py'),'sha256':sha(HERE/'bow.py')}}
 views=[('fixed_views_phases.jpg',['front','left','right','rear','quarter'])]+[(f'decoded_{v}_complete.jpg',['quarter' if v=='close' else v]) for v in ['close','front','left','right','rear','game']]+[('before_after_bow.jpg',['quarter']),('release_neighborhood.jpg',['front']),('game_complete_pixel_zoom.jpg',['game'])]
 case['evidence']=[{'path':rel(HERE/'out'/name),'sha256':sha(HERE/'out'/name),'candidate_sha256':digest,'opened':True,'views':v,'phases':['contact'] if name=='before_after_bow.jpg' else ['contact','follow_through'] if name=='release_neighborhood.jpg' else case['required_phases']} for name,v in views]
 values={'saved_scene_audit':('protected_assets',471,{'source_actions':170,'native_matrix_max_error':0,'control_max_error':0}),
 'bow_geometry_audit':('motion_continuity',471,{'centreline_segment_error_m':geom['centreline_segment_length_max_error_m'],'grip_error_m':geom['fixed_grip_max_error_m'],'braced_error_m':max(geom['first_last_braced_mesh_error_m']),'loaded_reverse_turn_rad':0,'max_halfstep_local_mesh_displacement_m':geom['max_halfstep_local_mesh_displacement_m']}),
 'audit':('contact_geometry',471,{'arm_pairs':audit['arm_crossings_total'],'contained':audit['contained_total'],'bow_string_pairs':audit['prop_crossings_total'],'arrow_pairs':audit['arrow_crossings_total'],'sole_min_m':audit['sole_min_all_m'],'string_length_error_m':audit['string_length_max_error_m']}),
 'alignment_summary':('contact_geometry',arrow['samples'],{'palm_axis_error_m':arrow['palm_axis_max_m'],'bow_pass_axis_error_m':arrow['bow_pass_axis_max_m'],'shaft_vertex_count':arrow['shaft_selected_count']})}
 case['measurements']=[{'category':cat,'status':'pass','sample_count':count,'values':val,'limitations':geom['limitations'] if name=='bow_geometry_audit' else arrow['limits'] if name=='alignment_summary' else audit['limitations'],'candidate_sha256':digest,'report':{'path':rel(HERE/(name+'.json')),'sha256':sha(HERE/(name+'.json'))}} for name,(cat,count,val) in values.items()]
 case['visual_review']={'status':'reviewed','candidate_sha256':digest,'reviewer':visual['reviewer'],'observations':visual['observations'],'remaining_defects':visual['remaining_defects']};case['author_review']={'status':'not_reviewed','candidate_sha256':digest,'evidence':None};write(casepath,case)
 tracker=ART/'sentinel/CURRENT_REVIEW.json';d=read(tracker);approved=d['approved_level_shooting'].copy();folder='review/recurve_unwind_r29'
 words="I just realized the concave parts of the bow must stretch to where the whole bow becomes convex, that's how these recurve style bows should work"
 prior_feedback=d.get('latest_motion_feedback')
 if prior_feedback and prior_feedback.get('candidate_sha256')!=receipt['source_sha256'] and prior_feedback not in d.setdefault('prior_motion_feedback',[]):d['prior_motion_feedback'].append(prior_feedback)
 d['latest_motion_feedback']={'date':'2026-10-03','candidate_sha256':receipt['source_sha256'],'author_words':words,'scope':'R28 bow silhouette correction; R27 body/draw approval retained historically. No upward motion approval inferred.','status':'bow_revision_requested'}
 for row in d['motion_reviews']:
  if row.get('review')=='review/upward_shot_r28':row['status']='bow_revision_requested';row['replacement']=folder
 d['motion_reviews']=[r for r in d['motion_reviews'] if r.get('review')!=folder]+[{'action':'Sentinel_Recurve_Opening_R29','review':folder,'status':'pending_author_visual_review','scope':'Bow-only working-recurve opening; exact complete R28 body/prop/time copied','native_samples':236,'contact_samples':471,'duration_s':audit['duration_s'],'source_sha256':receipt['source_sha256'],'candidate_sha256':digest,'equipment_recipe_sha256':sha(HERE/'bow.py')}]
 d.update(current_candidate=folder+'/'+candidate.name,current_candidate_sha256=digest,active_review=folder,status='pending_author_bow_deformation_review',request=words,changed_actions=['Sentinel_Recurve_Opening_R29'],current_candidate_note='Bow-only recurve opening across complete upward shot. Native body/prop/time channels identical to R28; equipment recipe required. Author bow/upward approval pending.',preserved='Fresh reopen preserves all170 source actions/assets; all471 saved native bone matrices and dependent controls identical to R28. Historical R27 level approval retained.',remaining_fit=audit['limitations'],timing='R29 unchanged236 frames60fps,3.9167s; full30fps sampled preview. Carrier/game timing pending.',shooting_timing='R29 upward review3.9167s; historical approved levelR27 unchanged; bow revision pending, game timing unverified.')
 for key in ['preview','whole_figure','side_preview','arm_diagnostic']:d[key]=folder+'/out/fixed_views_phases.jpg'
 for key,view in [('animation_preview','close'),('animation_game_preview','game'),('animation_front_preview','front'),('animation_side_preview','right')]:d[key]=folder+f'/sentinel_bow_{view}_r29.gif'
 d['bow_opening_refinement']={'review':folder,'candidate_sha256':digest,'source_sha256':receipt['source_sha256'],'recipe_sha256':sha(HERE/'bow.py'),'author_review':'pending','scope':'Requested convex loaded profile; fixed grip/limb segment/string lengths','historical_level_approval':'R27 retained; this new deformation pending, eventual level/down application separate'}
 d['upward_shooting']['previous_review']='review/upward_shot_r28';d['upward_shooting'].update(review=folder,candidate_sha256=digest,author_review='bow_revision_pending',scope_audit=folder+'/saved_scene_audit.json',contacts=folder+'/audit.json',visual_review=folder+'/visual_review.json')
 d['next_review'].update(action='bow_recurve_opening_in_upward_shot',status='ready_for_author_review',review=folder,basis='Latest bow silhouette correction; preserve exact R28 motion and historical R27 approval',then='apply accepted bow recipe to level/down shooting')
 assert d['approved_level_shooting']==approved;write(tracker,d)
 inputs=read(HERE/'review_inputs.json');inputs['helpers_sha256']={p.name:sha(p) for p in HERE.glob('*.py')};inputs['frozen_source_sha256']=receipt['source_sha256'];inputs['equipment_recipe_sha256']=sha(HERE/'bow.py');inputs['diagnostics']=[n+'.json' for n in reports]+['bow_geometry_audit.json'];write(HERE/'review_inputs.json',inputs)
 print('R29 bow correction bound to',digest)
if __name__=='__main__':main()
