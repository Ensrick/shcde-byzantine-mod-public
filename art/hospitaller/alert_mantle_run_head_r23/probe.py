"""Read actual late mantle crossings, collider topology and head frames."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import fit, frame, sha, dump

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--mode', choices=['alert', 'run'], required=True)
p.add_argument('--mantle', default='R21 | frozen native mantle')
p.add_argument('--frames',type=int,nargs='+',default=[121,151,181,196,205,211,226,241])
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
scene, rig = bpy.context.scene, bpy.data.objects['Templar']
mantle = bpy.data.objects[a.mantle]
visible = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
for o in visible:
    o.hide_viewport = False
    o.hide_set(False)
rows = []
for f in a.frames:
    frame(f)
    head = rig.matrix_world @ rig.pose.bones['mixamorig:Head'].matrix
    neck = rig.matrix_world @ rig.pose.bones['mixamorig:Neck'].matrix
    axis = head.to_3x3().col[1].normalized()
    row = dict(frame=f, head_axis=list(axis), head_tilt_degrees=math.degrees(axis.angle(Vector((0,0,1)))),
               head_quaternion=list(rig.pose.bones['mixamorig:Head'].rotation_quaternion),
               head_matrix=[list(x) for x in head], neck_matrix=[list(x) for x in neck])
    if a.mode == 'alert':
        surface = fit.evaluated(mantle)
        contacts = []
        for o in visible:
            if o == mantle or o.name == 'R21 | frozen native cloak':
                continue
            points, faces = fit.evaluated(o)
            pairs = fit.crossings(*surface, points, faces)
            if pairs:
                mids = [sum((points[i] for i in faces[b]), Vector()) / 3 for _, b in pairs]
                contacts.append(dict(object=o.name, pairs=len(pairs),
                    right_shoulder_pairs=sum(p.x<-.35 and 3.3<p.z<3.85 for p in mids) if o.name=='Foot R1 | body' else None,
                    mantle_faces=sorted({i for i, _ in pairs}),
                    bounds=[[min(x[d] for x in mids), max(x[d] for x in mids)] for d in range(3)],
                    materials=[m.name for m in o.data.materials]))
        row['contacts'] = contacts
    rows.append(row)
inventory = []
for o in visible:
    edge_faces = {}
    for poly in o.data.polygons:
        ids = list(poly.vertices)
        for x, y in zip(ids, ids[1:]+ids[:1]):
            edge = tuple(sorted((x, y)))
            edge_faces[edge] = edge_faces.get(edge, 0)+1
    inventory.append(dict(object=o.name, vertices=len(o.data.vertices), faces=len(o.data.polygons),
                          boundary_edges=sum(v==1 for v in edge_faces.values()),
                          nonmanifold_edges=sum(v!=2 for v in edge_faces.values()),
                          modifiers=[dict(name=m.name, type=m.type, viewport=m.show_viewport, render=m.show_render) for m in o.modifiers]))
native = []
for o in scene.objects:
    for mod in o.modifiers:
        if mod.type == 'CLOTH' and 'native mantle' in o.name:
            native.append(dict(object=o.name, modifier=mod.name, collection=mod.collision_settings.collection.name,
                               colliders=[x.name for x in mod.collision_settings.collection.objects],
                               quality=mod.settings.quality, collision_quality=mod.collision_settings.collision_quality,
                               distance=mod.collision_settings.distance_min, pins=mod.settings.vertex_group_mass,
                               goal_friction=mod.settings.goal_friction, dynamic_mesh=mod.settings.use_dynamic_mesh,
                               seed_shape_keys=bool(o.data.shape_keys)))
report = dict(source=str(a.source), source_sha256=sha(a.source), mode=a.mode, rows=rows,
              visible=inventory, native=native, head_rest_matrix=[list(x) for x in rig.data.bones['mixamorig:Head'].matrix_local],
              head_parent=rig.pose.bones['mixamorig:Head'].parent.name)
dump(a.out, report)
print(json.dumps(dict(rows=[dict(frame=x['frame'], head_tilt=x['head_tilt_degrees'],
    contacts=[{k:v for k,v in c.items() if k in ('object','pairs','right_shoulder_pairs')} for c in x.get('contacts',[])]) for x in rows],
    native=native), indent=2), flush=True)
