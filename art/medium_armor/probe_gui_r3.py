"""Identify the image-right shoulder before bounded symmetry correction."""
from pathlib import Path
import bpy,json,hashlib
from mathutils import Vector
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_gui_r2.blend'
OUT=HERE/'review/gui_r3';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
records=[]
for name in ['Medium_Armour_Shoulder_Left','Medium_Armour_Shoulder_Right']:
    o=bpy.data.objects[name]
    records.append({'name':name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),
        'local_bounds':[[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)],
        'location':list(o.location),'rotation':list(o.rotation_euler),'scale':list(o.scale),
        'matrix_local':[list(row) for row in o.matrix_local],'parent':o.parent.name,
        'modifiers':[(m.name,m.type) for m in o.modifiers]})
    if name.endswith('Left'):
        marker=bpy.data.materials.new('DIAGNOSTIC left shoulder selection');marker.diffuse_color=(1,.025,.18,1)
        marker.use_nodes=True;bsdf=marker.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(1,.025,.18,1)
        o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(marker)
        for f in o.data.polygons:f.material_index=0
bpy.context.scene.render.filepath=str(OUT/'selection_left_shoulder.png')
bpy.ops.render.render(write_still=True)
(OUT/'selection.json').write_text(json.dumps({'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'allowed':'Replace the image-right hanging shoulder with mirrored image-left shoulder geometry; preserve chest, material appearance, camera and world assets','parts':records},indent=2))
print(json.dumps(records))
