import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source_idle_r6'))
import source_common as r6
h=r6.h
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=str(HERE/'_source'/'VikingShield.obj'))
meshes=[o for o in bpy.data.objects if o.type=='MESH']
data={'objects':[]}
for o in meshes:
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    data['objects'].append(dict(name=o.name,vertices=len(pts),faces=len(o.data.polygons),bounds=[[min(v[i] for v in pts),max(v[i] for v in pts)] for i in range(3)],matrix=[list(r) for r in o.matrix_world]))
# Neutral selected source proof before fitting and before applying donor maps.
mat=bpy.data.materials.new('VikingShield_geometry_selected');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.38,.44,1)
for o in meshes:o.data.materials.clear();o.data.materials.append(mat)
h.render.HERE=HERE;cfg,cam=h.render.setup();cam.data.ortho_scale=1.05
bpy.context.scene.render.resolution_x=450;bpy.context.scene.render.resolution_y=450
# Blender's OBJ axis conversion: source +Z front becomes world -Y, source +Y up becomes world +Z.
for label,loc in [('source_front',(0,-3,0)),('source_back',(0,3,0)),('source_side',(3,0,0)),('source_threequarter',(2,-3,1))]:
    cam.location=loc;target=Vector((0,-.03,0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.filepath=str(HERE/'out'/f'{label}.png');bpy.ops.render.render(write_still=True)
(HERE/'probe.json').write_text(json.dumps(data,indent=2));print(json.dumps(data),flush=True)
