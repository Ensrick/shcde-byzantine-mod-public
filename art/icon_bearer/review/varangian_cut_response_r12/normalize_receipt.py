"""Correct inherited R12 metadata using actual reopened R14 inputs, no scene edits."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath);out=p.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rep=json.loads((out/'receipt.json').read_text());body=json.loads((out/'body_receipt.json').read_text())
assert sha(p)==rep['candidate_sha256'] and sha(out/body['body_file'])==body['body_sha256']
assert rep['native_cape_fps']==bpy.context.scene.render.fps==60
original=out/'body_receipt_as_executed.json'
assert not original.exists(),'Do not repeat or double-normalize inherited metadata'
original.write_bytes((out/'body_receipt.json').read_bytes())
t=body['retiming']
for row in t['independent_actions']:
    owner=bpy.data.objects[row['object']]
    assert owner.animation_data and owner.animation_data.action
    assert len(owner.animation_data.action.fcurves)==row['curves']
    row['candidate_action']=owner.animation_data.action.name
t['additional_rest_preroll_frames']*=2
t['native_frames_per_source_frame']={'delivery':6,'early_recovery':18,'late_recovery':96,'held_diagnostic':8}
t['factor_note']='Legacy factor3 and segment factors are physical time ratios relative to original30Hz motion. At60Hz the key-frame slopes double; knots are the authoritative frame mapping.'
assert abs(t['native_duration_seconds']-(t['last']-t['first'])/60)<1e-9
body['receipt_metadata_correction']={'method':'Saved scene actual owner action IDs, native pre-roll frame units and explicit native frame slopes. No scene rewrite. Original executed metadata retained separately.','scene_sha256':rep['candidate_sha256']}
(out/'body_receipt.json').write_text(json.dumps(body,indent=2)+'\n')
(HERE/'body_receipt.json').write_bytes((out/'body_receipt.json').read_bytes())
(HERE/'receipt.json').write_bytes((out/'receipt.json').read_bytes())
print('## saved metadata corrected',rep['candidate_sha256'],flush=True)
