"""Read the actual R10 native cape settings; distinguish RNA copy/evaluation."""
import bpy,json
from pathlib import Path
p=Path(bpy.data.filepath);r=json.loads((p.parent/'receipt.json').read_text())
o=bpy.data.objects[r['native_cloths'][0]['solver']]
m=next(m for m in o.modifiers if m.type=='CLOTH')
rows=[]
for f in (1,325,595,919):
    bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
    rows.append({'frame':f,'mass':m.settings.mass,'quality':m.settings.quality,'air_damping':m.settings.air_damping,'wind_weight':m.settings.effector_weights.wind,'pins_group':m.settings.vertex_group_mass,'collision_quality':m.collision_settings.collision_quality})
result={'solver':o.name,'mesh_vertices':len(o.data.vertices),'rows':rows,'modifier_stack':[(m.name,m.type) for m in o.modifiers],'air_rna_max':m.settings.bl_rna.properties['air_damping'].hard_max,'effectors':[(x.name,x.field.type,x.field.strength,x.field.noise) for x in m.settings.effector_weights.collection.objects]}
(Path(__file__).resolve().parent/'native_settings_r10.json').write_text(json.dumps(result,indent=2)+'\n')
print('## actual native settings',json.dumps(result),flush=True)
