"""Freeze existing current fitted-equipment actions for review, without editing them."""
import hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
rows=[]
for name,label in [('medium','Level thrust'),('high','High thrust'),('low','Low thrust'),('cheer','Victory'),('death','Ordinary death'),('arrow_death','Arrow death')]:
 p=R/'art/border_rider/review/equipment_idle_r136'/(name+'_receipt.json');rec=json.loads(p.read_bytes());src=R/rec['candidate']
 assert sha(src)==rec['candidate_sha256']
 rows.append(dict(id=name,label=label,source=rec['candidate'],source_sha256=rec['candidate_sha256'],receipt=p.relative_to(R).as_posix(),receipt_sha256=sha(p),frame_range=rec['frame_range'],source_fps=rec['fps'],preview_fps=20 if name in ('medium','high','low') else 15,source_reason='R136 preserves approved R130/R134 whole motion and long lance with current R135 saddle case; no source edits.'))
reuse=[]
for name,media,manifest in [
 ('relaxed','upright_rest_r137/relaxed_equipped_r137.gif','upright_rest_r137/equipped_frames.json'),
 ('lift','upright_rest_r137/lift_equipped_r137.gif','upright_rest_r137/equipped_frames.json'),
 ('attentive','spear_movement_transition_r142/attentive_three_angles.gif','spear_movement_transition_r142/attentive_full_render_manifest.json'),
 ('movement','rider_balance_r143/balanced_three_angles.gif','rider_balance_r143/full_render_manifest.json')]:
 mp=R/'art/border_rider/review'/media;rp=R/'art/border_rider/review'/manifest
 reuse.append(dict(id=name,media=mp.relative_to(R).as_posix(),media_sha256=sha(mp),native_frame_manifest=rp.relative_to(R).as_posix(),native_frame_manifest_sha256=sha(rp)))
cfg=R/'art/hoplite/sprites/sprite_config.json'
data=dict(scope='Complete current non-shooting action equipment/cape visual review only. Original sources unchanged; shooting R160/R162 approvals preserved.',actions=rows,reuse=reuse,render_config=cfg.relative_to(R).as_posix(),render_config_sha256=sha(cfg),estimated_scratch_mib=400,installed=False,author_review='pending')
(O/'inputs.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
print('Frozen 6 source scenes and 4 existing approved review groups; estimated scratch <400MiB.')
