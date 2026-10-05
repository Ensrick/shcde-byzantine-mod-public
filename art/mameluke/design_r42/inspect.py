"""Read original grip frame and matching native sword/case assembly transforms."""
import bpy,json
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r41/manifest.json').read_text())
v=next(v for v in m['variants'] if v['finish']=='ruddy' and v['trim']=='gold')
bpy.ops.wm.open_mainfile(filepath=v['candidate']);bpy.context.view_layer.update()
sword=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];case=bpy.data.objects['Mameluke_R38_Matching_Sabre_Scabbard']
grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])
result={'sword_world':list(map(list,sword.matrix_world)),'case_world':list(map(list,case.matrix_world)),
        'grip_world':list(sword.matrix_world@grip),'sword_axis_world':list(sword.matrix_world.to_3x3().col[0].normalized()),
        'visible_mesh_names':[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]}
native=H.parent/'design_r2/_work/sabre_source.blend';bpy.ops.wm.open_mainfile(filepath=str(native))
result['native_objects']={o.name:list(map(list,o.matrix_world)) for o in bpy.context.scene.objects}
(H/'inspection.json').write_text(json.dumps(result,indent=2)+'\n')
print('## grip/axis/native assembly',json.dumps({k:v for k,v in result.items() if k!='visible_mesh_names'}),flush=True)
