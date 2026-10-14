"""Native playback/export plan from the frozen Lord survey, not an export."""
from pathlib import Path
import json,hashlib
import numpy as np
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
SURVEY=REPO/'art/lord/NATIVE_REQUIREMENTS_SURVEY_2026-10-02.json'
SOURCES=OWN/'SOURCES_RECEIPT.json'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
survey=json.loads(SURVEY.read_text(encoding='utf-8-sig'));sources=json.loads(SOURCES.read_text());by={r['name']:r for r in sources['actions']}
tables=survey['tables'];assert tables['melee_A']['phase_order']==list(range(1,23))
assert tables['melee_B']['phase_order']==[22]*6+list(range(23,39))+[38,39,40,41,43,47]
assert tables['melee_C']['phase_order']==list(range(47,57))+list(range(58,71))
assert tables['defeat']['phase_order']==list(range(1,29))+[28]*63
attacks=[]
for name,table,first,last in [('overhead','melee_A',1,22),('sweep','melee_B',22,47),('right_diagonal','melee_C',47,70)]:
 src=by[name];range_=src['range'];uniform={str(p):float(range_[0]+(p-first)/(last-first)*(range_[1]-range_[0])) for p in range(first,last+1)}
 t=tables[table]
 attacks.append(dict(action=name,source_sha256=src['source_sha256'],source_range=range_,source_fps=src['fps'],source_duration_seconds=(range_[1]-range_[0])/src['fps'],native_primary_phase_range=[first,last],native_order=t['phase_order'],native_delay=t['delay'],native_update_rate=40,native_entry_seconds=(t['delay']+1)/40,native_entry_count=t['entries'],native_duration_seconds=t['duration_seconds_at_40Hz'],native_sound_request_phase={'overhead':13,'sweep':29,'right_diagonal':60}[name],
  uniform_source_phase_mapping_DIAGNOSTIC_ONLY=uniform,
  current_model_adapter='Full original source main-body motion; protected current R26/R28 chains and original neutral fists. Source-led whole-path mace-head/roll planning with actual relative current grasp offsets, positive axial left-hand spacing and separately keyed source mace axial slide; no framewise forced endpoint projection or widened source guards.',
  native_mapping_status='OPEN: choose/inspect monotone phase knots from actual head trajectory and complete recovery. Uniform mapping is an unapproved timing baseline, not the export or a sound/damage synchronizer.',
  review='Continuous complete current-model action first. Then actual native order at nominal40Hz in all8facings; A,B,C,B including B repeated22/38 and skipped42,44–46; C skipped57; phase70→22 and47→1 joins. No native damage timing claim from the sound cue.'))
joins=[]
for na,nb in [('overhead','sweep'),('sweep','right_diagonal'),('right_diagonal','sweep'),('sweep','overhead')]:
 with np.load(by[na]['samples']) as a,np.load(by[nb]['samples']) as b:
  pose=float(np.abs(a['pose'][-1]-b['pose'][0]).max());basis=float(np.abs(a['basis'][-1]-b['basis'][0]).max())
 joins.append(dict(source_actions=[na,nb],last_to_first_maximum_pose_matrix_component=pose,last_to_first_maximum_basis_matrix_component=basis,status='Measured approved-source body join only; current visible arms, axial mace, skirt and new cape joins are not certified by this'))
death=by['death'];dt=tables['defeat']
release_path=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/DEATH_RELEASE_SOURCE.json')
release=json.loads(release_path.read_text())
assert release['original_native_source_sha256']==death['source_sha256']
result=dict(status='PLAN ONLY: current-model attacks/death/native export still unbuilt or unverified',frozen_native_survey=dict(path=str(SURVEY),sha256=sha(SURVEY),date=survey['date'],recorded_game_file_sha256=survey['file_sha256'],limits='The October2 frozen native contract is used as source evidence. No live state trace or current-install byte revalidation is performed here.'),source_receipt=dict(path=str(SOURCES),sha256=sha(SOURCES)),attacks=attacks,
 attack_cycle=dict(order=['overhead','sweep','right_diagonal','sweep'],native_entries=101,native_duration_seconds_at40Hz=5.05,source_continuous_cycle_seconds=2*by['sweep']['range'][1]/30+by['overhead']['range'][1]/30+by['right_diagonal']['range'][1]/30,status='Source speed and native playback are separate review artifacts; do not relabel source3D timing as native timing'),approved_source_body_joins=joins,
 reserved_attack_poses=dict(phases=[71,72],primary_slots=[1200,1215],fill='compatible current guard; these native tables never request them'),
 death=dict(source_sha256=death['source_sha256'],source_range=death['range'],source_fps=30,source_continuous_duration_seconds=5.4,native_primary_slots=[1216,1439],native_phases=28,native_phase_order=dt['phase_order'],native_delay=2,native_entry_seconds=.075,native_traversal_entries=28,native_traversal_seconds=2.1,native_final_hold_entries=63,native_final_hold_seconds=4.725,total_native_seconds=6.825,
  nominal_uniform_phase_mapping_DIAGNOSTIC_ONLY={str(p):float((p-1)/27*162) for p in range(1,29)},
  source_release_status='Original recipe and actual samples resolved: physics release19; actual right-held mace through24, blend24–30, full drop at30. Left cup independently separates earlier (first5mm relative-translation change at22); current independent hand-release adaptation remains open.',
  source_release_receipt=dict(path=str(release_path),sha256=sha(release_path),physics_release_frame=release['physics_release_frame'],right_held_through=release['actual_build_held_through_source_frame'],right_transition_source_frames=release['actual_build_blend_to_drop_source_frames'],fully_released_source_frame=release['actual_build_fully_released_source_frame'],diagnostic_left5mm_phase=release['first_sample_left_hand_relative_translation_delta_gt5mm'],diagnostic_right5mm_phase=release['first_sample_right_hand_relative_translation_delta_gt5mm']),
  current_model_adapter='Full approved main-body fall, original current fists and neutral-wrist limits. Preserve actual right grasp through source24 then deliberate transition24–30; preserve source-led independent earlier left release. Keep Lord_Mace parented to current hand_r, key native-mode object local transform to cancel parent and follow declared world fall after release. Released hand-grip is not-required, not a falsely passing contact. Geometry measurements are source diagnostics rather than proof of current grip or actual floor contacts.',
  final_hold='Key/hold actor and independent weapon after inclusive final frame; validate final+1,+30,+120 and genuine floor contact. Native death traversal must be retimed to2.1s, then allow actual corpse-cloth settling and4.725s held pose; original5.4s preview remains separate.',
  cloth='Fresh current garment per death with actual ground collider and declared settling tail. Do not reuse walk or old death cape; do not hide body/helmet/floor contacts or relabel partial failed cloth as passed.',
  warning='carrier_slots.py held_sword/dropped_sword phase21 flags are historical rough-model art decisions, not engine-required release timing. Lord has one native defeat block for all causes; the generic soldier three-death rule does not invent extra Lord atlas blocks.'),
 production_gates=['Full current-model protected-asset/rig/fist/native bounds and actual weapon/grip/helmet/chest/arm/skirt/floor checks','Complete source-speed multi-angle production pixels with recovery and exact candidate hashes','Fresh source-led native cape, actor/replay/pin/topology preservation and actual full garment contacts','Nominal native play-order/timing previews including repeated/skipped/held sections and joins','All8facings, correct1936-slot private Lord atlas including walk intermediates, team colors and larger Lord size','Author3D approval before export; independent install/runtime/in-game acceptance are separate'])
(OWN/'NATIVE_PLAN.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');print(json.dumps(dict(attack_cycle=result['attack_cycle'],death_seconds=result['death']['total_native_seconds'],joins=joins),indent=2))
