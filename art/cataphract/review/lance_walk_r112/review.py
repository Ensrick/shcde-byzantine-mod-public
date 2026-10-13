"""Record this session's actual opened native proofs and decoded action pages."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'scene_receipt.json');media=read(H/'media_receipt.json')
paths=[H/'lance_walk_native_views.jpg',H/'lance_grip_arm.jpg',H/'_work/proof_A/wrist/p000.png',
       *[H/f'lance_arm_phase_{f:03d}.jpg' for f in [0,64,126]]]
for name,item in media['media'].items():paths.extend(R/p for p in item.get('audit_pages',[]))
assert len(paths)==30 and len(set(paths))==30
review={'reviewer':'Codex','date':'2026-10-13','candidate_sha256':rec['scene_sha256'],
 'status':'SELF-REVIEWED; AUTHOR VERDICT PENDING','method':'Actual view_image inspection of all listed artifacts after native Cycles rendering; every decoded phase of all three full-speed movies inspected. This is a self-review, not independent or author acceptance.',
 'inspected_artifacts':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p)} for p in paths],
 'observations':['The original glove/wrist visibly continues into both fitted cuff layers. The source fist shape stays around the shaft; no visible floating glove or finger deformation in the inspected closeups.',
  'The entire right shoulder/elbow/wrist chain remains source-coherent in front, true side and quarter proofs, including unsaved unobstructed0/64/126 views.',
  'The lance is carried pointing upward at the original natural grip angle, approximately33.7–38.3 degrees off vertical through horse/rider sway; it is not forced perfectly vertical through an angled fist.',
  'The full four-stride walking action retains horse/rider coordination, shield support, rear cape movement and plume. No disappearing equipment, visible new pole/horse penetration or new wrist separation was observed across0–3.15sec; loop endpoint is preserved with the original source.',
  'The original shield paint/rough metal, saddle, full scale texture and brighter native helmet finish remain visible. Dark Black horse and deep red cloth/team-color appearance are retained in this one motion finish.'],
 'limitations':['Only the shown steel/full-scale/lance/small-round/Black loadout is reviewed. Other loadouts/outfits and gold finish are not inferred.',
  'Finite surface checks and decoded frame inspection do not prove continuous containment or a general anatomical envelope.',
  'Source128frame/40fps/four-stride secondary motion is retained. Single-gait sprite cadence, action transitions and runtime routing are unimplemented here.',
  'Author verdict and game acceptance are pending; no export, installation, game/desktop operation or foreign art edits.']}
(H/'agent_visual_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
inventory=read(H/'source_inventory.json')
case={'unit':'cataphract','action':'lance walking','date':'2026-10-13','stage':'NATIVE SELF-REVIEWED; AUTHOR VERDICT PENDING',
 'requested_work':'Continue the tracked process after the shown R111 wrist correction was approved. Resolve the missing lance gait source one reviewable action at a time.',
 'before_edit_claim':'WORK_LOG.md 2026-10-13 Codex CLAIM Cataphract R112; commit f80f6d3cb6',
 'scope_authority':'art/cataphract/review/sprite_pilot_r96/NEXT_ACTIONS.md',
 'sources':{k:{'path':v['source'],'sha256':v['sha256']} for k,v in inventory.items()},
 'wrist_authority':'art/cataphract/review/wrist_connection_r111/author_approval.json',
 'allowed_changes':['Rigid existing lance carry with its source-approved palm-relative proportional grip; hide the mace.','Exact source-compatible original wrist visibility/cuff fitting.','Exact two approved brighter textured helmet OBJECT-slot graphs.'],
 'protected':['Complete rider/horse motion, original fists/finger poses/rest bind/UVs/deform weights.','Shield arm and mount, seat and saddle support, all other meshes/shaders/actions.','Full native cape/plume and barding secondary motion/cycle.'],
 'native_candidate':rec['scene'],'candidate_sha256':rec['scene_sha256'],'period_frames':128,'fps':40,
 'checks':'saved_checks_A.json','actual_visual_review':'agent_visual_review.json','media':'media_receipt.json',
 'next':['Author native walk verdict.','Separate lance canter/rest sources.','Remaining loadouts/variants and preserved single-gait secondary-motion export cadence.','Complete frozen atlas/native routing and author in-game acceptance.']}
(H/'case.json').write_text(json.dumps(case,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('R112 actual30 inspected artifacts and frozen source/action case recorded.')
