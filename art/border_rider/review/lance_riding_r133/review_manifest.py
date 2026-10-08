"""Bind final source/media evidence after portable path normalization."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
final=json.loads((O/'complete_equipment_receipt.json').read_text())
sources={}
for name in ('native_frames.json','complete_equipment_receipt.json','build_receipt.json'):
 rec=json.loads((O/name).read_text());key='scene' if name=='native_frames.json' else 'candidate';hkey=key+'_sha256'
 p=R/rec[key];assert sha(p)==rec[hkey],('Changed scene',name)
 sources[rec[key]]=rec[hkey]
loop=json.loads((O/'riding_loop_receipt.json').read_text());audit=json.loads((O/'riding_loop_saved_audit.json').read_text())
assert loop['source_physics_receipt_sha256']==sha(O/'riding_shot_receipt.json')
assert audit['source_receipt_sha256']==sha(O/'riding_loop_receipt.json')
media=json.loads((O/'media_receipt.json').read_text())
for n,h in media['files'].items():assert sha(O/n)==h
manifest={'state':'PROPOSED','author_review':'pending','installed':False,'exported':False,
 'requested':'Spear and shield riding, bow put away; track all remaining work.',
 'protected_approvals':['R109 gallop','R130 low/medium/high thrusts','R131 bow equipment states'],
 'final_scene':final['candidate'],'final_scene_sha256':final['candidate_sha256'],
 'sources':sources,'reviewed_media':['riding_angles_r133.jpg','riding_phases_r133.jpg','full_cycle_review_r133.jpg'],
 'loop':{'seconds':.8,'facings_shown':['front','quarter','side','back','shield_side','game'],'native_material_pipeline':True},
 'remaining':'TODO.md; project U-BOR-01 through U-BOR-10 remain open/QA/staged as recorded.',
 'files':{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name!='review_manifest.json'}}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('R133 source, media and portable receipt hash links verified')
