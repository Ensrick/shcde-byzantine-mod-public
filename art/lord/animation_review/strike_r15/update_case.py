"""Record actual scoped evidence; never turn an experiment into approval."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent;ART=ROOT.parents[2]
casepath=ART/'reference_workflow/cases/lord-strike-arm-clearance-r15/case.json'
case=json.loads(casepath.read_text())
case['scope']='author_directed_downstroke_backstep_segment; complete combat recovery remains pending'
case['reference'].update({'exact_equipment_match':False,'visual_audition':'original full source inspected; limited torso/whole-arm reference, not an exact two-handed mace donor','evidence':['art/reference_workflow/renderer/output/kaykit_twohand_chop/joints.json','art/lord/animation_review/strike_r14/original_source_whole_action.jpg']})
case['allowed_changes']=['torso bend and turn','legs/backstep','shoulder girdle and native arm controllers','two-palm weapon registration with the previously requested upper-hand slide toward the lower hand','isolated validation and offline review']
case['protected_details']=['approved R13 entry','original forty finger poses','source mesh/UV/weight data','source materials and gold palette','equipment dimensions','protected original actions','unrelated chats and game installation']
trialNames=[('refined_motion_report.json','Lord_R15_Refined_Downstroke.blend','refined_motion_verification.json'),('dense_motion_report.json','Lord_R15_Dense_Motion_Probe.blend','dense_motion_verification.json'),('settled_motion_report.json','Lord_R15_Shoulder_Led_Downstroke.blend','settled_motion_verification.json'),('early_shoulder_motion_report.json','Lord_R15_Early_Shoulder_Motion_Probe.blend','early_shoulder_motion_verification.json'),('analytic_motion_report.json','Lord_R15_Analytic_Motion_Probe.blend','analytic_motion_verification.json')]
ready=[v for v in trialNames if (ROOT/v[0]).exists() and json.loads((ROOT/v[0]).read_text()).get('candidate_sha256')]
selected=ready[0] if ready else trialNames[-1]
motionpath=ROOT/selected[0]
motion=json.loads(motionpath.read_text()) if motionpath.exists() else {}
verificationpath=ROOT/selected[2]
verification=json.loads(verificationpath.read_text()) if verificationpath.exists() else {}
freshverification=verification.get('scene_sha256')==motion.get('candidate_sha256') and motion.get('candidate_sha256') is not None
case['candidate']={'path':'art/lord/animation_review/strike_r15/'+selected[1] if motion.get('candidate_sha256') else None,'sha256':motion.get('candidate_sha256'),'status':'FAILED DIAGNOSTIC WIP: elbow continuity and upper-arm armor fit unresolved; complete recovery and author approval pending','sampled_downstroke_complete':motion.get('downstroke_samples_complete',False),'last_authored_valid_frame':motion.get('last_authored_valid_frame'),'reopened_measured_subset_pass':verification.get('passed_measured_subset') if freshverification else None}
case['evidence']=[
 {'path':'art/lord/animation_review/strike_r15/rejected_r14_contact_audit.json','meaning':'rejected R14 negative test, actual forearm/armor intersections'},
 {'path':'art/lord/animation_review/strike_r15/exact_skin_review/receipt.json','meaning':'saved endpoint diagnostic only; visually rejected high hands'},
 {'path':'art/lord/animation_review/strike_r15/source_entry_audit.json','meaning':'actual saved body palms match protected overhead; independent source channel angles measured'},
 {'path':'art/lord/animation_review/strike_r15/rejected_continuation_high_windup.json','meaning':'world-space sequential guide rejected at frame 17 for forearm intersections'},
 {'path':'art/lord/animation_review/strike_r15/rejected_continuation_world_arc.json','meaning':'revised world-space guide rejected at frame 14 for lost grip/angular alignment'},
 {'path':'art/lord/animation_review/strike_r15/rejected_bracer_endpoint_audit.json','meaning':'independent saved endpoint check catches 132 left bracer/chest intersections despite zero selected underlying skin intersections'},
 {'path':'art/lord/animation_review/strike_r15/bracer_visibility_probe.json','meaning':'hidden evaluated bracer vertices fail to follow trial poses; geometry used for collisions now stays enabled'},
 {'path':'art/lord/animation_review/strike_r15/settled_motion_verification.json','meaning':'89-pose saved integer-key candidate audit rejected: 19 between-frame grip, abrupt joint or bracer-contact failures'},
 {'path':'art/lord/animation_review/strike_r15/refined_motion_verification.json','meaning':'353 saved-scene quarter-frame samples: right upper/lower arm jump at frame 31; failure despite sampled closed grips and lower-arm clearance'},
 {'path':'art/lord/animation_review/strike_r15/upper_arm_audit.json','meaning':'Actual upper-arm clothing/chest intersections remain in baseline and during action; lower-arm checks do not certify the whole arm'},
 {'path':'art/lord/animation_review/strike_r15/world_motion_report.json','meaning':'Separate world-space weapon-target hypothesis rejected at frame 14; not a successful solution'},
 {'path':'art/lord/animation_review/strike_r15/'+selected[0],'meaning':'actual current scoped downstroke audition; no recovery or author acceptance'}]
receipt=ROOT/'diagnostic_review/receipt.json'
if receipt.exists():
 diagnostic=json.loads(receipt.read_text())
 if diagnostic['scene_sha256']==motion.get('candidate_sha256'):
  case['evidence'].append({'path':'art/lord/animation_review/strike_r15/diagnostic_review/receipt.json','meaning':'Explicitly failed WIP rendered from actual saved scene in three angles, at half-speed for diagnosis; no artistic approval'})
case['measurements']=['evaluated weighted forearm surfaces against actual armor','separate palm positions and grip orientation','positive calibrated elbow hinge','actual wrist bend and body-relative elbow placement','source entry error','target reach and numerical residual, not anatomical approval']
case['visual_review']={'status':'in_progress','candidate_sha256':motion.get('candidate_sha256'),'reviewer':'Codex offline inspection','observations':['Old high-hand endpoint rejected; zero skin intersections alone missed the metal bracer.','Incorrect diagnostic script substitution caused the apparent shoulder-limit error, not a demonstrated Blender defect.','Enable collision-tested meshes during fitting; the hidden bracer was not evaluated at the trial pose.','Earlier shoulder reach and chest turn with a later forward bend give a more coordinated endpoint in five actual views.','The saved integer-key swing still fails between poses; a denser solve is a distinct hypothesis, not an accepted fix.'],'remaining_defects':['corrected full segment requires fresh saved-scene between-frame and equipped multi-angle motion review','full recovery not authored','inherited sleeve/shoulder/cape fitting remains provisional']}
case['author_review']={'status':'pending','candidate_sha256':None,'evidence':'R13 preparation accepted; R14 rejected. No R15 acceptance or deployment.'}
case['visual_review']['status']='failed_candidate_diagnostic'
case['visual_review']['observations'].extend(['Slower dense downstroke retains sampled grips, source fists and original asset data, but the local grip correction introduced an abrupt right-arm transition.','Upper-arm clothing overlaps the cuirass in the protected starting pose too; preserve that evidence rather than dismiss it as a solved contact.'])
case['visual_review']['remaining_defects']=['right-arm transition at frame 31','upper-arm clothing/chest fitting, including protected entry','natural complete arm and shoulder movement requires visual review','full recovery not authored','inherited cape/shoulder fitting remains provisional']
if receipt.exists():
 case['visual_review']['observations'].append('Inspected front, quarter and side sequence contact sheets plus individual frames. Body turn/lean/backstep are visible; central arm crowding and upper garment fit remain unresolved. This is not a convincing completed correction. GIF is diagnostic at half playback speed, not certified game cadence.')
casepath.write_text(json.dumps(case,indent=2)+'\n')
old=ART/'reference_workflow/cases/lord-strike-backstep-r14/case.json'
oldcase=json.loads(old.read_text());oldcase['author_review']={'status':'rejected','candidate_sha256':'5fac78d5cd2a9dc3c9e0c9a8e77b01f9a804b9f448190a01095d7c980091b50b','evidence':'User reports unnatural arm bending and arms clipping through body; actual weighted forearm/armor negative audit confirms intersections.'};old.write_text(json.dumps(oldcase,indent=2)+'\n')
print(casepath)
