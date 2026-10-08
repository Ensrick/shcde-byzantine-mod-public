import bpy,json
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7_body.blend'),load_ui=False)
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.scene.frame_set(25);bpy.context.view_layer.update();rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or ('cloak |' in o.name):continue
 if o.hide_render and o.name!='Male_Peasant_Feet':continue
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@x.co for x in m.vertices];e.to_mesh_clear()
 if not v:continue
 bounds=[[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)]
 rows.append({'name':o.name,'hidden':o.hide_render,'vertices':len(v),'bounds':bounds,'groups':[g.name for g in o.vertex_groups if any(n in g.name for n in ('foot','calf','ball','thigh'))],'modifiers':[(m.name,m.type) for m in o.modifiers]})
(OUT/'foot_inventory.json').write_text(json.dumps(rows,indent=2));print('FOOT_INVENTORY',json.dumps(rows),flush=True)
