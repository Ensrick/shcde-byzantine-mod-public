"""Four audited shoulder-skin supports added to the116-support native recipe.

No source fabric/body/gear coordinate changes, no raw projection or smoothing.
Complete actual target clearance is checked before beginning cloth simulation.
"""
from pathlib import Path
import hashlib,json
lord_shoulder_base=Path(__file__).with_name('native_anatomical_collar.py')
assert hashlib.sha256(lord_shoulder_base.read_bytes()).hexdigest()=='0876667af0c473b61ce654101c33a5e6a49577d381aa847d761383854e0d77e7'
lord_shoulder_preflight=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/unified_collar_v1/shoulder_surface_preflight.json')
assert hashlib.sha256(lord_shoulder_preflight.read_bytes()).hexdigest()=='0230afc9f074ab56eed5fd6b2e83c31966ffb952e214fa9d0e48457d7b1dc976'
SHOULDER_DATA=json.loads(lord_shoulder_preflight.read_text());assert SHOULDER_DATA['samples']==649
SHOULDER_PINS=[367,375,1098,1102]
for index in SHOULDER_PINS:
 assert index in SHOULDER_DATA['safe']
 score=SHOULDER_DATA['scores'][str(index)]
 assert score['distance']>=.007 and score['floor_z']>=.005
lord_shoulder_helper=Path(__file__).with_name('shoulder_supports.py')
exec(compile(lord_shoulder_helper.read_text(),str(lord_shoulder_helper),'exec'),globals())
lord_shoulder_edits=[
 ('pins=sorted(set(pins)|set(COLLAR_SAFE));assert len(pins)==116',
  'pins=sorted(set(pins)|set(COLLAR_SAFE));assert len(pins)==116\nassert all(np.linalg.norm(v[i]-np.array(SHOULDER_DATA["source_positions"][str(i)]))<1e-6 for i in SHOULDER_PINS)\npins=sorted(set(pins)|set(SHOULDER_PINS));assert len(pins)==120'),
 ('for i,p in local.items():key.data[i].co=(neck_matrices[max(f-lo,0)] if i in COLLAR_SAFE else T)@p',
  'for i,p in local.items():key.data[i].co=shoulder_point(i,references[SHOULDER_DATA["body"]][max(f-lo,0)]) if i in SHOULDER_PINS else (neck_matrices[max(f-lo,0)] if i in COLLAR_SAFE else T)@p'),
 ("cl=cloth.modifiers.new('R14 complete cloak native Cloth','CLOTH');s=cl.settings",
  "check_actual_shoulder_goals()\ncl=cloth.modifiers.new('R14 complete cloak native Cloth','CLOTH');s=cl.settings")]
lord_shoulder_code=lord_shoulder_base.read_text();lord_shoulder_marker='lord_collar_code=lord_collar_builder.read_text()'
assert lord_shoulder_code.count(lord_shoulder_marker)==1
lord_shoulder_code=lord_shoulder_code.replace(lord_shoulder_marker,f'ANATOMICAL_EDITS.extend({lord_shoulder_edits!r})\n'+lord_shoulder_marker)
exec(compile(lord_shoulder_code,str(lord_shoulder_base),'exec'),globals())
report.update(shoulder_surface=dict(indices=SHOULDER_PINS,body=SHOULDER_DATA['body'],preflight_sha256=sha(lord_shoulder_preflight),helper_sha256=sha(lord_shoulder_helper),source_positions_unchanged=True),target_audit_sha256=sha(out/'shoulder_target_audit.json'),
 scope=report['scope']+'Four actual shoulder skin-triangle bindings support the unchanged source mantle. All120 actual generated goals pass649 body/gear/guard/floor samples before cloth simulation. Full native cloak acceptance remains separate.')
(out/'report.json').write_text(json.dumps(report,indent=2))
