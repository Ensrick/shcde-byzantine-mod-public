"""Actual saved physics flags and separately owned collision settings."""
import bpy,json,hashlib
from pathlib import Path
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
rows=[]
for ob in cl.collision_settings.collection.objects:
 if not ob.name.startswith('R14 unified collision '):continue
 original=bpy.data.objects[ob.name.removeprefix('R14 unified collision ')]
 rows.append(dict(object=original.name,normal_response=ob.collision.use_normal,culling=ob.collision.use_culling,outer=ob.collision.thickness_outer,original_normal_response=original.collision.use_normal,settings_separately_owned=ob.collision.as_pointer()!=original.collision.as_pointer(),hidden=ob.hide_render))
assert rows and all(r['settings_separately_owned'] and r['hidden'] and not r['culling'] for r in rows)
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),actual_body_colliders=rows,normal_response_count=sum(r['normal_response'] for r in rows),collider_count=len(rows),
 scope='Read-only actual saved collider flags, hidden membership and nonshared settings versus each displayed original. No cloth or motion acceptance.')
(folder/'collider_response_audit.json').write_text(json.dumps(result,indent=2));print('## Actual normal response',result['normal_response_count'],'/',len(rows),flush=True)
