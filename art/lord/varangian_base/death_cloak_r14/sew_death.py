"""Connect the original shoulder mantle to the audited complete native death."""
import bpy,json,hashlib
from pathlib import Path
here=Path(__file__).parent;source=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((source.parent/'report.json').read_text());NATIVE_CANDIDATE_SHA=r['candidate_sha256']
assert sha(source)==NATIVE_CANDIDATE_SHA
assert r['source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
assert r['review_frames']==[120,444] and r['headwind']['strength']==0 and not r['wind_noise']
assert r['displayed_mantle'] in ['R2 physical cloak | Shoulder wrap','Broad shoulder drape and clasp fronts']
ACTIVE_MANTLE=r['displayed_mantle']
profile=json.loads((here/'mantle_profile.json').read_text())
assert profile['source_sha256']==r['source_sha256']
SOURCE_MANTLE_HEM=next(p['indices'] for p in profile['paths'] if p['length']==34)
audit=json.loads((source.parent/'reopened_audit.json').read_text())
assert audit['all_display_samples_clear'] and audit['maximum_body_weapon_error_m']<1e-5
floor_audit=json.loads((source.parent/'floor_audit.json').read_text())
assert floor_audit['pass_floor'] and floor_audit['candidate_sha256']==NATIVE_CANDIDATE_SHA
recipe=here.parent/'seam_repair_r11/build_join.py'
assert sha(recipe)=='bc8cbcf506d9add14dae987126f240d7ea90b4b8ca4708d89aa82618172cdcc7'
code=recipe.read_text()
for old,new in [("assert sha(source)=='f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670'",'assert sha(source)==NATIVE_CANDIDATE_SHA'),
 ("mantle=bpy.data.objects['Broad shoulder drape and clasp fronts']","mantle=bpy.data.objects[ACTIVE_MANTLE]"),
 ("assert len(hem)==34 and min(mv[hem,1])>.2","assert len(hem)==34 and hem==SOURCE_MANTLE_HEM"),
 ("candidate=out/'Lord_Right_Diagonal_Seam_R11.blend'","candidate=out/'Lord_Death_Cape_R14.blend'")]:
 assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(recipe),'exec'),globals())
record.update(action='Approved complete death; cloak only',original_death_source_sha256=r['source_sha256'],
 displayed_mantle=r['displayed_mantle'],
 approved_seam_recipe_sha256=sha(recipe),effective_seam_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
 scope='Death-only continuous mantle/cape replay. Original surfaces/body/equipment/materials/actions retained; unconditioned native cloth, no cycle closure, sprites or installation.')
(out/'report.json').write_text(json.dumps(record,indent=2))
print('## Complete death sewn',candidate,flush=True)
