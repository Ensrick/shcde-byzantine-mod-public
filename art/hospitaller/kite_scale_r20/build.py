"""Reversible grip-anchored kite size correction; no rig or material edits."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'shield_pennant_r18'))
import bpy
from mathutils import Vector
from common import DEFAULT, select, sha
import fit
import gear

SOURCE_SHA = '29e9f57b2aeef2e9c1414e00f016f637d494b0e9e2de62f2e03d6bb0738755f1'
FACTOR = 1.15


def build(source, out):
    assert sha(source) == SOURCE_SHA
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    for obj in scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    fit.update()
    bank = json.loads(scene['r12_bank'])
    extra = json.loads(scene['r18_bank'])
    rig = bpy.data.objects['Templar']
    body = bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
    body_points, body_faces, regions = fit.body_regions(body)
    assert len(regions['Left_hand']) == 134
    obstacles = [body, bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']],
                 bpy.data.objects[bank['copies']['Hospitaller R11 | back cape']],
                 bpy.data.objects['Mounted lance shaft'], bpy.data.objects['Mounted lance steel leaf']]
    mount_names = json.loads((HERE.parent / 'horse_scale_r17/settings.json').read_text())['mount_objects']
    obstacles += [bpy.data.objects[n] for n in mount_names if bpy.data.objects[n].type == 'MESH']
    receipt = dict(state='PROPOSED', source_sha256=sha(source), factor=FACTOR, shields={})

    for shape in ('kite', 'cataphract_kite_no_boss'):
        old = bpy.data.objects[bank['shields'][shape]]
        assert len(old.data.vertices) == {'kite': 64, 'cataphract_kite_no_boss': 360}[shape]
        old_straps = [bpy.data.objects[n] for n in extra['straps'][shape]]
        assert len(old_straps) == 4
        grip = old_straps[1]
        grip_points, _ = fit.evaluated(grip)
        palm = sum(grip_points, Vector()) / len(grip_points)
        normal = -old.matrix_world.to_3x3().col[1].normalized()
        anchor = fit.tree(*fit.evaluated(old)).ray_cast(palm, normal, 1)[0]
        assert anchor is not None
        local_anchor = old.matrix_world.inverted() @ anchor
        new = gear.copy_object(old, 'R20 | enlarged mounted ' + shape)
        for vertex in new.data.vertices:
            vertex.co = local_anchor + FACTOR * (vertex.co - local_anchor)
        new.data.update()
        extra['checkpoints'].append(old.name)
        fit.update()
        correction = 0
        while True:
            points, faces = fit.evaluated(new)
            counts = {obj.name: len(fit.crossings(points, faces, *fit.evaluated(obj))) for obj in obstacles}
            counts['actual_hand'] = len(fit.crossings(points, faces, body_points, body_faces['Left_hand']))
            if not any(counts.values()):
                break
            assert correction < 10, (shape, '20 mm outward clearance bound exceeded', counts)
            new.matrix_world.translation += normal * .002
            fit.update()
            correction += 1
        tree = fit.tree(*fit.evaluated(new))
        assert all(tree.ray_cast(body_points[i], normal, 1)[0] is not None for i in regions['Left_hand'])
        new_straps = []
        mount_residuals = []
        for index, old_strap in enumerate(old_straps):
            strap = gear.copy_object(old_strap, 'R20 | ' + old_strap.name)
            extra['checkpoints'].append(old_strap.name)
            if index == 0:
                assert len(strap.data.vertices) == 54
                for a, b in ((0, 1), (52, 53)):
                    pair = [strap.matrix_world @ strap.data.vertices[i].co for i in (a, b)]
                    midpoint = (pair[0] + pair[1]) / 2
                    seat = tree.ray_cast(midpoint - normal * .1, normal, 1)[0]
                    assert seat is not None
                    delta = seat - midpoint
                    for i, point in zip((a, b), pair):
                        strap.data.vertices[i].co = strap.matrix_world.inverted() @ (point + delta)
                    mount_residuals.append(tree.find_nearest(seat)[3])
            elif index in (2, 3):
                assert len(strap.data.vertices) == 32
                world = [strap.matrix_world @ v.co for v in strap.data.vertices]
                handle_end = sum(world[:16], Vector()) / 16
                previous_seat = sum(world[16:], Vector()) / 16
                seat = tree.ray_cast(handle_end, normal, 1)[0]
                assert seat is not None
                for vertex, point in zip(list(strap.data.vertices)[16:], world[16:]):
                    vertex.co = strap.matrix_world.inverted() @ (point + seat - previous_seat)
                mount_residuals.append(tree.find_nearest(seat)[3])
            strap.data.update()
            new_straps.append(strap.name)
        extra['straps'][shape] = new_straps
        bank['shields'][shape] = new.name
        bank['copies'] = {role: (new.name if name == old.name else name) for role, name in bank['copies'].items()}
        for slots in bank['patterns'].values():
            slots[new.name] = slots.pop(old.name)
        old_points, _ = fit.evaluated(old)
        new_points, _ = fit.evaluated(new)
        width = old.matrix_world.to_3x3().col[0].normalized()
        up = old.matrix_world.to_3x3().col[2].normalized()
        dimensions = lambda points: [max(p.dot(a) for p in points) - min(p.dot(a) for p in points) for a in (width, up)]
        receipt['shields'][shape] = dict(source_board=old.name, candidate_board=new.name,
            source_vertices=len(old_points), anchor_world=list(anchor), local_anchor=list(local_anchor),
            source_dimensions_m=dimensions(old_points), candidate_dimensions_m=dimensions(new_points),
            outward_clearance_m=correction * .002, hand_coverage=134, crossings=counts,
            source_straps=[s.name for s in old_straps], candidate_straps=new_straps,
            fixed_palm_grip=True, maximum_mount_residual_m=max(mount_residuals))

    scene['r12_bank'] = json.dumps(bank)
    scene['r18_bank'] = json.dumps(extra)
    scene['r20_kite_scale'] = json.dumps(receipt)
    select(scene, DEFAULT)
    bpy.ops.file.pack_all()
    candidate = out / 'crusader_kites_r20.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    receipt['candidate_sha256'] = sha(candidate)
    (out / 'build_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    source, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:2])
    build(source, out)
