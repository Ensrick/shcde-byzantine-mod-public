"""Recover the completed saved bake after a report-only variable collision."""
import bpy,json,hashlib
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_power_r3'
r=json.loads((OUT/'manifest.json').read_text());body=OUT/r['candidate'];candidate=OUT/'Varangian_Sword_Power_R3.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert r['state']=='PROPOSED_BODY_ONLY' and sha(body)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
cloth=[o for o in bpy.context.scene.objects if o.name.startswith('Power R3 native cloak |') and not o.hide_render]
assert len(cloth)==2
for o in cloth:
 assert len(o.data.shape_keys.key_blocks)==74
 assert o.data.shape_keys.animation_data.action and not any(m.type=='CLOTH' for m in o.modifiers)
 assert 'Fresh' not in o.name
assert bpy.data.objects['Shared_Humanoid_CC0_Rig'].animation_data.action.name==r['action']
r.update({'body_candidate':body.name,'body_candidate_sha256':sha(body),'candidate':candidate.name,'candidate_sha256':sha(candidate),'state':'PROPOSED',
 'cloth':'Fresh 73-frame native Cloth solve for the retimed/extended action, sewn neck and body/weapon/shield collisions; frozen per frame.',
 'receipt_recovery':'Native bake and scene save completed; report write failed because a shape-key variable shadowed the manifest. Script corrected, saved scene reopened and both complete 73-frame bakes verified.'})
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('CLOTH_RECEIPT_RECOVERED',r['candidate_sha256'],flush=True)
