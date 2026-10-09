import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[];camera=bpy.data.objects.get('Sprite_Camera')
for f in (0,30,72,144):
 sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();head=bpy.data.objects['CC0_Head_Only'].evaluated_get(dg)
 rows.append(dict(frame=f,head_bone_world=list(rig.matrix_world@rig.pose.bones['Head'].head),head_mesh_bounds=[list(head.matrix_world@Vector(v)) for v in head.bound_box],root=list(rig.pose.bones['root'].location),camera=[list(row) for row in camera.matrix_world] if camera else None,rig_world=[list(row) for row in rig.matrix_world]))
record('world_audit.json',dict(frames=rows,animated_objects={o.name:o.animation_data.action.name for o in sc.objects if o.animation_data and o.animation_data.action},camera_parent=camera.parent.name if camera and camera.parent else None,camera_constraints=[c.name for c in camera.constraints] if camera else []))
print(json.dumps(rows,indent=1))
