"""Read-only material/UV evidence for the preserved inspection actor. No render/save."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
sys.path[:0] = [str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
               str(REPO/'art/lord/varangian_base/arm_reset_r26'),
               str(REPO/'art/lord/varangian_base/carry_skirt_r28'),
               str(OWN.parent)]
from model_signature import signature, digest
from guard import source_guard
from clavicle_guard import check_clavicles
from build_v3 import constraint_seal

SOURCE_SHA = '38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef'
ARM_MATERIAL = 'Lord_R30_NordWar_Scale_Original_PBR_Gold'
ARMS = [f'Lord_R30_Scale_{part}_{side}'
        for part in ('shoulder', 'upper', 'lower') for side in ('l', 'r')]
HELMET = ['Lord_Helmet_Circle', 'Lord_Helmet_Cylinder', 'Lord_Helmet_Cylinder.001',
          'Lord_Helmet_Lips_Jan_27', 'Lord_Helmet_Plane', 'Lord_Helmet_Sphere',
          'Lord_Helmet_Sphere.001', 'Lord_Helmet_Sphere.002']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def simple(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float):
            assert math.isfinite(value)
        return value
    if isinstance(value, bpy.types.ID):
        return {'ID_type': value.bl_rna.identifier, 'name': value.name}
    try:
        return [simple(x) for x in value]
    except TypeError:
        return str(value)


def image_record(image):
    packed = list(image.packed_files)
    absolute = Path(bpy.path.abspath(image.filepath)) if image.filepath else None
    return dict(name=image.name, filepath=image.filepath,
                absolute_filepath=str(absolute) if absolute else None,
                disk_sha256=sha(absolute) if absolute and absolute.is_file() else None,
                packed_sha256=[hashlib.sha256(p.packed_file.data).hexdigest() for p in packed],
                packed_bytes=[len(p.packed_file.data) for p in packed],
                size=list(image.size), colorspace=image.colorspace_settings.name,
                alpha_mode=image.alpha_mode, source=image.source)


def tree_record(tree, depth=0):
    assert depth <= 4, 'Unexpected recursive material groups'
    nodes = []
    for node in tree.nodes:
        row = dict(name=node.name, type=node.bl_idname,
                   inputs=[dict(index=i, name=s.name, identifier=s.identifier,
                                default=simple(s.default_value) if hasattr(s, 'default_value') else None,
                                linked=s.is_linked) for i, s in enumerate(node.inputs)],
                   outputs=[dict(index=i, name=s.name, identifier=s.identifier,
                                 default=simple(s.default_value) if hasattr(s, 'default_value') else None)
                            for i, s in enumerate(node.outputs)])
        for key in ('operation', 'blend_type', 'use_clamp', 'interpolation', 'extension',
                    'projection', 'projection_blend', 'uv_map', 'space', 'distribution',
                    'noise_dimensions', 'normalize', 'samples', 'inside', 'only_local'):
            if hasattr(node, key):
                row[key] = simple(getattr(node, key))
        if hasattr(node, 'image') and node.image:
            row['image'] = image_record(node.image)
        if hasattr(node, 'color_ramp'):
            ramp = node.color_ramp
            row['color_ramp'] = dict(interpolation=ramp.interpolation,
                                    color_mode=ramp.color_mode,
                                    elements=[dict(position=e.position, color=list(e.color))
                                              for e in ramp.elements])
        if node.type == 'GROUP' and node.node_tree:
            row['group'] = tree_record(node.node_tree, depth+1)
        nodes.append(row)
    return dict(nodes=nodes, links=[dict(from_node=l.from_node.name,
                    from_socket=l.from_socket.name, from_identifier=l.from_socket.identifier,
                    to_node=l.to_node.name, to_socket=l.to_socket.name,
                    to_identifier=l.to_socket.identifier) for l in tree.links])


def object_record(obj):
    mesh = obj.data
    active = mesh.uv_layers.active
    assert len(mesh.vertices) > 0 and len(mesh.polygons) > 0
    uv = []
    if active:
        values = array('f', [0.0]) * (len(active.data)*2)
        active.data.foreach_get('uv', values)
        assert values and all(math.isfinite(v) for v in values)
        uv = [dict(face=p.index, material=p.material_index,
                   center=[sum(active.data[k].uv[d] for k in p.loop_indices)/p.loop_total
                           for d in range(2)]) for p in mesh.polygons]
    return dict(mesh=mesh.name, vertices=len(mesh.vertices), faces=len(mesh.polygons),
                visible=not obj.hide_render, materials=[s.material.name if s.material else None
                for s in obj.material_slots], slot_links=[s.link for s in obj.material_slots],
                material_face_counts={str(i):sum(p.material_index == i for p in mesh.polygons)
                                      for i in range(len(obj.material_slots))},
                active_uv=active.name if active else None,
                uv_sha256=hashlib.sha256(values.tobytes()).hexdigest() if active else None,
                all_uv_layers=[u.name for u in mesh.uv_layers],
                face_uv_centers=uv)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    source = Path(bpy.data.filepath)
    assert sha(source) == SOURCE_SHA
    print('ARM GOLD INVENTORY: source verified', flush=True)
    body = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
    assert body.animation_data.action.name == 'Lord_R39_Inspection_Slow_Scan_R1'
    assert not rig.animation_data or rig.animation_data.action is None
    # R26 reset lives in the original C: backup authority, not the newer D: tree.
    reset_path = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
    reset = json.loads(reset_path.read_text(encoding='utf-8'))
    profile = json.loads(rig['R28_CLAVICLE_PROFILE'])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    source_guard(rig, arm, reset)
    check_clavicles(rig, profile)
    before = signature()
    seals = {o.name:constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'}
    targets = ARMS + ['Lord_R14_Lamellar_Torso'] + HELMET
    assert all(n in bpy.data.objects for n in targets)
    assert all([m.name for m in bpy.data.objects[n].data.materials] == [ARM_MATERIAL] for n in ARMS)
    objects = {n:object_record(bpy.data.objects[n]) for n in targets}
    names = sorted({m.name for n in targets for m in bpy.data.objects[n].data.materials if m})
    materials = {n:dict(diffuse_color=list(bpy.data.materials[n].diffuse_color),
                    use_nodes=bpy.data.materials[n].use_nodes,
                    custom_properties={k:simple(bpy.data.materials[n][k]) for k in bpy.data.materials[n].keys()},
                    node_tree=tree_record(bpy.data.materials[n].node_tree) if bpy.data.materials[n].use_nodes else None)
                 for n in names}
    assert before == signature(), 'Read-only inventory changed model/material/action state'
    assert seals == {o.name:constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'}
    source_guard(rig, arm, reset)
    check_clavicles(rig, profile)
    assert sha(source) == SOURCE_SHA
    result = dict(status='READ-ONLY ACTUAL NODE/UV/MAP INVENTORY; NO CORRECTION OR RENDER',
                  source=str(source), source_sha256=SOURCE_SHA, action=body.animation_data.action.name,
                  frame=0, objects=objects, materials=materials,
                  compact_model_signature_sha256=digest(before),
                  all_original_action_digests=before['actions'],
                  unchanged_geometry_uv_weights_bindings_materials_pose_actions=True,
                  native_saves=0, native_renders=0, native_solves=0,
                  limits='Material/node/image and UV-center evidence only. No independently rendered lighting diagnosis, motion/contact or visual acceptance.')
    data=json.dumps(result, indent=2, allow_nan=False)+'\n'
    assert len(data.encode()) < 4*1024*1024, 'Unexpected inventory size'
    (out/'INVENTORY.json').write_text(data, encoding='utf-8')
    print('ARM GOLD INVENTORY COMPLETE',len(materials),'materials',len(data.encode()),'bytes',flush=True)


if __name__ == '__main__':
    main()
