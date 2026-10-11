"""Isolated sources and existing native rig APIs for the R17 review."""
import json
import math
import hashlib
import importlib.util
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'sword_inspection_idle_r12'))
from common import ART, P, SWORD, fit, native, prior, sha
from build_idle import put, smooth

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-cloth-colour-r16-20261010/quiet_a/cloth_colour_r16.blend')
SOURCE_SHA = '7c4efdd2b2a692688710eee020f110122acb878d39ad491fb376191a96bd45d6'
DONOR = ART/'shared_humanoid/assets/UAL1_Standard.glb'
DONOR_SHA = '69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
ROOT = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-combat-r17-20261010')
MAP = dict(Hips='pelvis', Spine='spine_01', Spine1='spine_02', Spine2='spine_03',
    Neck='neck_01', Head='Head', RightShoulder='clavicle_r', LeftShoulder='clavicle_l',
    RightArm='upperarm_r', RightForeArm='lowerarm_r', RightHand='hand_r',
    LeftArm='upperarm_l', LeftForeArm='lowerarm_l', LeftHand='hand_l',
    RightUpLeg='thigh_r', RightLeg='calf_r', RightFoot='foot_r', RightToeBase='ball_r',
    LeftUpLeg='thigh_l', LeftLeg='calf_l', LeftFoot='foot_l', LeftToeBase='ball_l')


def pose(rig):
    return {b.name: dict(rotation=list(b.rotation_quaternion), location=list(b.location),
        scale=list(b.scale)) for b in rig.pose.bones}


def restore(rig, record):
    for name, values in record.items():
        bone = rig.pose.bones[name]
        bone.rotation_quaternion = values['rotation']
        bone.location, bone.scale = values['location'], values['scale']
    fit.update()


def open_source():
    assert sha(SOURCE) == SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(121)
    return scene, rig


def frame(value):
    bpy.context.scene.frame_set(math.floor(value), subframe=value%1)


def dump(path, data):
    Path(path).write_text(json.dumps(data, indent=2)+'\n')


def compact_assets():
    path = HERE.parent/'cloth_colour_r15/build.py'
    spec = importlib.util.spec_from_file_location('r17_bulk_preservation',path)
    bulk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bulk)
    data = bulk.snapshot()
    # These property graphs include Value outputs (the R16 dye gain), unlike a
    # diffuse-only signature. Bulk raw key coordinates use native foreach_get.
    for mat in bpy.data.materials:
        nodes=[]
        for node in mat.node_tree.nodes if mat.use_nodes else []:
            sockets=[]
            for side in ('inputs','outputs'):
                for socket in getattr(node,side):
                    if hasattr(socket,'default_value'):
                        value=socket.default_value
                        try:
                            value=list(value)
                        except TypeError:
                            pass
                        sockets.append((side,socket.identifier,value))
            nodes.append((node.name,node.type,sockets,
                {k:getattr(node,k) for k in ('operation','blend_type','uv_map','attribute_name','interpolation','extension') if hasattr(node,k)},
                node.image.name if hasattr(node,'image') and node.image else None))
        data['materials'][mat.name]=bulk.digest(dict(nodes=nodes,links=[] if not mat.use_nodes else
            [(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links]))
    data['rig']={b.name:bulk.digest(dict(rest=[list(r) for r in b.matrix_local],
        parent=b.parent.name if b.parent else None,length=b.length,deform=b.use_deform,
        inherit=b.inherit_scale,mode=bpy.data.objects['Templar'].pose.bones[b.name].rotation_mode))
        for b in bpy.data.objects['Templar'].data.bones}
    data['bindings']={o.name:bulk.digest(dict(parent=o.parent.name if o.parent else None,
        parent_type=o.parent_type,parent_bone=o.parent_bone,inverse=[list(r) for r in o.matrix_parent_inverse],
        slots=[(s.link,s.material.name if s.material else None) for s in o.material_slots],
        groups=[(g.name,g.index,g.lock_weight) for g in o.vertex_groups])) for o in bpy.data.objects if o.type=='MESH'}
    # Posed transforms and visibility intentionally change in new motion/cloth;
    # original curve sets, geometry, bindings and old cloth drivers are protected.
    del data['objects']
    return json.loads(json.dumps(data))


def pelvis_local_shift(rig, desired_world):
    hips = rig.pose.bones[P+'Hips']
    base = (fit.world(rig,hips.parent)@hips.parent.bone.matrix_local.inverted()@hips.bone.matrix_local
        if hips.parent else rig.matrix_world@hips.bone.matrix_local)
    return base.to_3x3().inverted()@Vector(desired_world)
