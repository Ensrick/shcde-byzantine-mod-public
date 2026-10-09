"""Test normal response only on the actual helmet part that failed."""
from pathlib import Path
import hashlib
lord_helmet_base=Path(__file__).with_name('native_anatomical_collar.py')
assert hashlib.sha256(lord_helmet_base.read_bytes()).hexdigest()=='0876667af0c473b61ce654101c33a5e6a49577d381aa847d761383854e0d77e7'
lord_helmet_code=lord_helmet_base.read_text();lord_helmet_marker='lord_collar_code=lord_collar_builder.read_text()'
assert lord_helmet_code.count(lord_helmet_marker)==1
lord_helmet_edit=('ob.collision.use_culling=False;colliders.append(ob)',
 'ob.collision.use_culling=False;assert original.collision is None or ob.collision.as_pointer()!=original.collision.as_pointer();ob.collision.use_normal=(original.name=="Lord_Helmet_Cylinder.001");colliders.append(ob)')
lord_helmet_code=lord_helmet_code.replace(lord_helmet_marker,f'ANATOMICAL_EDITS.append({lord_helmet_edit!r})\n'+lord_helmet_marker)
exec(compile(lord_helmet_code,str(lord_helmet_base),'exec'),globals())
normal_objects=[o.name.removeprefix('R14 unified collision ') for o in colliders if o.collision.use_normal]
assert normal_objects==['Lord_Helmet_Cylinder.001']
report.update(normal_response_objects=normal_objects,
 scope=report['scope']+'Normal response is enabled only on the actual private helmet collider. All other actual body/equipment colliders retain the baseline disabled normal flag; culling remains disabled. Original visible data/poses/materials and cloth/pin/timing/padding settings are unchanged.')
(out/'report.json').write_text(json.dumps(report,indent=2))
