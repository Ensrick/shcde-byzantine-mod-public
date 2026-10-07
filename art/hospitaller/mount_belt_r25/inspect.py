"""Read standing and mounting belt frames without changing either source."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--standing',type=Path,required=True)
p.add_argument('--mount',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
rows=[]
for path,frames,name in ((a.standing,(241,391,541),'Scabbard'),
    (a.mount,(1,48,83,144),'R21 | sheathed longsword carrier')):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        o.hide_viewport=False;o.hide_set(False)
    rig=bpy.data.objects['Templar']
    obj=bpy.data.objects[name]
    vertices=[v.co for v in obj.data.vertices]
    mouth=Vector((0,0,max(v.z for v in vertices)))
    tip=Vector((0,0,min(v.z for v in vertices)))
    samples=[]
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        hip=rig.matrix_world@rig.pose.bones['mixamorig:Hips'].matrix
        relative=hip.inverted()@obj.matrix_world
        samples.append(dict(frame=f,hip_world=[list(r) for r in hip],
            object_world=[list(r) for r in obj.matrix_world],hip_relative=[list(r) for r in relative],
            mouth_world=list(obj.matrix_world@mouth),mouth_hip=list(relative@mouth),
            long_axis_hip=list((relative.to_3x3()@Vector((0,0,1))).normalized()),
            blade_plane_hip=list((relative.to_3x3()@Vector((0,1,0))).normalized())))
    rows.append(dict(sha256=sha(path),file=path.name,object=name,vertices=len(vertices),
        parent=obj.parent.name if obj.parent else None,parent_type=obj.parent_type,parent_bone=obj.parent_bone,
        mouth_local=list(mouth),tip_local=list(tip),samples=samples))
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(rows,indent=2))
print(json.dumps(rows),flush=True)
