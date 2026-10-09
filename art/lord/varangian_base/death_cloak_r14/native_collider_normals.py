"""Same anatomically supported cloth; test normal response on actual colliders."""
from pathlib import Path
import hashlib
lord_normal_base=Path(__file__).with_name('native_anatomical_collar.py')
assert hashlib.sha256(lord_normal_base.read_bytes()).hexdigest()=='0876667af0c473b61ce654101c33a5e6a49577d381aa847d761383854e0d77e7'
lord_normal_code=lord_normal_base.read_text()
lord_normal_marker='lord_collar_code=lord_collar_builder.read_text()'
assert lord_normal_code.count(lord_normal_marker)==1
lord_normal_edit=('ob.collision.use_culling=False;colliders.append(ob)',
 'ob.collision.use_culling=False;assert ob.collision.as_pointer()!=original.collision.as_pointer();ob.collision.use_normal=True;colliders.append(ob)')
lord_normal_code=lord_normal_code.replace(lord_normal_marker,f'ANATOMICAL_EDITS.append({lord_normal_edit!r})\n'+lord_normal_marker)
exec(compile(lord_normal_code,str(lord_normal_base),'exec'),globals())
assert all(o.collision.use_normal for o in colliders)
report.update(actual_collider_response_normals=True,
 scope=report['scope']+'Actual private body/equipment collision copies use normal response with culling still disabled. Their settings are separately owned from the displayed originals. No visible data/poses/materials or pin/fabric/timing/padding changes.')
(out/'report.json').write_text(json.dumps(report,indent=2))
