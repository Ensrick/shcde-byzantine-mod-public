"""Check donor face eligibility and normals beyond the common mesh hash."""
import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
rec=json.loads((OUT/'manifest.json').read_text());results=[]
source_names={'board':'Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000','rim':'Sentinel_Alt_Round_R8_VikingShielRIm_Circle.009','grip':'Sentinel_Alt_Round_R8_VikingShieldHandle_Circle.003'}
def extra(o):
 m=o.data;a=m.attributes.get('sprite_team')
 return {'custom_normals':m.has_custom_normals,'corner_normals':c.digest([list(x.vector) for x in m.corner_normals]),'sprite_team':{'domain':a.domain,'type':a.data_type,'values':c.digest([float(x.value) for x in a.data]),'eligible_faces':sum(x.value>.5 for x in a.data)} if a else None,'uv_layers':[x.name for x in m.uv_layers],'mask_outputs':[s.material.get('team_mask_output') for s in o.material_slots if s.material]}
for v in rec['variants']:
 donor=R/v['source_scene'];assert c.sha(donor)==v['source_scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(donor))
 original={role:extra(bpy.data.objects[name]) for role,name in source_names.items()}
 scene=R/v['scene'];assert c.sha(scene)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene))
 actual={role:extra(bpy.data.objects[name]) for role,name in v['objects'].items()};assert original==actual,v['pattern']
 assert actual['board']['sprite_team']['eligible_faces']>0
 assert any(actual['board']['mask_outputs'])
 results.append({'pattern':v['pattern'],'donor_face_attributes_uv_names_corner_normals_mask_output_properties_preserved':True,'board':actual['board']});print('## extra source checks',v['pattern'],flush=True)
assert c.sha(R/rec['source'])==rec['source_sha256']
(OUT/'donor_attribute_checks.json').write_text(json.dumps({'variants':results,'scope':'Source surface data and eligibility preservation only; no animation clearance or native team-mask exporter test.'},indent=2))
