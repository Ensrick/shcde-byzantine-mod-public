"""Read actual belt, blade, palm and saddle frames without changing the source."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene=bpy.context.scene
rig=bpy.data.objects['Templar']
for o in scene.objects:
    o.hide_viewport=False
    o.hide_set(False)
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
blade=bpy.data.objects['R21 | sheathed SwordBlade_low']
body=bpy.data.objects['R21 | transfer body and dependent drape']
saddles=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and
    ('saddle' in o.name.lower() or o.name=='Naminoff_Gear_01')]
local={}
for side in ('Left','Right'):
    hand=rig.data.bones['mixamorig:'+side+'Hand']
    matrix=rig.matrix_world@hand.matrix_local
    inv=hand.matrix_local.inverted()
    points={part:list(inv@rig.data.bones['mixamorig:'+side+'Hand'+part+'1'].head_local)
        for part in ('Index','Middle','Pinky','Thumb')}
    local[side]=dict(metacarpals=points,rest_world_matrix=[list(row) for row in matrix])
rows=[]
for f in (1,24,34,48,59,69,83,107,144):
    scene.frame_set(f)
    bp,_=fit.evaluated(body)
    record=dict(frame=f,hip_matrix=[list(row) for row in fit.world(rig,rig.pose.bones['mixamorig:Hips'])],
        sheath_matrix=[list(row) for row in sheath.matrix_world],
        sheath_in_hip=[list(row) for row in fit.world(rig,rig.pose.bones['mixamorig:Hips']).inverted()@sheath.matrix_world],
        blade_axis=list((blade.matrix_world.to_3x3()@Vector((0,1,0))).normalized()),
        blade_plane_normal=list((blade.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),
        sheath_mouth=list(sheath.matrix_world@Vector((0,0,max(v.co.z for v in sheath.data.vertices)))),hands={})
    for side in ('Left','Right'):
        hand=rig.pose.bones['mixamorig:'+side+'Hand']
        points={part:fit.position(rig,rig.pose.bones['mixamorig:'+side+'Hand'+part+'1'])
            for part in ('Index','Middle','Pinky','Thumb')}
        group=body.vertex_groups['R14 REGION '+side+'_hand'].index
        ids=[v.index for v in body.data.vertices if any(g.group==group and g.weight>.99 for g in v.groups)]
        assert len(ids)>20
        record['hands'][side]=dict(wrist=list(fit.position(rig,hand)),
            metacarpals={k:list(v) for k,v in points.items()},matrix=[list(row) for row in fit.world(rig,hand)],
            mesh_centroid=list(np.mean([bp[i][:] for i in ids],axis=0)),region_vertices=len(ids),
            elbow=list(fit.position(rig,rig.pose.bones['mixamorig:'+side+'ForeArm'])))
    rows.append(record)
scene.frame_set(1)
report=dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
    sheath_parent=dict(object=sheath.parent.name if sheath.parent else None,type=sheath.parent_type,bone=sheath.parent_bone),
    local_hands=local,saddles=[dict(name=o.name,vertices=len(o.data.vertices),
        bounds=[np.min(np.array(fit.evaluated(o)[0]),axis=0).tolist(),np.max(np.array(fit.evaluated(o)[0]),axis=0).tolist()]) for o in saddles],samples=rows)
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
