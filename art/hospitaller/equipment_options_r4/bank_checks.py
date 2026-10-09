"""Fresh saved-bank negative selections and original pommel extraction regression."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shields
from components import components


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--donor', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.donor), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['Box1401']
    points = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
    old = points[:, 2] < -.44
    assert any(old[e.vertices[0]] != old[e.vertices[1]] for e in obj.data.edges), 'Original threshold must reproduce the RED cut'
    selected = set(i for group in components(obj.data) if points[group, 2].mean() < -.4 for i in group)
    assert len(selected) == 12322
    assert all((e.vertices[0] in selected) == (e.vertices[1] in selected) for e in obj.data.edges)
    bpy.ops.wm.open_mainfile(filepath=str(args.bank), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    bank = json.loads(scene['r4_shield_bank'])
    counts = []
    for shape, record in bank['shapes'].items():
        for key in bank['materials']:
            shields.select(scene, shape, *key.split('/'))
            assert set(record['objects']) == {o.name for o in scene.objects if o.type == 'MESH' and not o.hide_render}
            mat = bpy.data.materials[bank['materials'][key]]
            assert mat.use_fake_user and mat.get('r11_team_mask_node')
            glyph = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.name != 'Wood006_2K_Color.jpg')
            _ = glyph.pixels[0]
            assert glyph.has_data and (glyph.packed_file or glyph.source == 'GENERATED')
            board = bpy.data.objects[record['board']]
            layer = board.data.uv_layers['Emblem UV']
            scale = bank['glyph_spans']['hospitaller'] / record['cross_world_extent']
            error = 0
            for loop in board.data.loops:
                point = board.matrix_world @ board.data.vertices[loop.vertex_index].co
                expected = np.array([.5 + point.x * scale, .5 + (point.z - record['cross_center_z']) * scale])
                error = max(error, float(np.max(np.abs(expected - np.array(layer.data[loop.index].uv)))))
            assert error < 1e-5
            counts.append(dict(shape=shape, key=key, uv_projection_error=error))
    before = scene['r4_selection']
    for values in [('bad', 'hospitaller', 'white_on_team'), ('templar_heater', 'bad', 'white_on_team'),
                   ('templar_heater', 'hospitaller', 'bad')]:
        try:
            shields.select(scene, *values)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid option accepted')
        assert before == scene['r4_selection']
    result = dict(pommel_threshold_baseline='RED: source-connected edge cut reproduced',
                  whole_component_candidate='GREEN: 12322 vertices and no boundary-edge cut',
                  saved_selections=counts, invalid_choices_refused_without_mutation=3)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print('PASS: original extraction RED, complete donor GREEN, 36 saved-bank/UV/packed glyph checks, 3 invalid choices refused without mutation.', flush=True)


if __name__ == '__main__':
    main()
