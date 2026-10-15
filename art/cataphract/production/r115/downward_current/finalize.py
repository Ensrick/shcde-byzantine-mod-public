"""Record actual reviewed media and finite checks, without inventing author acceptance."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
R=H.parents[4]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,obj:p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
rec=read(H/'candidate_receipt.json');checks=read(H/'checks.json')
wrist=read(H/'wrist_checks.json');shoulder=read(H/'shoulder_checks.json');audit=read(H/'delivery_audit.json');media=read(H/'media_receipt.json')
assert rec['scene_sha256']=='1480270fb15a2a0c314ec1e3f850430e060f813cbfea5043d81732de0368a34b'
assert checks['scene_sha256']==rec['scene_sha256']==media['scene_sha256']
assert all(x['status'].startswith('PASS') for x in [checks,wrist,shoulder,audit])
assert len(media['pages'])==9 and len(media['clips'])==3
for row in media['pages']+media['clips']:assert sha(R/row['path'])==row['sha256']
review={'status':'SELF-REVIEWED; author verdict pending','reviewer':'Codex primary agent; not independent review',
        'date':'2026-10-14','scene':rec['scene'],'scene_sha256':rec['scene_sha256'],
        'actual_complete_review':{'opened_all_nine_decoded_pages':media['pages'],'phases_per_view':51,
           'views':['front arms/held equipment','quarter full horse and entire lance','shoulder/clasp close-up'],
           'source_time_seconds':2.5,'decoded_movie_frames':150,'native_endpoints':3,
           'additional_opened_raw_images':['quarter/000.png','front_arms/026.png','clasp/066.png','whole_fitted_B/040.png']},
        'observations':['Original complete downward thrust and recovery retained; no new timing or hand/finger pose.',
           'Cuffs stay joined to the original glove surfaces in front views; shoulder trim follows the turning chest.',
           'Clasp remains shallow and follows the local armor surface through lean and recovery; gold reflections retained.',
           'Full-horse fixed camera includes the lance tip and butt throughout the action; original horse/cape/plume motion retained.',
           'Shield follows the original corrected forearm motion. This review is one existing teardrop/steel-scale appearance, not all future shields.'],
        'actual_saved_checks':{'quarter_frame_samples':401,'clasp_torso_triangle_pairs_max':0,
           'back_clearance_sample_range_m':[min(x['min_gap_m'] for x in checks['samples']),max(x['max_gap_m'] for x in checks['samples'])],
           'unchanged_body_error_m':checks['unchanged_downward_torso_error_m'],
           'clasp_transform_readback_error':checks['world_transform_fidelity_max'],
           'wrist_outer_rim_to_original_hand_max_m':wrist['maximum_outer_rim_to_original_hand_m'],
           'collar_edges':shoulder['affected_edges'],'collar_maximum_edge_ratio':shoulder['maximum_edge_ratio'],
           'full_horse_minimum_frame_margin_px':audit['minimum_full_horse_border_margin_px']},
        'retained_failures':['A actual contacts13pairs; _work/failure_A and contact_diagnosis.json. B same saved gate0pairs.',
           'Original full-horse camera crops the lance at reach; framing_regression.json and all original media retained. Full-action camera passes43px minimum margin.',
           'First camera helper tried unavailable Blender PIL; exact script/log retained. Corrected to native image reads; no dependency install.'],
        'limits':['Finite native contacts/strain and explicit preservation, not continuous collision or universal anatomy proof.',
           'Rigid disk over curved engraved armor retains finite gaps0.54..23.49mm at actual back samples; not a claim of zero-gap flushness.',
           'Original hand coordinates and deform weights preserved;80 non-deforming visibility entries intentionally follow approved C.',
           'Author current-downward verdict, remaining source propagation, sprite banks/playback and complete first test installation remain open.'],
        'game_installation':'UNCHANGED; no game launch or desktop interaction'}
write(H/'self_review.json',review)
incident=(H/'INCIDENT.md').read_text(encoding='utf8')
incident+='\nB result: fresh saved401-quarter-frame gate GREEN, zero actual clasp/torso\ntriangle pairs; original downward body error0 and transform error5.04e-7.\nAll nine decoded chronological pages and native close-ups were inspected.\nFinite back clearances0.54..23.49mm are disclosed; no zero-gap flushness claim.\nAuthor verdict remains pending. No game installation.\n\nPreview-only follow-up: the initial whole camera cropped the full-reach lance.\nAll original raw/encoded media and render metadata remain retained. A fixed\ncamera fitted to evaluated bounds across all51 phases gives43px minimum alpha\nmargin. The initial framing helper lacked Blender PIL; its source/logs remain\nin _work. Native image reads fixed that tooling failure without an install.\n'
(H/'INCIDENT.md').write_text(incident,encoding='utf8')
reg=read(H/'framing_regression.json');reg['candidate_GREEN']={'minimum_margin_px':43,'full_horse_phases':51,'source_sha256':rec['scene_sha256'],'geometry_or_motion_changed':False};write(H/'framing_regression.json',reg)
stage=read(H.parent/'CURRENT_STAGE.json')
stage['shoulder_review']['author_verdict']='Accepted within shown forward clasp C,2026-10-14; clasp_seating/author_approval.json. Original failure/trial history retained.'
stage['clasp_review']['approval_scope']='Shown forward C source fitting/shoulder/clasp3D-approved; other action transfers and whole-unit installation/acceptance remain separate.'
stage['clasp_review']['checks_and_review']='401 saved quarter-frame contacts, zero triangle crossings; complete native three-view review. Shown C approved, see author_approval.json.'
stage['downward_review']={'status':'SELF-REVIEWED current-fitting B; author verdict pending','scene':rec['scene'],'sha256':rec['scene_sha256'],
    'evidence':'downward_current/README.md; self_review.json; INCIDENT.md; checks.json; media_receipt.json',
    'original_motion':'R94/R105C complete downward attack/recovery/horse/cloth retained; no retiming or new pose',
    'scope':'Exact compatible source-local cuff/shoulder/helmet transfer plus independently refitted4mm clasp and measured2mm seating allowance',
    'saved_result':'401-quarter-frame source/contact pass,201-half-phase wrist/collar pass, full native-time three-view material self-review',
    'author_verdict':'PENDING; do not add to approved_action_sources until actual review'}
stage['next']='Author review of current-downward fitting B, then remaining action-source consistency and complete native-source sprites/playback for first one-appearance/both-weapons game test. Full cosmetic variants follow first test. Installation/live acceptance pending.'
write(H.parent/'CURRENT_STAGE.json',stage)
print('Actual downward review recorded; author/game status pending.')
