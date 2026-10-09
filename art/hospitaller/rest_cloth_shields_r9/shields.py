"""Rigid alternate boards in the preserved palm/support frame, no arm edits."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe import fit, ROOT
from fit_mantle import sha

BANK = Path('D:/CodexArtScratch/hospitaller-equipment-options-r4/shields_b/shield_choices.blend')
BANK_HASH = 'bf0d5c47f5fc2f442f914c1386bbc735fe8784958689a1ed5e8e2e5abc22c4db'


def select(scene, choice):
    records = json.loads(scene['r9_shields'])
    if choice not in records:
        raise ValueError('Unknown shield: '+choice)
    for shape, record in records.items():
        for name in record['objects']:
            obj = bpy.data.objects[name]
            obj.hide_render = shape != choice
            obj.hide_viewport = shape != choice
            obj.hide_set(shape != choice)
    scene['r9_shield_selection'] = choice
    fit.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent/'fit.json').read_text())
    assert sha(args.source) == receipt['candidate_sha256']
    assert sha(BANK) == BANK_HASH
    bank = json.loads(BANK.with_name('shields.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    wanted = [r['board'] for r in bank['shapes'].values()]
    with bpy.data.libraries.load(str(BANK), link=False) as (src, dst):
        assert all(n in src.objects for n in wanted)
        dst.objects = list(wanted)
    imported = dict(zip(wanted, dst.objects))
    for obj in imported.values():
        scene.collection.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = False
        obj.hide_set(False)
    fit.update()
    reference = imported[bank['shapes']['templar_heater']['board']]
    old_board = bpy.data.objects['R6 shield | templar_heater | Shield_Main']
    placement = old_board.matrix_world @ reference.matrix_world.inverted()
    front = (placement.to_3x3() @ Vector((0, -1, 0))).normalized()
    obstacles = {n:fit.evaluated(bpy.data.objects[n]) for n in
                 ('Foot R1 | body', 'Helmet', 'R9 | posed static mantle', 'R6 | fitted static cloak')}
    records = {}
    for shape, data in bank['shapes'].items():
        if shape == 'templar_heater':
            board = old_board.copy()
            board.data = old_board.data.copy()
            board.name = 'R9 board | templar_heater'
            scene.collection.objects.link(board)
            objects = [board]
            for role in ('Studs', 'Studs_Middle'):
                old = bpy.data.objects['R6 shield | templar_heater | '+role]
                obj = old.copy()
                obj.data = old.data.copy()
                obj.name = 'R9 board | templar_heater | '+role
                scene.collection.objects.link(obj)
                for mod in obj.modifiers:
                    if mod.type == 'MIRROR':
                        mod.mirror_object = board
                objects.append(obj)
        else:
            board = imported[data['board']]
            old_world = board.matrix_world.copy()
            board.parent = None
            board.animation_data_clear()
            board.constraints.clear()
            # Same board height; long kite shapes retain a ten-percent coverage lift.
            scale = 1.10 if 'kite' in shape else 1.0
            board.matrix_world = placement @ Matrix.Diagonal((scale, scale, scale, 1)) @ old_world
            board.name = 'R9 board | '+shape
            # Use the existing paint identity, not appended duplicate shaders.
            board.data.materials[data['paint_slot']] = bpy.data.materials['R4 paint | hospitaller/white_on_team']
            objects = [board]
        for obj in objects:
            obj.animation_data_clear()
            obj.hide_viewport = False
            obj.hide_set(False)
        fit.update()
        shifts = []
        for trial in range(31):
            p, f = fit.evaluated(board)
            counts = {n:len(fit.crossings(p, f, *surface)) for n,surface in obstacles.items()}
            shifts.append(dict(offset=trial*.012, contacts=counts))
            if not any(counts.values()):
                break
            for obj in objects:
                world = obj.matrix_world.copy()
                world.translation += front*.012
                obj.matrix_world = world
            fit.update()
        if any(counts.values()):
            (args.out/'failed.json').write_text(json.dumps(dict(shape=shape, history=shifts), indent=2)+'\n')
            raise AssertionError((shape, shifts[-1]))
        p, f = fit.evaluated(board)
        records[shape] = dict(board=board.name, objects=[o.name for o in objects],
            offset=trial*.012, shift_history=shifts, actual_contacts=counts,
            source_geometry_sha256=data['geometry_sha256'], paint_slot=data['paint_slot'],
            ground_gap=min(v.z for v in p))
        assert records[shape]['ground_gap'] > .3
        board_tree = fit.tree(p, f)
        connectors = []
        for role in ('Handle', 'Strap'):
            for index in (0, 1):
                old = bpy.data.objects[f'R6 shield | stand-off {role} {index}']
                obj = old.copy()
                obj.data = old.data.copy()
                obj.name = f'R9 support | {shape} | {role} {index}'
                scene.collection.objects.link(obj)
                obj.animation_data_clear()
                inv = obj.matrix_world.inverted()
                center = obj.matrix_world.translation.copy()
                hit, _, _, _ = board_tree.ray_cast(center-front*.2, front, 1.2)
                assert hit is not None, ('support misses board', shape, role, index)
                end = (hit-center).dot(front)+.005
                for v in obj.data.vertices:
                    world = obj.matrix_world @ v.co
                    axial = (world-center).dot(front)
                    if axial > 0:
                        v.co = inv @ (world+front*(end-axial))
                obj.data.update()
                objects.append(obj)
                connectors.append(dict(object=obj.name, board_endpoint=list(hit), extension=end))
        records[shape]['objects'] = [o.name for o in objects]
        records[shape]['connectors'] = connectors
        for obj in objects:
            obj.hide_render = True
    for name in ('Shield_Main', 'Studs', 'Studs_Middle'):
        obj = bpy.data.objects['R6 shield | templar_heater | '+name]
        obj.hide_render = True
    for obj in scene.objects:
        if obj.name.startswith('R6 shield | stand-off'):
            obj.hide_render = True
    # Common physical palm handle and forearm strap stay at their approved mounts.
    common = [o.name for o in scene.objects if o.name.startswith('R6 shield |') and 'stand-off' not in o.name and
              ('Handle' in o.name or 'Strap' in o.name)]
    scene['r9_shields'] = json.dumps(records)
    scene['r9_common_supports'] = json.dumps(common)
    select(scene, 'templar_heater')
    saved = args.out/'rest_cloth_shields_r9.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    result = dict(source=str(args.source), source_sha256=sha(args.source), bank=str(BANK), bank_sha256=BANK_HASH,
                  candidate_sha256=sha(saved), shapes=records, common_supports=common, mantle=receipt,
                  static_only=True, author_review_pending=True)
    (args.out/'fit.json').write_text(json.dumps(result, indent=2)+'\n')
    print('SHIELDS', json.dumps({s:{'offset':r['offset'], 'contacts':r['actual_contacts']} for s,r in records.items()}), flush=True)


if __name__ == '__main__':
    main()
