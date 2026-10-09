"""Apply the approved R11 connected-seam construction to the separate idle.

Input must be a frozen, audited native/derived idle replay from native_idle.py.
Preserve its181 mantle/cape samples; no new simulation or body changes here.
"""
import bpy,json,hashlib
from pathlib import Path
here=Path(__file__).parent;source=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((source.parent/'report.json').read_text());NATIVE_CANDIDATE_SHA=r['candidate_sha256']
assert sha(source)==NATIVE_CANDIDATE_SHA
assert r['source_sha256']=='2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7'
assert r['review_frames']==[660,840] and r['headwind']['strength']==0 and not r['wind_noise']
audit=json.loads((source.parent/'reopened_audit.json').read_text());assert audit['all_display_samples_clear'] and audit['maximum_body_weapon_error_m']<1e-5
recipe=here.parent/'seam_repair_r11/build_join.py'
assert sha(recipe)=='bc8cbcf506d9add14dae987126f240d7ea90b4b8ca4708d89aa82618172cdcc7'
code=recipe.read_text()
for old,new in [("assert sha(source)=='f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670'",'assert sha(source)==NATIVE_CANDIDATE_SHA'),
 ("candidate=out/'Lord_Right_Diagonal_Seam_R11.blend'","candidate=out/'Lord_Rest_Idle_Seam_R12.blend'")]:
 assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(recipe),'exec'),globals())
record.update(action='Approved standing idle, cloak only',original_idle_source_sha256=r['source_sha256'],
 parent_loop_closure=r.get('loop_closure'),parent_native=r.get('native_parent',str(source)),
 approved_seam_recipe_sha256=sha(recipe),effective_seam_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
 scope='Idle-only continuous shoulder/cape replay. Original mantle/body/equipment/materials/actions preserved; gravity-only cloth and explicitly declared parent loop closure retained. No sprites/install.')
(out/'report.json').write_text(json.dumps(record,indent=2));print('## Idle sewn candidate',candidate,flush=True)
